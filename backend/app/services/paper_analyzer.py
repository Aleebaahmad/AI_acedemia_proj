"""Research paper file extraction (PDF/DOCX/TXT/MD), section detection, and similarity check."""

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Dict, List

from fastapi import HTTPException, status
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer

from app.services.duplication_engine import analyze_duplication
from app.services.sentiment_engine import analyze_academic_quality


MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

SECTION_PATTERNS = [
    ("Abstract", re.compile(r"\babstract\b", re.IGNORECASE)),
    ("Introduction", re.compile(r"\bintroduction\b", re.IGNORECASE)),
    ("Literature Review", re.compile(r"\b(literature review|related work|background)\b", re.IGNORECASE)),
    ("Methodology", re.compile(r"\b(methodology|methods|proposed system|approach|architecture)\b", re.IGNORECASE)),
    ("Results & Evaluation", re.compile(r"\b(results|evaluation|experiments|findings)\b", re.IGNORECASE)),
    ("Conclusion", re.compile(r"\b(conclusion|future work|summary)\b", re.IGNORECASE)),
    ("References", re.compile(r"\b(references|bibliography)\b", re.IGNORECASE)),
]


def extract_document_text(filename: str, content: bytes) -> Dict[str, Any]:
    """Validate uploaded paper bytes and extract plain text + page count."""
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds maximum allowed size of 10 MB.",
        )

    lower_name = (filename or "").lower()
    if lower_name.endswith(".pdf"):
        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF header. Please upload a valid PDF document.",
            )
        try:
            reader = PdfReader(io.BytesIO(content))
            pages_text = [(page.extract_text() or "").strip() for page in reader.pages]
            text = "\n\n".join(p for p in pages_text if p)
            return {"file_type": "pdf", "page_count": len(reader.pages), "text": text}
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to parse PDF text. The file may be encrypted or contain no extractable text.",
            )

    if lower_name.endswith(".docx"):
        try:
            try:
                import docx  # type: ignore
                document = docx.Document(io.BytesIO(content))
                paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
                text = "\n\n".join(paragraphs)
            except ImportError:
                with zipfile.ZipFile(io.BytesIO(content)) as archive:
                    if "word/document.xml" not in archive.namelist():
                        raise ValueError("Missing word/document.xml")
                    xml_bytes = archive.read("word/document.xml")
                root = ET.fromstring(xml_bytes)
                ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                paragraphs = []
                for p in root.findall(".//w:p", ns):
                    runs = [t.text for t in p.findall(".//w:t", ns) if t.text]
                    line = "".join(runs).strip()
                    if line:
                        paragraphs.append(line)
                text = "\n\n".join(paragraphs)
            approx_pages = max(1, (len(text.split()) + 449) // 450)
            return {"file_type": "docx", "page_count": approx_pages, "text": text}
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to parse DOCX file. Please upload a valid Word (.docx) document.",
            )

    if lower_name.endswith(".txt") or lower_name.endswith(".md"):
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            text = content.decode("latin-1", errors="replace")
        file_type = "md" if lower_name.endswith(".md") else "txt"
        approx_pages = max(1, (len(text.split()) + 449) // 450)
        return {"file_type": file_type, "page_count": approx_pages, "text": text}

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unsupported file type. Supported formats: .pdf, .docx, .txt, .md",
    )


def extract_top_keywords(text: str, limit: int = 10) -> List[str]:
    """Extract top TF-IDF terms from the uploaded document."""
    cleaned = text.strip()
    if len(cleaned.split()) < 5:
        return []
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=300)
        matrix = vectorizer.fit_transform([cleaned])
        scores = matrix.toarray().flatten()
        terms = vectorizer.get_feature_names_out()
        ranked_indices = scores.argsort()[::-1][:limit]
        return [str(terms[i]) for i in ranked_indices if scores[i] > 0]
    except ValueError:
        return []


def analyze_paper_document(
    filename: str,
    content: bytes,
    corpus_items: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Extract text, detect sections, extract keywords, and run duplication & clarity checks."""
    extracted = extract_document_text(filename, content)
    text = extracted["text"].strip()
    if len(text.split()) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Document contains insufficient extractable text (minimum 10 words required).",
        )

    detected_sections = [name for name, pattern in SECTION_PATTERNS if pattern.search(text)]
    top_keywords = extract_top_keywords(text, limit=12)
    duplication = analyze_duplication(filename, text[:15000], corpus_items)
    quality = analyze_academic_quality(text[:15000], title=filename)

    missing_sections = [
        name for name, _ in SECTION_PATTERNS if name not in detected_sections
    ]

    shared_all = {
        term
        for match in duplication["matches"]
        for term in (match.get("shared_terms") or [])
    }
    distinctive_keywords = [kw for kw in top_keywords if kw not in shared_all][:8]
    overlap_evidence = [
        {
            "title": match.get("title"),
            "source": match.get("source"),
            "similarity_percent": match.get("similarity_percent"),
            "shared_terms": match.get("shared_terms") or [],
        }
        for match in duplication["matches"][:5]
    ]

    return {
        "file_type": extracted["file_type"],
        "page_count": extracted["page_count"],
        "word_count": quality["word_count"],
        "detected_sections": detected_sections,
        "missing_sections": missing_sections,
        "top_keywords": top_keywords,
        "duplication_score": duplication["duplication_score"],
        "matched_projects": duplication["matches"],
        "summary_notes": {
            "clarity_score": quality["clarity_score"],
            "tone_label": quality["tone_label"],
            "sentence_count": quality["sentence_count"],
            "average_sentence_length": quality["average_sentence_length"],
            "suggestions": quality["suggestions"],
            "corpus_compared_count": duplication["compared_count"],
            "duplication_note": duplication["note"],
            "missing_sections": missing_sections,
            "overlap_evidence": overlap_evidence,
            "distinctive_contributions": distinctive_keywords,
            "preview_excerpt": text[:600] + ("..." if len(text) > 600 else ""),
            "ai_writing_assessment": {
                "available": False,
                "status": "not_configured",
                "message": "A validated AI-authorship classifier is not configured in this environment. Stylistic clarity and lexical metrics are provided instead.",
                "disclaimer": "Similarity scores measure text overlap, not proof of plagiarism. No AI-writing score is used to adjudicate authorship.",
            },
        },
    }

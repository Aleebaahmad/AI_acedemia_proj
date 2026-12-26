"""TF-IDF & lexical overlap duplication detection against real stored corpus."""

import csv
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import DATASET_DIR


TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")

ENGLISH_STOPWORDS = {
    "the", "and", "that", "with", "from", "this", "into", "were", "was",
    "are", "for", "our", "has", "have", "will", "their", "which", "can",
}


def normalize_text(text: str) -> str:
    """Normalize whitespace, punctuation, case, and common filler terms."""
    normalized = re.sub(r"[^a-z0-9]+", " ", text.lower())
    tokens = [token for token in normalized.split() if len(token) >= 3 and token not in ENGLISH_STOPWORDS]
    return " ".join(tokens)


def _tokenize(text: str) -> set[str]:
    normalized = normalize_text(text)
    return set(TOKEN_RE.findall(normalized))


def load_local_dataset_records(dataset_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load any real CSV or JSON reference records placed in the dataset/ directory."""
    target_dir = dataset_dir or DATASET_DIR
    if not target_dir.exists() or not target_dir.is_dir():
        return []

    records: List[Dict[str, Any]] = []
    for path in sorted(target_dir.iterdir()):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        try:
            if suffix == ".json":
                payload = json.loads(path.read_text(encoding="utf-8"))
                items = payload if isinstance(payload, list) else payload.get("records", [])
                for idx, item in enumerate(items):
                    if not isinstance(item, dict):
                        continue
                    title = str(item.get("title") or f"{path.stem} #{idx + 1}").strip()
                    text = " ".join(
                        str(item.get(k) or "")
                        for k in ("title", "domain", "abstract", "problem_statement", "methodology", "text")
                    ).strip()
                    if text:
                        records.append(
                            {
                                "id": f"dataset:{path.name}:{idx}",
                                "title": title,
                                "domain": str(item.get("domain") or "Dataset"),
                                "text": text,
                                "source": f"dataset/{path.name}",
                            }
                        )
            elif suffix == ".csv":
                with path.open("r", encoding="utf-8", newline="") as handle:
                    reader = csv.DictReader(handle)
                    for idx, row in enumerate(reader):
                        title = str(row.get("title") or f"{path.stem} #{idx + 1}").strip()
                        text = " ".join(
                            str(row.get(k) or "")
                            for k in ("title", "domain", "abstract", "problem_statement", "methodology", "text")
                        ).strip()
                        if text:
                            records.append(
                                {
                                    "id": f"dataset:{path.name}:{idx}",
                                    "title": title,
                                    "domain": str(row.get("domain") or "Dataset"),
                                    "text": text,
                                    "source": f"dataset/{path.name}",
                                }
                            )
        except Exception:
            continue

    return records


def analyze_duplication(
    target_title: str,
    target_text: str,
    corpus_items: List[Dict[str, Any]],
    top_k: int = 10,
) -> Dict[str, Any]:
    """Compare target text against real database/dataset corpus using TF-IDF cosine similarity."""
    cleaned_target = normalize_text(f"{target_title} {target_text}")
    valid_corpus = [item for item in corpus_items if str(item.get("text", "")).strip()]

    if not valid_corpus:
        return {
            "duplication_score": 0.0,
            "average_similarity": 0.0,
            "risk_level": "no_reference_corpus",
            "compared_count": 0,
            "matches": [],
            "note": (
                "No other projects or dataset records exist in the corpus yet. "
                "Similarity is 0.0% until additional projects or reference records are added."
            ),
        }

    documents = [cleaned_target] + [
        normalize_text(f"{item.get('title', '')} {item['text']}")
        for item in valid_corpus
    ]
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=5000,
    )
    tfidf_matrix = vectorizer.fit_transform(documents)
    similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
    feature_names = vectorizer.get_feature_names_out()
    target_vec = tfidf_matrix[0].toarray().flatten()
    target_tokens = _tokenize(cleaned_target)

    scored_matches: List[Dict[str, Any]] = []
    for idx, item in enumerate(valid_corpus):
        cos_pct = round(float(similarities[idx]) * 100.0, 2)
        item_tokens = _tokenize(f"{item.get('title', '')} {item['text']}")
        union = target_tokens | item_tokens
        jaccard_pct = round((len(target_tokens & item_tokens) / len(union)) * 100.0, 2) if union else 0.0

        item_vec = tfidf_matrix[idx + 1].toarray().flatten()
        overlap_weights = target_vec * item_vec
        top_indices = overlap_weights.argsort()[::-1][:6]
        shared_terms = [
            str(feature_names[i]) for i in top_indices if overlap_weights[i] > 0
        ]

        blended_pct = round((cos_pct * 0.8) + (jaccard_pct * 0.2), 2)
        scored_matches.append(
            {
                "id": item.get("id"),
                "title": item.get("title", "Untitled"),
                "domain": item.get("domain", "General"),
                "source": item.get("source", "database"),
                "similarity_percent": blended_pct,
                "cosine_percent": cos_pct,
                "lexical_jaccard_percent": jaccard_pct,
                "shared_terms": shared_terms,
            }
        )

    scored_matches.sort(key=lambda m: m["similarity_percent"], reverse=True)
    max_sim = scored_matches[0]["similarity_percent"] if scored_matches else 0.0
    avg_sim = round(sum(m["similarity_percent"] for m in scored_matches) / len(scored_matches), 2)

    if max_sim >= 55.0:
        risk_level = "high"
    elif max_sim >= 25.0:
        risk_level = "moderate"
    else:
        risk_level = "low"

    return {
        "duplication_score": max_sim,
        "average_similarity": avg_sim,
        "risk_level": risk_level,
        "compared_count": len(valid_corpus),
        "matches": [m for m in scored_matches[:top_k] if m["similarity_percent"] > 0.0],
        "note": f"Compared against {len(valid_corpus)} real record(s) using TF-IDF (1-2 gram) cosine similarity.",
    }

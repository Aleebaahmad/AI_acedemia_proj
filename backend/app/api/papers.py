"""Research paper upload and document analysis endpoints."""

import json
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import PaperAnalysis, Project, User
from app.schemas.research import PaperAnalysisOut
from app.services.corpus_helper import build_reference_corpus, serialize_paper
from app.services.paper_analyzer import analyze_paper_document


router = APIRouter(prefix="/api/v1/papers", tags=["Paper Analysis"])


@router.get("", response_model=List[PaperAnalysisOut])
def list_papers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[PaperAnalysisOut]:
    """List research paper analyses uploaded by the authenticated researcher."""
    rows = (
        db.query(PaperAnalysis)
        .filter(PaperAnalysis.user_id == current_user.id)
        .order_by(PaperAnalysis.created_at.desc())
        .all()
    )
    return [serialize_paper(p) for p in rows]


@router.post("/upload", response_model=PaperAnalysisOut, status_code=status.HTTP_201_CREATED)
async def upload_and_analyze_paper(
    file: UploadFile = File(...),
    project_id: Optional[int] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaperAnalysisOut:
    """Upload a PDF, TXT, or MD research document and analyze sections, keywords, and overlap."""
    if project_id is not None:
        proj = (
            db.query(Project)
            .filter(Project.id == project_id, Project.user_id == current_user.id)
            .first()
        )
        if proj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced project not found.",
            )

    filename = (file.filename or "document.txt").split("/")[-1].split("\\")[-1]
    lower_name = filename.lower()
    if not lower_name.endswith((".pdf", ".txt", ".md")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Supported formats: .pdf, .txt, .md",
        )

    content_length = file.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > 10 * 1024 * 1024:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="File exceeds maximum allowed size of 10 MB.",
                )
        except ValueError:
            pass

    content = await file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds maximum allowed size of 10 MB.",
        )
    corpus = build_reference_corpus(db, user_id=current_user.id)
    result = analyze_paper_document(filename=filename, content=content, corpus_items=corpus)

    record = PaperAnalysis(
        user_id=current_user.id,
        project_id=project_id,
        filename=filename,
        file_type=result["file_type"],
        word_count=result["word_count"],
        page_count=result["page_count"],
        detected_sections=json.dumps(result["detected_sections"]),
        top_keywords=json.dumps(result["top_keywords"]),
        duplication_score=result["duplication_score"],
        matched_projects=json.dumps(result["matched_projects"]),
        summary_notes=json.dumps(result["summary_notes"]),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return serialize_paper(record)


@router.delete("/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_paper(
    paper_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete an uploaded paper analysis record owned by the current researcher."""
    record = (
        db.query(PaperAnalysis)
        .filter(PaperAnalysis.id == paper_id, PaperAnalysis.user_id == current_user.id)
        .first()
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper analysis not found.")
    db.delete(record)
    db.commit()

"""Research project CRUD and AI analysis execution endpoints."""

import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.research import Project, User
from app.schemas.research import ProjectCreate, ProjectOut, ProjectUpdate
from app.services.corpus_helper import run_full_project_analysis, serialize_project


router = APIRouter(prefix="/api/v1/projects", tags=["Projects"])


def _get_owned_project(db: Session, project_id: int, user_id: str) -> Project:
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
    if proj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return proj


@router.get("", response_model=List[ProjectOut])
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ProjectOut]:
    """List all research projects owned by the authenticated researcher."""
    rows = (
        db.query(Project)
        .filter(Project.user_id == current_user.id)
        .order_by(Project.updated_at.desc())
        .all()
    )
    return [serialize_project(p) for p in rows]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Create a new research project and run initial AI evaluation automatically."""
    proj = Project(
        user_id=current_user.id,
        title=payload.title.strip(),
        domain=payload.domain.strip(),
        abstract=payload.abstract.strip(),
        problem_statement=payload.problem_statement.strip(),
        methodology=payload.methodology.strip() if payload.methodology else None,
        keywords=payload.keywords.strip() if payload.keywords else None,
        status="submitted",
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)

    analysis = run_full_project_analysis(
        db=db,
        user_id=current_user.id,
        title=proj.title,
        domain=proj.domain,
        abstract=proj.abstract,
        problem_statement=proj.problem_statement,
        methodology=proj.methodology,
        keywords=proj.keywords,
        exclude_project_id=proj.id,
    )
    proj.duplication_score = analysis["duplication"]["duplication_score"]
    proj.novelty_score = analysis["novelty"]["novelty_score"]
    proj.clarity_score = analysis["quality"]["clarity_score"]
    proj.analysis_summary = json.dumps(analysis)
    proj.status = "analyzed"
    db.commit()
    db.refresh(proj)
    return serialize_project(proj)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Fetch a single project owned by the current researcher."""
    proj = _get_owned_project(db, project_id, current_user.id)
    return serialize_project(proj)


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Update project fields."""
    proj = _get_owned_project(db, project_id, current_user.id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(proj, field, value.strip() if isinstance(value, str) else value)
    if updates:
        proj.analysis_summary = None
        proj.duplication_score = None
        proj.novelty_score = None
        proj.clarity_score = None
        proj.status = "submitted"
    db.commit()
    db.refresh(proj)
    return serialize_project(proj)


@router.post("/{project_id}/analyze", response_model=ProjectOut)
def reanalyze_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Re-run duplication, novelty, and clarity analysis against the latest corpus."""
    proj = _get_owned_project(db, project_id, current_user.id)
    analysis = run_full_project_analysis(
        db=db,
        user_id=current_user.id,
        title=proj.title,
        domain=proj.domain,
        abstract=proj.abstract,
        problem_statement=proj.problem_statement,
        methodology=proj.methodology,
        keywords=proj.keywords,
        exclude_project_id=proj.id,
    )
    proj.duplication_score = analysis["duplication"]["duplication_score"]
    proj.novelty_score = analysis["novelty"]["novelty_score"]
    proj.clarity_score = analysis["quality"]["clarity_score"]
    proj.analysis_summary = json.dumps(analysis)
    proj.status = "analyzed"
    db.commit()
    db.refresh(proj)
    return serialize_project(proj)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a project owned by the current researcher."""
    proj = _get_owned_project(db, project_id, current_user.id)
    db.delete(proj)
    db.commit()

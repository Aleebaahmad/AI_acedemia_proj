"""Research project CRUD and AI analysis execution endpoints."""

import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, get_effective_roles
from app.database.session import get_db
from app.models.research import Notification, Project, ProjectRevision, User
from app.schemas.research import ProjectCreate, ProjectOut, ProjectUpdate
from app.services.corpus_helper import run_full_project_analysis, serialize_project


router = APIRouter(prefix="/api/v1/projects", tags=["Projects"])


def _get_owned_project(db: Session, project_id: int, user_id: str) -> Project:
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
    if proj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return proj


def _get_readable_project(db: Session, project_id: int, current_user: User) -> Project:
    proj = db.query(Project).filter(Project.id == project_id).first()
    if proj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    if proj.user_id == current_user.id:
        return proj
    roles = get_effective_roles(current_user)
    if roles & {"coordinator", "hod", "administrator"}:
        return proj
    if proj.supervisor_id == current_user.id or proj.co_supervisor_id == current_user.id:
        return proj
    if proj.is_public_repository:
        return proj
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")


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
        department=payload.department.strip() if payload.department else current_user.department,
        academic_year=payload.academic_year.strip() if payload.academic_year else "2026",
        abstract=payload.abstract.strip(),
        problem_statement=payload.problem_statement.strip(),
        objectives=payload.objectives.strip() if payload.objectives else None,
        proposed_solution=payload.proposed_solution.strip() if payload.proposed_solution else None,
        methodology=payload.methodology.strip() if payload.methodology else None,
        limitations=payload.limitations.strip() if payload.limitations else None,
        keywords=payload.keywords.strip() if payload.keywords else None,
        deadline=payload.deadline.strip() if payload.deadline else None,
        status="submitted",
        review_status="pending",
        progress_percent=10,
        version=1,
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
        objectives=proj.objectives,
        proposed_solution=proj.proposed_solution,
    )
    proj.duplication_score = analysis["duplication"]["duplication_score"]
    proj.novelty_score = analysis["novelty"]["novelty_score"]
    proj.clarity_score = analysis["quality"]["clarity_score"]
    proj.analysis_summary = json.dumps(analysis)
    proj.status = "analyzed"

    db.add(
        ProjectRevision(
            project_id=proj.id,
            version=1,
            title=proj.title,
            abstract=proj.abstract,
            problem_statement=proj.problem_statement,
            objectives=proj.objectives,
            proposed_solution=proj.proposed_solution,
            methodology=proj.methodology,
            novelty_score=proj.novelty_score,
            duplication_score=proj.duplication_score,
            change_note="Initial proposal submission",
        )
    )
    db.add(
        Notification(
            user_id=current_user.id,
            title="Proposal analyzed",
            message=f"“{proj.title}” completed AI novelty and duplication analysis.",
            category="proposal",
            link=f"/projects/{proj.id}",
        )
    )
    db.commit()
    db.refresh(proj)
    return serialize_project(proj, owner_name=current_user.full_name)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Fetch a single project owned by the caller or authorized for their faculty role."""
    proj = _get_readable_project(db, project_id, current_user)
    owner = db.get(User, proj.user_id)
    sup = db.get(User, proj.supervisor_id) if proj.supervisor_id else None
    co_sup = db.get(User, proj.co_supervisor_id) if proj.co_supervisor_id else None
    return serialize_project(
        proj,
        owner_name=owner.full_name if owner else None,
        supervisor_name=sup.full_name if sup else None,
        co_supervisor_name=co_sup.full_name if co_sup else None,
    )


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Update project fields and record a revision snapshot."""
    proj = _get_owned_project(db, project_id, current_user.id)
    updates = payload.model_dump(exclude_unset=True)
    change_note = updates.pop("change_note", None) or "Proposal updated"
    content_fields = {"title", "domain", "abstract", "problem_statement", "objectives", "proposed_solution", "methodology", "keywords", "limitations"}
    content_changed = bool(content_fields & set(updates.keys()))
    for field, value in updates.items():
        setattr(proj, field, value.strip() if isinstance(value, str) else value)
    if content_changed:
        proj.analysis_summary = None
        proj.duplication_score = None
        proj.novelty_score = None
        proj.clarity_score = None
        proj.status = "submitted"
        proj.version = (proj.version or 1) + 1
        db.add(
            ProjectRevision(
                project_id=proj.id,
                version=proj.version,
                title=proj.title,
                abstract=proj.abstract,
                problem_statement=proj.problem_statement,
                objectives=proj.objectives,
                proposed_solution=proj.proposed_solution,
                methodology=proj.methodology,
                novelty_score=None,
                duplication_score=None,
                change_note=change_note,
            )
        )
    db.commit()
    db.refresh(proj)
    return serialize_project(proj, owner_name=current_user.full_name)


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
        objectives=proj.objectives,
        proposed_solution=proj.proposed_solution,
    )
    proj.duplication_score = analysis["duplication"]["duplication_score"]
    proj.novelty_score = analysis["novelty"]["novelty_score"]
    proj.clarity_score = analysis["quality"]["clarity_score"]
    proj.analysis_summary = json.dumps(analysis)
    proj.status = "analyzed"
    db.commit()
    db.refresh(proj)
    return serialize_project(proj, owner_name=current_user.full_name)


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

"""Platform API endpoints for Student & Faculty portals (Repository, Gaps, Assistant, Supervision, Analytics)."""

import json
import re
from collections import Counter
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import get_current_user, get_effective_roles, require_roles
from app.database.session import get_db
from app.models.invoices import Application, Instructor, SupervisorRequest
from app.models.research import (
    CoordinatorAlert,
    Notification,
    PaperAnalysis,
    Project,
    ProjectRevision,
    ProposalReview,
    Report,
    ResearchRecord,
    SupervisionNote,
    User,
)
from app.schemas.research import (
    AssistantRequest,
    FacultyProgressUpdate,
    ProposalReviewCreate,
    StudentProgressUpdateCreate,
    SupervisionDecisionRequest,
    SupervisionNoteCreate,
    SupervisionNoteUpdate,
)
from app.services import approval_service
from app.services.corpus_helper import serialize_paper, serialize_project
from app.services.external_research import search_dblp, search_semantic_scholar


router = APIRouter(prefix="/api/v1", tags=["Platform"])

WORD_RE = re.compile(r"[a-zA-Z]{3,}")
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "using", "based", "into",
    "over", "such", "their", "which", "have", "will", "been", "more", "than", "also",
    "through", "across", "within", "between", "system", "model", "data", "study",
    "project", "research", "approach", "method", "proposed", "proposal", "abstract",
}


def _can_manage_department(user: User) -> bool:
    return bool(get_effective_roles(user) & {"coordinator", "hod", "administrator"})


def _can_access_project_as_faculty(user: User, project: Project) -> bool:
    if _can_manage_department(user):
        return True
    return project.supervisor_id == user.id or project.co_supervisor_id == user.id


def _create_notification(
    db: Session,
    user_id: str,
    title: str,
    message: str,
    category: str = "system",
    link: Optional[str] = None,
) -> None:
    db.add(
        Notification(
            user_id=user_id,
            title=title,
            message=message,
            category=category,
            link=link,
        )
    )


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

@router.get("/notifications")
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return notifications belonging only to the signed-in user."""
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(100)
        .all()
    )
    unread_count = sum(1 for row in rows if not row.is_read)
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": row.id,
                "title": row.title,
                "message": row.message,
                "category": row.category,
                "link": row.link,
                "is_read": bool(row.is_read),
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
    }


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    row = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    row.is_read = True
    db.commit()
    return {"id": row.id, "is_read": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read.is_(False),
    ).update({"is_read": True})
    db.commit()
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Project Revisions & Reviews (accessible to owner or authorized faculty)
# ---------------------------------------------------------------------------

def _assert_project_read_access(db: Session, project_id: int, current_user: User) -> Project:
    proj = db.get(Project, project_id)
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if proj.user_id == current_user.id:
        return proj
    if _can_access_project_as_faculty(current_user, proj):
        return proj
    raise HTTPException(status_code=404, detail="Project not found.")


@router.get("/projects/{project_id}/revisions")
def get_project_revisions(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    _assert_project_read_access(db, project_id, current_user)
    rows = (
        db.query(ProjectRevision)
        .filter(ProjectRevision.project_id == project_id)
        .order_by(ProjectRevision.version.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "version": r.version,
            "title": r.title,
            "abstract": r.abstract,
            "problem_statement": r.problem_statement,
            "objectives": r.objectives,
            "proposed_solution": r.proposed_solution,
            "methodology": r.methodology,
            "novelty_score": r.novelty_score,
            "duplication_score": r.duplication_score,
            "change_note": r.change_note,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/projects/{project_id}/reviews")
def get_project_reviews(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    _assert_project_read_access(db, project_id, current_user)
    rows = (
        db.query(ProposalReview)
        .filter(ProposalReview.project_id == project_id)
        .order_by(ProposalReview.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "project_id": r.project_id,
            "reviewer_name": r.reviewer_name,
            "reviewer_role": r.reviewer_role,
            "project_version": r.project_version,
            "ai_novelty_score": r.ai_novelty_score,
            "ai_duplication_score": r.ai_duplication_score,
            "ai_classification": r.ai_classification,
            "decision": r.decision,
            "reason": r.reason,
            "comments": r.comments,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Searchable Repository (strictly respects access levels)
# ---------------------------------------------------------------------------

@router.get("/repository/corpus-status")
def get_corpus_status(
    _: User = Depends(require_roles("coordinator", "hod", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Report usable live corpus sources and counts without exposing private projects."""
    projects = db.query(Project).all()
    public_projects = sum(1 for project in projects if project.is_public_repository)
    private_projects = len(projects) - public_projects
    research_records = db.query(ResearchRecord).count()
    from app.services.duplication_engine import load_local_dataset_records
    dataset_records = len(load_local_dataset_records())
    usable_records = public_projects + research_records + dataset_records
    return {
        "usable_record_count": usable_records,
        "public_projects": public_projects,
        "private_projects": private_projects,
        "private_projects_excluded_from_comparison": private_projects,
        "imported_research_records": research_records,
        "dataset_records": dataset_records,
        "index_status": "fallback_live_scan",
        "semantic_index_status": "not_configured",
        "limitations": [
            "Comparisons currently use live TF-IDF/Jaccard scans.",
            "Private projects are included only for their own owner's analysis.",
            "FAISS and persisted embedding vectors are not yet rebuilt.",
        ],
    }

@router.get("/repository")
def search_repository(
    q: str = Query(default=""),
    domain: str = Query(default=""),
    academic_year: str = Query(default=""),
    department: str = Query(default=""),
    technology: str = Query(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Search approved/public departmental FYPs, caller's own projects, and imported scholarly records."""
    roles = get_effective_roles(current_user)
    is_dept_viewer = bool(roles & {"coordinator", "hod", "administrator"})

    proj_query = db.query(Project)
    if not is_dept_viewer:
        proj_query = proj_query.filter(
            or_(Project.is_public_repository.is_(True), Project.user_id == current_user.id)
        )
    projects = proj_query.order_by(Project.updated_at.desc()).all()

    term = q.strip().lower()
    dom = domain.strip().lower()
    yr = academic_year.strip().lower()
    dept = department.strip().lower()
    tech = technology.strip().lower()

    results: List[Dict[str, Any]] = []
    domains_set = set()
    years_set = set()
    departments_set = set()

    for p in projects:
        p_domain = p.domain or "General"
        p_year = p.academic_year or str(p.created_at.year if p.created_at else "")
        p_dept = p.department or "Computer Science"
        domains_set.add(p_domain)
        if p_year:
            years_set.add(p_year)
        departments_set.add(p_dept)

        blob = " ".join(
            [p.title or "", p_domain, p.abstract or "", p.keywords or "", p.methodology or ""]
        ).lower()
        if term and term not in blob:
            continue
        if dom and dom not in p_domain.lower():
            continue
        if yr and yr != p_year.lower():
            continue
        if dept and dept not in p_dept.lower():
            continue
        if tech and tech not in blob:
            continue

        results.append(
            {
                "id": f"project-{p.id}",
                "project_id": p.id,
                "record_type": "departmental_fyp" if p.is_public_repository else "my_proposal",
                "title": p.title,
                "domain": p_domain,
                "department": p_dept,
                "academic_year": p_year,
                "abstract": p.abstract[:280] + ("..." if len(p.abstract) > 280 else ""),
                "keywords": p.keywords or "",
                "methodology": (p.methodology or "")[:180],
                "novelty_score": p.novelty_score,
                "duplication_score": p.duplication_score,
                "status": p.status,
                "is_owner": p.user_id == current_user.id,
            }
        )

    external_records = db.query(ResearchRecord).order_by(ResearchRecord.created_at.desc()).all()
    for rec in external_records:
        blob = " ".join([rec.title or "", rec.abstract or "", rec.publication or "", rec.source or ""]).lower()
        if term and term not in blob:
            continue
        if dom and dom not in blob:
            continue
        if yr and str(rec.year or "") != yr:
            continue
        if tech and tech not in blob:
            continue
        try:
            authors = json.loads(rec.authors or "[]")
        except (ValueError, TypeError):
            authors = []
        results.append(
            {
                "id": f"external-{rec.id}",
                "record_type": "imported_paper",
                "title": rec.title,
                "domain": rec.publication or rec.source,
                "department": rec.source.upper(),
                "academic_year": str(rec.year or ""),
                "abstract": (rec.abstract or "")[:280],
                "keywords": ", ".join(authors[:4]),
                "methodology": "",
                "url": rec.url,
                "source": rec.source,
                "is_owner": rec.user_id == current_user.id,
            }
        )

    return {
        "total": len(results),
        "records": results,
        "filters": {
            "domains": sorted(domains_set),
            "years": sorted(years_set, reverse=True),
            "departments": sorted(departments_set),
        },
        "access_scope": "departmental_full" if is_dept_viewer else "public_and_own_records",
    }


# ---------------------------------------------------------------------------
# Research Gap Explorer (evidence-labeled potential directions)
# ---------------------------------------------------------------------------

@router.get("/research-gaps")
def explore_research_gaps(
    domain: str = Query(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Identify potential research directions grounded in accessible projects and imported records."""
    roles = get_effective_roles(current_user)
    is_dept = bool(roles & {"coordinator", "hod", "administrator"})
    query = db.query(Project)
    if not is_dept:
        query = query.filter(or_(Project.is_public_repository.is_(True), Project.user_id == current_user.id))
    projects = query.all()
    ext_records = db.query(ResearchRecord).all()

    if domain.strip():
        d_low = domain.strip().lower()
        projects = [p for p in projects if d_low in (p.domain or "").lower() or d_low in (p.title or "").lower()]

    domain_counts: Counter[str] = Counter()
    keyword_counts: Counter[str] = Counter()
    documented_limitations: List[Dict[str, Any]] = []

    for p in projects:
        d = (p.domain or "General").strip()
        domain_counts[d] += 1
        blob = " ".join([p.title or "", p.keywords or "", p.methodology or "", p.abstract or ""])
        for word in WORD_RE.findall(blob.lower()):
            if word not in STOPWORDS:
                keyword_counts[word] += 1
        if p.limitations and p.limitations.strip():
            documented_limitations.append(
                {
                    "project_id": p.id,
                    "title": p.title,
                    "domain": d,
                    "limitation": p.limitations.strip(),
                }
            )

    underexplored = []
    if domain_counts:
        avg_count = sum(domain_counts.values()) / len(domain_counts)
        for dom_name, count in domain_counts.most_common():
            if count <= max(1, int(avg_count)):
                underexplored.append(
                    {
                        "label": "Potential research direction",
                        "domain": dom_name,
                        "existing_projects": count,
                        "rationale": f"Only {count} accessible record(s) cover '{dom_name}' compared with higher-density areas in the repository.",
                    }
                )

    suggestions = []
    for item in documented_limitations[:6]:
        suggestions.append(
            {
                "label": "Potential research direction",
                "type": "documented_limitation",
                "title": f"Address limitation in {item['title']}",
                "domain": item["domain"],
                "evidence": item["limitation"],
            }
        )
    top_terms = [w for w, _ in keyword_counts.most_common(6)]
    if len(top_terms) >= 2:
        suggestions.append(
            {
                "label": "Potential research direction",
                "type": "cross_topic_synthesis",
                "title": f"Combine '{top_terms[0]}' with evaluation benchmarks in '{top_terms[1]}'",
                "domain": domain.strip() or "Cross-Domain",
                "evidence": f"Frequently appearing repository concepts: {', '.join(top_terms)}.",
            }
        )

    return {
        "analyzed_projects": len(projects),
        "imported_records": len(ext_records),
        "domain_distribution": [{"domain": k, "count": v} for k, v in domain_counts.most_common(10)],
        "frequent_concepts": [{"term": k, "count": v} for k, v in keyword_counts.most_common(12)],
        "underexplored_areas": underexplored[:6],
        "potential_directions": suggestions,
        "disclaimer": "All suggestions are labelled as potential research directions derived from accessible repository records, not verified literature gaps.",
    }


# ---------------------------------------------------------------------------
# AI Research Assistant (grounded, never fabricates citations)
# ---------------------------------------------------------------------------

@router.post("/assistant/suggest")
def assistant_suggest(
    payload: AssistantRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Generate structured research guidance and optional real external scholarly results."""
    _ = current_user
    topic = payload.topic.strip()
    domain = (payload.domain or "").strip() or "Computer Science"
    raw_tokens = [w for w in WORD_RE.findall(topic.lower()) if w not in STOPWORDS]
    core_phrase = " ".join(raw_tokens[:4]) if raw_tokens else topic.lower()

    # Check matching keywords inside accessible corpus
    corpus_terms: Counter[str] = Counter()
    for rec in db.query(ResearchRecord).limit(100).all():
        for w in WORD_RE.findall((rec.title + " " + rec.abstract).lower()):
            if w not in STOPWORDS and w in (topic.lower() + " " + domain.lower()):
                corpus_terms[w] += 1

    suggested_titles = [
        f"Evaluating {topic}: A Comparative Empirical Study in {domain}",
        f"Context-Aware Framework for {topic} Using Interpretable Baselines",
        f"Scalable and Privacy-Preserving Approaches to {topic}",
        f"Benchmarking {topic} Under Resource-Constrained {domain} Settings",
    ]
    refined_problem = (
        f"Existing approaches to {topic} in {domain} face measurable challenges in scalability, generalization, "
        f"or evaluation rigor. This project aims to formalize the gap, define quantitative benchmarks, "
        f"and empirically evaluate a reproducible solution against established baselines."
    )
    keyword_recs = list(
        dict.fromkeys(
            raw_tokens[:6]
            + [domain.lower(), "empirical evaluation", "baseline comparison", "reproducibility", "benchmark"]
        )
    )[:10]

    domain_angles = [
        {"angle": "Dataset & Benchmark Design", "description": f"Curate or validate a domain-specific dataset for {core_phrase} with clear annotation rules."},
        {"angle": "Explainability & Trust", "description": f"Provide interpretable outputs and error analysis so stakeholders can audit {core_phrase} decisions."},
        {"angle": "Efficiency & Deployment", "description": f"Optimize latency, memory, and robustness for real-world {domain} constraints."},
        {"angle": "Cross-Domain Transfer", "description": f"Test whether models trained for {core_phrase} generalize to related academic or regional datasets."},
    ]

    external_papers: List[Dict[str, Any]] = []
    external_status = "not_requested"
    if payload.include_external or payload.mode == "paper_discovery":
        s2 = search_semantic_scholar(topic, limit=5)
        dblp = search_dblp(topic, limit=5)
        external_papers = s2 + dblp
        external_status = "live_results" if external_papers else "no_results_or_offline"

    return {
        "mode": payload.mode,
        "topic": topic,
        "domain": domain,
        "suggested_titles": suggested_titles,
        "refined_problem_statement": refined_problem,
        "recommended_keywords": keyword_recs,
        "domain_angles": domain_angles,
        "external_papers": external_papers,
        "external_status": external_status,
        "disclaimer": (
            "Title, phrasing, and keyword suggestions are structured writing prompts. "
            "Scholarly references are shown strictly when returned live from Semantic Scholar or DBLP — no citations are fabricated."
        ),
    }


# ---------------------------------------------------------------------------
# Student Portfolio
# ---------------------------------------------------------------------------

@router.get("/portfolio")
def get_student_portfolio(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return the signed-in student's own academic research portfolio."""
    projects = (
        db.query(Project)
        .filter(Project.user_id == current_user.id)
        .order_by(Project.updated_at.desc())
        .all()
    )
    reports = (
        db.query(Report)
        .filter(Report.user_id == current_user.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    papers = (
        db.query(PaperAnalysis)
        .filter(PaperAnalysis.user_id == current_user.id)
        .order_by(PaperAnalysis.created_at.desc())
        .all()
    )
    domains = sorted({p.domain for p in projects if p.domain})
    return {
        "profile": {
            "full_name": current_user.full_name,
            "email": current_user.email,
            "institution": current_user.institution,
            "department": current_user.department,
            "bio": current_user.bio,
            "research_interests": current_user.research_interests,
            "role": current_user.role,
        },
        "stats": {
            "total_projects": len(projects),
            "approved_projects": sum(1 for p in projects if p.review_status == "approved" or p.status == "approved"),
            "completed_projects": sum(1 for p in projects if p.status == "completed"),
            "reports_generated": len(reports),
            "documents_analyzed": len(papers),
            "domains": domains,
        },
        "projects": [serialize_project(p, owner_name=current_user.full_name) for p in projects],
        "reports": [
            {
                "id": r.id,
                "title": r.title,
                "project_id": r.project_id,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in reports
        ],
    }


# ---------------------------------------------------------------------------
# Faculty Directory (authenticated read-only; emails restricted to admin)
# ---------------------------------------------------------------------------

@router.get("/faculty/directory")
def list_faculty_directory(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Return the faculty directory. Email addresses are visible only to administrators."""
    is_admin = "administrator" in get_effective_roles(current_user)
    rows = db.query(Instructor).order_by(Instructor.name.asc()).all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "designation": row.designation,
            "role": row.role,
            "instructor_type": row.instructor_type,
            "department": row.department,
            "area_of_interest": row.area_of_interest,
            "email": row.email if is_admin else None,
            "has_email": bool(row.email and row.email.strip()),
        }
        for row in rows
    ]


# ---------------------------------------------------------------------------
# Faculty Portal Endpoints (strict RBAC)
# ---------------------------------------------------------------------------

@router.get("/faculty/dashboard")
def get_faculty_dashboard(
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return real faculty KPIs, pending reviews, alerts, and recent submissions."""
    is_dept = _can_manage_department(current_user)
    proj_query = db.query(Project)
    if not is_dept:
        proj_query = proj_query.filter(
            or_(Project.supervisor_id == current_user.id, Project.co_supervisor_id == current_user.id)
        )
    projects = proj_query.order_by(Project.updated_at.desc()).all()

    student_ids = {p.user_id for p in projects}
    users_by_id = {u.id: u for u in db.query(User).filter(User.id.in_(student_ids)).all()} if student_ids else {}

    pending_proposals = [p for p in projects if (p.review_status or "pending") in ("pending", "in_review")]
    approved_proposals = [p for p in projects if p.review_status == "approved" or p.status == "approved"]
    revision_requests = [p for p in projects if p.review_status == "revision_requested" or p.status == "revision_requested"]
    deadlines = [
        {"project_id": p.id, "title": p.title, "deadline": p.deadline, "student_name": users_by_id[p.user_id].full_name if p.user_id in users_by_id else "Student"}
        for p in projects
        if p.deadline
    ][:6]

    domain_counts: Counter[str] = Counter((p.domain or "General").strip() for p in projects)
    alerts = []
    if is_dept:
        db_alerts = db.query(CoordinatorAlert).order_by(CoordinatorAlert.created_at.desc()).limit(5).all()
        alerts = [
            {
                "id": a.id,
                "severity": a.severity,
                "category": a.category,
                "aspect": a.aspect,
                "trend": a.trend,
                "recommendation": a.recommendation,
            }
            for a in db_alerts
        ]

    # Include real supervision request & invoice approval counts
    pending_invoice_approvals = 0
    pending_supervision_requests = 0
    accepted_supervision_requests = 0
    instructor = db.query(Instructor).filter(Instructor.user_id == current_user.id).first()
    if instructor:
        pending_invoice_approvals = (
            db.query(Application)
            .filter(
                or_(Application.recipient_id == instructor.id, Application.teacher_id == instructor.id),
                Application.status.like("Pending%"),
            )
            .count()
        )
        sup_reqs = (
            db.query(SupervisorRequest)
            .filter(
                or_(
                    SupervisorRequest.instructor_id == instructor.id,
                    SupervisorRequest.co_supervisor_id == instructor.id,
                    SupervisorRequest.hod_id == instructor.id,
                )
            )
            .all()
        )
        pending_supervision_requests = sum(1 for r in sup_reqs if (r.status or "").startswith("Pending"))
        accepted_supervision_requests = sum(1 for r in sup_reqs if r.status == "Approved")
        pending_invoice_approvals += pending_supervision_requests

    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )
    recent_notifs = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    )
    recent_activities = [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "link": n.link,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in recent_notifs
    ]
    active_projects = sum(
        1 for p in projects if p.status not in ("completed", "rejected")
    )

    return {
        "scope": "departmental" if is_dept else "assigned",
        "assigned_students": len(student_ids),
        "total_proposals": len(projects),
        "active_projects": active_projects,
        "pending_proposals": len(pending_proposals),
        "awaiting_review": len(pending_proposals),
        "approved_proposals": len(approved_proposals),
        "revision_requests": len(revision_requests),
        "pending_supervision_requests": pending_supervision_requests,
        "accepted_supervision_requests": accepted_supervision_requests,
        "pending_approvals": pending_invoice_approvals,
        "unread_notifications": unread_notifications,
        "average_progress": round(sum(p.progress_percent or 0 for p in projects) / len(projects), 1) if projects else 0.0,
        "recent_submissions": [
            serialize_project(p, owner_name=users_by_id[p.user_id].full_name if p.user_id in users_by_id else None)
            for p in projects[:6]
        ],
        "recent_activities": recent_activities,
        "upcoming_deadlines": deadlines,
        "research_trends": [{"domain": k, "count": v} for k, v in domain_counts.most_common(8)],
        "alerts": alerts,
    }


@router.get("/faculty/proposals")
def list_faculty_proposals(
    status_filter: str = Query(default=""),
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List proposals authorized for review by the signed-in faculty member."""
    is_dept = _can_manage_department(current_user)
    query = db.query(Project)
    if not is_dept:
        query = query.filter(
            or_(Project.supervisor_id == current_user.id, Project.co_supervisor_id == current_user.id)
        )
    if status_filter.strip():
        query = query.filter(Project.review_status == status_filter.strip())
    rows = query.order_by(Project.updated_at.desc()).all()
    user_ids = {p.user_id for p in rows}
    users_by_id = {u.id: u for u in db.query(User).filter(User.id.in_(user_ids)).all()} if user_ids else {}
    return [
        serialize_project(p, owner_name=users_by_id[p.user_id].full_name if p.user_id in users_by_id else "Student").model_dump()
        for p in rows
    ]


@router.post("/faculty/proposals/{project_id}/review", status_code=status.HTTP_201_CREATED)
def submit_proposal_review(
    project_id: int,
    payload: ProposalReviewCreate,
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Record a human-in-the-loop faculty decision strictly separate from AI recommendations."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    if not _can_access_project_as_faculty(current_user, project):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to review an unassigned student proposal.",
        )

    ai_snapshot_obj: Dict[str, Any] = {}
    if project.analysis_summary:
        try:
            ai_snapshot_obj = json.loads(project.analysis_summary)
        except json.JSONDecodeError:
            ai_snapshot_obj = {}
    ai_novelty_cls = (ai_snapshot_obj.get("novelty") or {}).get("classification")

    review = ProposalReview(
        project_id=project.id,
        reviewer_id=current_user.id,
        reviewer_name=current_user.full_name,
        reviewer_role=current_user.role,
        project_version=project.version or 1,
        ai_novelty_score=project.novelty_score,
        ai_duplication_score=project.duplication_score,
        ai_classification=ai_novelty_cls,
        ai_snapshot=json.dumps(ai_snapshot_obj),
        decision=payload.decision,
        reason=payload.reason.strip(),
        comments=payload.comments.strip() if payload.comments else None,
    )
    db.add(review)

    if payload.decision == "approved":
        project.review_status = "approved"
        project.status = "approved"
        if payload.progress_percent is not None:
            project.progress_percent = payload.progress_percent
        else:
            project.progress_percent = max(project.progress_percent or 0, 40)
        if payload.publish_to_repository:
            project.is_public_repository = True
    elif payload.decision == "revision_requested":
        project.review_status = "revision_requested"
        project.status = "revision_requested"
    elif payload.decision == "rejected":
        project.review_status = "rejected"
        project.status = "rejected"
    else:
        project.review_status = "in_review"

    _create_notification(
        db,
        user_id=project.user_id,
        title=f"Proposal review: {payload.decision.replace('_', ' ').title()}",
        message=f"{current_user.full_name} reviewed “{project.title}”: {payload.reason.strip()[:140]}",
        category="review",
        link=f"/projects/{project.id}",
    )
    db.commit()
    db.refresh(review)

    return {
        "id": review.id,
        "project_id": review.project_id,
        "reviewer_name": review.reviewer_name,
        "reviewer_role": review.reviewer_role,
        "decision": review.decision,
        "reason": review.reason,
        "comments": review.comments,
        "ai_novelty_score": review.ai_novelty_score,
        "ai_duplication_score": review.ai_duplication_score,
        "ai_classification": review.ai_classification,
        "created_at": review.created_at.isoformat() if review.created_at else None,
    }


@router.get("/faculty/students")
def list_faculty_students(
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List assigned students (for supervisors) or departmental students (for coordinator/HOD/admin)."""
    is_dept = _can_manage_department(current_user)
    proj_query = db.query(Project)
    if not is_dept:
        proj_query = proj_query.filter(
            or_(Project.supervisor_id == current_user.id, Project.co_supervisor_id == current_user.id)
        )
    projects = proj_query.order_by(Project.updated_at.desc()).all()
    grouped: Dict[str, List[Project]] = {}
    for p in projects:
        grouped.setdefault(p.user_id, []).append(p)
    if not grouped:
        return []
    users = db.query(User).filter(User.id.in_(grouped.keys())).all()
    result = []
    for u in users:
        u_projects = grouped.get(u.id, [])
        result.append(
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "department": u.department,
                "institution": u.institution,
                "project_count": len(u_projects),
                "average_progress": round(sum(p.progress_percent or 0 for p in u_projects) / len(u_projects), 1),
                "projects": [
                    {
                        "id": p.id,
                        "title": p.title,
                        "domain": p.domain,
                        "status": p.status,
                        "review_status": p.review_status,
                        "progress_percent": p.progress_percent,
                        "deadline": p.deadline,
                    }
                    for p in u_projects
                ],
            }
        )
    return result


@router.get("/faculty/supervision/{project_id}/notes")
def list_supervision_notes(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List meeting notes and milestones for a project (student owner or authorized faculty)."""
    _assert_project_read_access(db, project_id, current_user)
    rows = (
        db.query(SupervisionNote)
        .filter(SupervisionNote.project_id == project_id)
        .order_by(SupervisionNote.created_at.desc())
        .all()
    )
    return [
        {
            "id": n.id,
            "project_id": n.project_id,
            "author_name": n.author_name,
            "note_type": n.note_type,
            "title": n.title,
            "content": n.content,
            "status": n.status,
            "due_date": n.due_date,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.post("/faculty/supervision/{project_id}/notes", status_code=status.HTTP_201_CREATED)
def create_supervision_note(
    project_id: int,
    payload: SupervisionNoteCreate,
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Add a meeting note, milestone, or action item to an assigned project."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not _can_access_project_as_faculty(current_user, project):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to add supervision notes for this student.",
        )

    note = SupervisionNote(
        project_id=project.id,
        author_id=current_user.id,
        author_name=current_user.full_name,
        note_type=payload.note_type,
        title=payload.title.strip(),
        content=payload.content.strip(),
        status=payload.status,
        due_date=payload.due_date.strip() if payload.due_date else None,
    )
    db.add(note)
    _create_notification(
        db,
        user_id=project.user_id,
        title=f"New {payload.note_type}: {payload.title.strip()}",
        message=f"{current_user.full_name} added a supervision note on “{project.title}”.",
        category="supervision",
        link=f"/projects/{project.id}",
    )
    db.commit()
    db.refresh(note)
    return {
        "id": note.id,
        "project_id": note.project_id,
        "author_name": note.author_name,
        "note_type": note.note_type,
        "title": note.title,
        "content": note.content,
        "status": note.status,
        "due_date": note.due_date,
        "created_at": note.created_at.isoformat() if note.created_at else None,
    }


@router.patch("/faculty/supervision/{project_id}/notes/{note_id}")
def update_supervision_note(
    project_id: int,
    note_id: int,
    payload: SupervisionNoteUpdate,
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Update status or content of a supervision note / milestone / student update."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not _can_access_project_as_faculty(current_user, project):
        raise HTTPException(status_code=403, detail="You are not authorized to update notes for this project.")

    note = (
        db.query(SupervisionNote)
        .filter(SupervisionNote.id == note_id, SupervisionNote.project_id == project_id)
        .first()
    )
    if note is None:
        raise HTTPException(status_code=404, detail="Supervision note not found.")

    if payload.status is not None:
        note.status = payload.status
    if payload.title is not None:
        note.title = payload.title.strip()
    if payload.content is not None:
        note.content = payload.content.strip()

    _create_notification(
        db,
        user_id=project.user_id,
        title=f"Milestone/update marked {note.status}",
        message=f"{current_user.full_name} updated “{note.title}” on “{project.title}”.",
        category="supervision",
        link=f"/projects/{project.id}",
    )
    db.commit()
    db.refresh(note)
    return {
        "id": note.id,
        "project_id": note.project_id,
        "author_name": note.author_name,
        "note_type": note.note_type,
        "title": note.title,
        "content": note.content,
        "status": note.status,
        "due_date": note.due_date,
        "created_at": note.created_at.isoformat() if note.created_at else None,
    }


@router.get("/faculty/supervision/{project_id}/documents")
def list_project_documents(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List analyzed research documents linked to a project (owner or authorized faculty)."""
    _assert_project_read_access(db, project_id, current_user)
    rows = (
        db.query(PaperAnalysis)
        .filter(PaperAnalysis.project_id == project_id)
        .order_by(PaperAnalysis.created_at.desc())
        .all()
    )
    return [serialize_paper(row).model_dump() for row in rows]


@router.post("/projects/{project_id}/updates", status_code=status.HTTP_201_CREATED)
def submit_student_progress_update(
    project_id: int,
    payload: StudentProgressUpdateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Allow a student owner to submit a progress update or revision response and notify supervisors."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    note = SupervisionNote(
        project_id=project.id,
        author_id=current_user.id,
        author_name=current_user.full_name,
        note_type=payload.update_type,
        title=payload.title.strip(),
        content=payload.content.strip(),
        status="open",
    )
    db.add(note)
    if payload.progress_percent is not None:
        project.progress_percent = payload.progress_percent
        if project.progress_percent >= 100 and project.status == "approved":
            project.status = "final_submission"

    for recipient_id in {project.supervisor_id, project.co_supervisor_id}:
        if recipient_id:
            _create_notification(
                db,
                user_id=recipient_id,
                title=f"Student {payload.update_type}: {payload.title.strip()}",
                message=f"{current_user.full_name} posted an update on “{project.title}”.",
                category="supervision",
                link="/faculty/supervision",
            )
    db.commit()
    db.refresh(note)
    return {
        "id": note.id,
        "project_id": note.project_id,
        "author_name": note.author_name,
        "note_type": note.note_type,
        "title": note.title,
        "content": note.content,
        "status": note.status,
        "due_date": note.due_date,
        "progress_percent": project.progress_percent,
        "created_at": note.created_at.isoformat() if note.created_at else None,
    }


@router.patch("/faculty/proposals/{project_id}/progress")
def update_proposal_progress(
    project_id: int,
    payload: FacultyProgressUpdate,
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Allow assigned faculty to update project progress percentage and lifecycle status."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if not _can_access_project_as_faculty(current_user, project):
        raise HTTPException(status_code=403, detail="You are not authorized to update progress for this project.")

    if payload.progress_percent is not None:
        project.progress_percent = payload.progress_percent
    if payload.status is not None:
        project.status = payload.status
        if payload.status in ("approved", "revision_requested", "rejected", "in_review"):
            project.review_status = payload.status

    detail_msg = payload.note.strip() if payload.note else f"Progress updated to {project.progress_percent}% (status: {project.status})."
    _create_notification(
        db,
        user_id=project.user_id,
        title="Project progress updated",
        message=f"{current_user.full_name} updated “{project.title}”: {detail_msg}",
        category="supervision",
        link=f"/projects/{project.id}",
    )
    db.commit()
    db.refresh(project)
    return {"id": project.id, "progress_percent": project.progress_percent, "status": project.status, "review_status": project.review_status}


@router.get("/faculty/supervision-requests")
def get_faculty_supervision_requests(
    status_filter: str = Query(default=""),
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
):
    """List incoming and historical supervision requests addressed to this faculty member."""
    return approval_service.list_faculty_supervision_requests(db, current_user, status_filter)


@router.post("/faculty/supervision-requests/{request_id}/decision")
def decide_faculty_supervision_request(
    request_id: int,
    payload: SupervisionDecisionRequest,
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
):
    """Accept or reject a supervision request addressed to this faculty member."""
    req = db.get(SupervisorRequest, request_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Supervision request not found.")
    if payload.decision == "approve":
        return approval_service.approve_supervisor_request_as_user(db, req.request_type, req.id, current_user)
    return approval_service.reject_supervisor_request_as_user(db, req.request_type, req.id, current_user, payload.note)


@router.get("/faculty/decision-history")
def get_decision_history(
    current_user: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """Return past faculty review decisions separated from AI scores."""
    is_dept = _can_manage_department(current_user)
    query = db.query(ProposalReview)
    if not is_dept:
        query = query.filter(ProposalReview.reviewer_id == current_user.id)
    rows = query.order_by(ProposalReview.created_at.desc()).limit(100).all()
    project_ids = {r.project_id for r in rows}
    projects_by_id = {p.id: p for p in db.query(Project).filter(Project.id.in_(project_ids)).all()} if project_ids else {}
    return [
        {
            "id": r.id,
            "project_id": r.project_id,
            "project_title": projects_by_id[r.project_id].title if r.project_id in projects_by_id else f"Project #{r.project_id}",
            "reviewer_name": r.reviewer_name,
            "reviewer_role": r.reviewer_role,
            "project_version": r.project_version,
            "ai_novelty_score": r.ai_novelty_score,
            "ai_duplication_score": r.ai_duplication_score,
            "ai_classification": r.ai_classification,
            "decision": r.decision,
            "reason": r.reason,
            "comments": r.comments,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/faculty/analytics")
def get_faculty_research_analytics(
    _: User = Depends(require_roles("supervisor", "co_supervisor", "hod", "instructor", "coordinator", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Compute real departmental research trends, approvals, and topic frequencies."""
    projects = db.query(Project).all()
    domain_counts: Counter[str] = Counter()
    year_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    keyword_counts: Counter[str] = Counter()

    for p in projects:
        d = (p.domain or "General").strip()
        domain_counts[d] += 1
        y = (p.academic_year or str(p.created_at.year if p.created_at else "Unknown")).strip()
        year_counts[y] += 1
        status_counts[p.review_status or "pending"] += 1
        for w in WORD_RE.findall(((p.keywords or "") + " " + (p.title or "")).lower()):
            if w not in STOPWORDS:
                keyword_counts[w] += 1

    avg_count = (sum(domain_counts.values()) / len(domain_counts)) if domain_counts else 0
    underexplored = [
        {"domain": k, "count": v, "evidence": f"Below average project count ({v} vs avg {avg_count:.1f})."}
        for k, v in domain_counts.most_common()
        if v <= max(1, int(avg_count))
    ]
    repeated_topics = [
        {"topic": k, "mentions": v}
        for k, v in keyword_counts.most_common(12)
        if v >= 2
    ]

    return {
        "total_projects": len(projects),
        "domain_distribution": [{"domain": k, "count": v} for k, v in domain_counts.most_common(12)],
        "year_activity": [{"year": k, "count": v} for k, v in sorted(year_counts.items())],
        "approval_breakdown": dict(status_counts),
        "emerging_topics": [{"topic": k, "mentions": v} for k, v in keyword_counts.most_common(10)],
        "repeated_topics": repeated_topics,
        "underexplored_areas": underexplored[:6],
        "evidence_note": f"Computed directly from {len(projects)} stored project record(s) in the AcademiaIQ database.",
    }

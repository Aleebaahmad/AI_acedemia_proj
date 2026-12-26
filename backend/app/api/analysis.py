"""Real-time research idea analysis endpoint (duplication, novelty, clarity)."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.core.security import require_roles
from app.database.session import get_db
from app.models.research import Project, User
from app.schemas.research import QuickAnalysisRequest
from app.services.corpus_helper import run_full_project_analysis


router = APIRouter(prefix="/api/v1/analysis", tags=["AI Analysis"])
try:
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA
    from sklearn.feature_extraction.text import TfidfVectorizer
    import numpy as np
except Exception:
    KMeans = PCA = TfidfVectorizer = np = None


@router.post("/quick")
def run_quick_analysis(
    payload: QuickAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Analyze a research idea draft against the real corpus without creating a project."""
    _ = current_user
    return run_full_project_analysis(
        db=db,
        user_id=current_user.id,
        title=payload.title.strip(),
        domain=payload.domain.strip(),
        abstract=payload.abstract.strip(),
        problem_statement=payload.problem_statement.strip(),
        methodology=payload.methodology.strip() if payload.methodology else None,
        keywords=payload.keywords.strip() if payload.keywords else None,
        objectives=payload.objectives.strip() if payload.objectives else None,
        proposed_solution=payload.proposed_solution.strip() if payload.proposed_solution else None,
    )


@router.post("/batch")
def run_batch_analysis(
    _: User = Depends(require_roles("coordinator", "hod", "administrator")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Cluster all persisted FYP proposals and identify overlap hotspots."""
    projects: List[Project] = db.query(Project).order_by(Project.id.asc()).all()
    documents = [
        " ".join(
            part
            for part in [
                project.title,
                project.domain,
                project.abstract,
                project.problem_statement,
                project.methodology or "",
                project.keywords or "",
            ]
            if part
        )
        for project in projects
    ]
    domain_counts: Dict[str, int] = {}
    year_counts: Dict[str, int] = {}
    for p in projects:
        d = (p.domain or "General").strip()
        domain_counts[d] = domain_counts.get(d, 0) + 1
        y = (p.academic_year or str(p.created_at.year if p.created_at else "Unknown")).strip()
        year_counts[y] = year_counts.get(y, 0) + 1
    domain_distribution = [
        {"domain": k, "count": v}
        for k, v in sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)
    ]
    year_comparison = [
        {"year": k, "count": v}
        for k, v in sorted(year_counts.items())
    ]

    if len(projects) < 2:
        return {
            "record_count": len(projects),
            "cluster_count": 0,
            "clusters": [],
            "overlap_hotspots": [],
            "domain_distribution": domain_distribution,
            "year_comparison": year_comparison,
            "repeated_themes": [],
            "method": "kmeans-fallback",
            "warning": "At least two stored proposals are required for repository-wide clustering.",
        }
    if KMeans is None or TfidfVectorizer is None:
        return {
            "record_count": len(projects),
            "cluster_count": 0,
            "clusters": [],
            "overlap_hotspots": [],
            "method": "unavailable",
            "warning": "Scikit-learn clustering dependencies are unavailable.",
        }

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=3000)
    matrix = vectorizer.fit_transform(documents)
    cluster_count = min(5, max(2, len(projects) // 3))
    labels = KMeans(n_clusters=cluster_count, random_state=42, n_init=10).fit_predict(matrix)

    terms = vectorizer.get_feature_names_out()
    centroids = matrix.tocsr() if cluster_count > 0 else matrix
    clusters = []
    for cluster_id in sorted(set(int(label) for label in labels)):
        member_indexes = [idx for idx, label in enumerate(labels) if int(label) == cluster_id]
        member_vectors = matrix[member_indexes]
        mean_vector = np.asarray(member_vectors.mean(axis=0)).ravel()
        top_indices = mean_vector.argsort()[::-1][:8]
        members = [
            {
                "id": projects[idx].id,
                "title": projects[idx].title,
                "domain": projects[idx].domain,
            }
            for idx in member_indexes
        ]
        clusters.append(
            {
                "cluster_id": cluster_id,
                "size": len(members),
                "representative_keywords": [str(terms[idx]) for idx in top_indices if mean_vector[idx] > 0],
                "description": f"Repository cluster {cluster_id + 1}: " + ", ".join(
                    str(terms[idx]) for idx in top_indices[:4] if mean_vector[idx] > 0
                ),
                "members": members,
            }
        )

    from sklearn.metrics.pairwise import cosine_similarity
    similarity = cosine_similarity(matrix)
    hotspots = []
    for i in range(len(projects)):
        for j in range(i + 1, len(projects)):
            score = round(float(similarity[i, j]) * 100.0, 2)
            if score >= 35.0:
                hotspots.append(
                    {
                        "project_a": {"id": projects[i].id, "title": projects[i].title},
                        "project_b": {"id": projects[j].id, "title": projects[j].title},
                        "similarity_percent": score,
                        "department_a": projects[i].domain,
                        "department_b": projects[j].domain,
                    }
                )
    hotspots.sort(key=lambda item: item["similarity_percent"], reverse=True)

    repeated_themes = [
        {
            "cluster_id": c["cluster_id"],
            "theme": ", ".join(c["representative_keywords"][:4]),
            "project_count": c["size"],
        }
        for c in clusters
        if c["size"] >= 2
    ]

    return {
        "record_count": len(projects),
        "cluster_count": len(clusters),
        "clusters": clusters,
        "overlap_hotspots": hotspots[:20],
        "domain_distribution": domain_distribution,
        "year_comparison": year_comparison,
        "repeated_themes": repeated_themes,
        "method": "TF-IDF + KMeans fallback (UMAP/HDBSCAN/BERTopic optional)",
        "warning": "This batch view is repository clustering, not plagiarism adjudication.",
    }

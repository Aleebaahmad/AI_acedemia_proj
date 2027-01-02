"""Explainable research novelty and readiness scoring engine."""

import re
from typing import Any, Dict, List, Optional

from app.core.config import settings


WORD_RE = re.compile(r"[a-zA-Z]{2,}(?:-[a-zA-Z]{2,})*")

METHOD_KEYWORDS = {
    "algorithm", "architecture", "benchmark", "baseline", "classification",
    "clustering", "dataset", "deep", "embedding", "empirical", "evaluation",
    "experiment", "framework", "hybrid", "lstm", "model", "neural", "nlp",
    "optimization", "pipeline", "regression", "rf", "svm", "tfidf", "transformer",
    "validation", "cross-validation",
}

EVAL_KEYWORDS = {
    "accuracy", "auc", "bleu", "precision", "recall", "f1", "latency",
    "mae", "rmse", "metric", "metrics", "ablation", "baseline", "comparison",
    "survey", "usability", "error", "benchmark",
}

OBJECTIVE_KEYWORDS = {
    "aim", "goal", "objective", "objectives", "purpose", "contribution",
    "expected", "hypothesis", "research question",
}

FEASIBILITY_KEYWORDS = {
    "dataset", "data", "baseline", "sample", "participant", "hardware",
    "budget", "timeline", "resource", "resources", "deployment", "prototype",
}


def analyze_novelty(
    title: str,
    domain: str,
    abstract: str,
    problem_statement: str,
    methodology: Optional[str],
    duplication_result: Dict[str, Any],
    objectives: Optional[str] = None,
    proposed_solution: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute transparent novelty, methodology readiness, and research gap suggestions."""
    combined = " ".join(
        part for part in [title, domain, abstract, problem_statement, objectives or "", proposed_solution or "", methodology or ""] if part
    )
    tokens = [t.lower() for t in WORD_RE.findall(combined)]
    unique_tokens = set(tokens)
    word_count = len(tokens)
    lexical_diversity = round((len(unique_tokens) / word_count) * 100.0, 2) if word_count else 0.0

    has_methodology = bool(methodology and len(methodology.strip()) >= 30)
    has_objectives = bool(objectives and len(objectives.strip()) >= 15)
    has_solution = bool(proposed_solution and len(proposed_solution.strip()) >= 15)
    method_hits = sorted(unique_tokens & METHOD_KEYWORDS)
    eval_hits = sorted(unique_tokens & EVAL_KEYWORDS)
    objective_hits = sorted(token for token in OBJECTIVE_KEYWORDS if token in combined.lower())
    feasibility_hits = sorted(token for token in FEASIBILITY_KEYWORDS if token in combined.lower())

    # Component scores (0-100) computed transparently from observable text features
    specificity_score = min(100.0, round((word_count / 180.0) * 60.0 + (lexical_diversity * 0.6), 2))
    methodology_score = min(
        100.0,
        round((40.0 if has_methodology else 10.0) + min(40.0, len(method_hits) * 8.0) + min(20.0, len(eval_hits) * 10.0), 2),
    )
    objective_score = min(
        100.0,
        round((45.0 if has_objectives else 20.0) + (20.0 if objective_hits else 0.0) + (15.0 if has_solution else 0.0) + min(20.0, len(objective_hits) * 7.0), 2),
    )
    feasibility_score = min(100.0, round((30.0 if has_methodology else 10.0) + (10.0 if has_solution else 0.0) + 10.0 * len(feasibility_hits), 2))

    compared_count = int(duplication_result.get("compared_count", 0))
    dup_score = float(duplication_result.get("duplication_score", 0.0))

    if compared_count > 0:
        corpus_uniqueness_score: Optional[float] = round(max(0.0, 100.0 - dup_score), 2)
        structural_novelty_score = round(
            (corpus_uniqueness_score * 0.55) + (methodology_score * 0.25) + (specificity_score * 0.20),
            2,
        )
        maximum_similarity = min(1.0, max(0.0, dup_score / 100.0))
        proposal_novelty_score = round((1.0 - maximum_similarity) * 100.0, 2)
        novelty_score = proposal_novelty_score
        basis = f"Combined corpus uniqueness ({corpus_uniqueness_score}%) against {compared_count} record(s) with methodological specificity."
    else:
        corpus_uniqueness_score = None
        structural_novelty_score = round((methodology_score * 0.55) + (specificity_score * 0.45), 2)
        novelty_score = structural_novelty_score
        proposal_novelty_score = None
        basis = "Evaluated from structural originality & methodological specificity (no corpus records available yet for cross-project novelty comparison)."
        maximum_similarity = None

    if maximum_similarity is None:
        classification = "insufficient_corpus"
    else:
        normalized_novelty = novelty_score / 100.0
        if normalized_novelty < settings.DUPLICATE_NOVELTY_THRESHOLD:
            classification = "duplicate"
        elif normalized_novelty <= settings.OVERLAP_NOVELTY_THRESHOLD:
            classification = "overlapping"
        else:
            classification = "novel"

    recommendations: List[str] = []
    if not objective_hits:
        recommendations.append(
            "State explicit research objectives or expected contributions so reviewers can distinguish the aim from the problem statement."
        )
    if not feasibility_hits:
        recommendations.append(
            "Add feasibility details such as available data, resources, prototype scope, timeline, or deployment constraints."
        )
    if compared_count == 0:
        recommendations.append(
            "Add more projects or reference records in dataset/ to enable cross-project corpus novelty benchmarking."
        )
    elif dup_score >= 45.0:
        top_match = (duplication_result.get("matches") or [{}])[0]
        recommendations.append(
            f"High overlap detected with '{top_match.get('title', 'existing work')}' ({dup_score}%). Clarify your distinct research contribution or dataset."
        )

    if not has_methodology:
        recommendations.append(
            "Expand the methodology section (>= 30 characters) detailing models, architecture, or experimental workflow."
        )
    if not eval_hits:
        recommendations.append(
            "Specify concrete evaluation metrics (e.g., F1-score, RMSE, accuracy, ablation baselines, or user study metrics)."
        )
    if word_count < 80:
        recommendations.append(
            "Provide a richer abstract and problem statement (80+ words) to improve analytical depth."
        )
    if not recommendations:
        recommendations.append(
            "Strong structural framing: clearly states problem, methodology, and measurable evaluation criteria."
        )

    matches = duplication_result.get("matches") or []
    common_concepts: List[str] = []
    overlapping_objectives: List[str] = []
    similar_problem_statements: List[Dict[str, Any]] = []
    for match in matches[:5]:
        for term in match.get("shared_terms") or []:
            if term not in common_concepts:
                common_concepts.append(term)
        if objectives:
            obj_tokens = {t.lower() for t in WORD_RE.findall(objectives)}
            shared_obj = sorted(obj_tokens & {t.lower() for t in (match.get("shared_terms") or [])})
            if shared_obj:
                overlapping_objectives.append(
                    f"Matches '{match.get('title', 'existing work')}' on objective terms: {', '.join(shared_obj[:5])}."
                )
        if match.get("similarity_percent", 0) >= 20.0:
            similar_problem_statements.append(
                {
                    "title": match.get("title", "Untitled"),
                    "source": match.get("source", "corpus"),
                    "similarity_percent": match.get("similarity_percent", 0.0),
                    "shared_terms": (match.get("shared_terms") or [])[:6],
                }
            )

    distinctive_aspects: List[str] = []
    if common_concepts:
        common_set = set(common_concepts)
        distinct_methods = [m for m in method_hits if m not in common_set]
        if distinct_methods:
            distinctive_aspects.append(f"Distinct methodological terms not seen in top matches: {', '.join(distinct_methods[:6])}.")
    elif method_hits:
        distinctive_aspects.append(f"Declared methods include: {', '.join(method_hits[:6])}.")
    if eval_hits:
        distinctive_aspects.append(f"Defines measurable evaluation criteria: {', '.join(eval_hits[:6])}.")
    if has_solution and not overlapping_objectives:
        distinctive_aspects.append("Includes a distinct proposed solution section to differentiate implementation scope.")
    if not distinctive_aspects:
        distinctive_aspects.append("Add specific dataset details, target context, or novel architecture elements to clarify differentiation.")

    evidence_limitations: List[str] = [
        "Automated assessment uses TF-IDF and lexical overlap (not a plagiarism verdict or human peer review).",
        "Semantic paraphrases across unindexed external publications may not be captured without Semantic Scholar / DBLP imports.",
    ]
    if compared_count == 0:
        evidence_limitations.append("No reference corpus records were available during this comparison; add or import projects to benchmark novelty.")

    return {
        "novelty_score": novelty_score,
        "proposal_novelty_score": proposal_novelty_score,
        "classification": classification,
        "classification_thresholds": {
            "duplicate_below": settings.DUPLICATE_NOVELTY_THRESHOLD,
            "overlap_between": [settings.DUPLICATE_NOVELTY_THRESHOLD, settings.OVERLAP_NOVELTY_THRESHOLD],
            "novel_above": settings.OVERLAP_NOVELTY_THRESHOLD,
        },
        "structural_novelty_score": structural_novelty_score,
        "corpus_uniqueness_score": corpus_uniqueness_score,
        "methodology_readiness_score": methodology_score,
        "objective_clarity_score": objective_score,
        "feasibility_score": feasibility_score,
        "detected_objective_terms": objective_hits,
        "detected_feasibility_terms": feasibility_hits,
        "specificity_score": specificity_score,
        "lexical_diversity_percent": lexical_diversity,
        "detected_methods": method_hits[:10],
        "detected_evaluation_terms": eval_hits[:10],
        "common_concepts": common_concepts[:12],
        "overlapping_objectives": overlapping_objectives,
        "similar_problem_statements": similar_problem_statements,
        "distinctive_aspects": distinctive_aspects,
        "evidence_limitations": evidence_limitations,
        "corpus_compared": compared_count > 0,
        "basis": basis,
        "recommendations": recommendations,
    }

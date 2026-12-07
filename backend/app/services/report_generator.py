"""Structured research evaluation report builder grounded in stored analyses."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.models.research import Feedback, PaperAnalysis, Project


def build_project_report(
    project: Project,
    analysis_summary: Dict[str, Any],
    papers: List[PaperAnalysis],
    feedback_items: List[Feedback],
) -> Dict[str, Any]:
    """Compile a Markdown and JSON report from persisted project, analysis, paper, and feedback data."""
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    duplication = analysis_summary.get("duplication") or {}
    novelty = analysis_summary.get("novelty") or {}
    quality = analysis_summary.get("quality") or {}

    matches = duplication.get("matches") or []
    recommendations = novelty.get("recommendations") or []
    tone_suggestions = quality.get("suggestions") or []

    lines: List[str] = [
        f"# AcademiaIQ Research Evaluation Report: {project.title}",
        "",
        f"- **Generated:** {generated_at}",
        f"- **Domain:** {project.domain}",
        f"- **Status:** {project.status}",
        f"- **Novelty Score:** {project.novelty_score if project.novelty_score is not None else 'Not analyzed'}",
        f"- **Duplication Score:** {project.duplication_score if project.duplication_score is not None else 'Not analyzed'}",
        f"- **Academic Clarity Score:** {project.clarity_score if project.clarity_score is not None else 'Not analyzed'}",
        "",
        "## 1. Abstract",
        project.abstract,
        "",
        "## 2. Problem Statement",
        project.problem_statement,
        "",
    ]

    if project.methodology:
        lines.extend(["## 3. Proposed Methodology", project.methodology, ""])

    lines.extend(["## 4. Duplication & Similarity Assessment"])
    if duplication:
        lines.append(
            f"- **Max Similarity:** {duplication.get('duplication_score', 0.0)}% "
            f"(Risk: `{duplication.get('risk_level', 'unknown')}`, "
            f"Corpus Compared: {duplication.get('compared_count', 0)} record(s))"
        )
        if matches:
            lines.append("- **Top Matched Records:**")
            for match in matches:
                terms = ", ".join(match.get("shared_terms") or []) or "none"
                lines.append(
                    f"  - **{match.get('title')}** ({match.get('source')}) — "
                    f"{match.get('similarity_percent')}% similarity (shared terms: {terms})"
                )
        else:
            lines.append(f"- {duplication.get('note', 'No overlapping records found.')}")
    else:
        lines.append("- Run project analysis to compute duplication metrics.")
    lines.append("")

    lines.extend(["## 5. Novelty & Readiness Assessment"])
    if novelty:
        lines.append(f"- **Assessment Basis:** {novelty.get('basis', 'N/A')}")
        lines.append(f"- **Methodology Readiness:** {novelty.get('methodology_readiness_score', 'N/A')}%")
        lines.append(f"- **Objective Clarity:** {novelty.get('objective_clarity_score', 'N/A')}%")
        lines.append(f"- **Feasibility:** {novelty.get('feasibility_score', 'N/A')}%")
        lines.append(f"- **Lexical Diversity:** {novelty.get('lexical_diversity_percent', 'N/A')}%")
        if recommendations:
            lines.append("- **Actionable Recommendations:**")
            for rec in recommendations:
                lines.append(f"  - {rec}")
    else:
        lines.append("- Run project analysis to compute novelty metrics.")
    lines.append("")

    lines.extend(["## 6. Academic Tone & Clarity"])
    if quality:
        lines.append(
            f"- **Tone Classification:** {quality.get('tone_label', 'N/A')} "
            f"({quality.get('word_count', 0)} words, avg {quality.get('average_sentence_length', 0)} words/sentence)"
        )
        for sug in tone_suggestions:
            lines.append(f"  - {sug}")
    else:
        lines.append("- Run project analysis to compute academic clarity metrics.")
    lines.append("")

    if papers:
        lines.append("## 7. Linked Paper Analyses")
        for paper in papers:
            sections = json.loads(paper.detected_sections or "[]")
            lines.append(
                f"- **{paper.filename}** ({paper.word_count} words, {paper.page_count} page(s)) — "
                f"Duplication: {paper.duplication_score}%, Sections: {', '.join(sections) or 'None detected'}"
            )
        lines.append("")

    if feedback_items:
        lines.append("## 8. Recorded Feedback")
        for fb in feedback_items:
            lines.append(f"- **[{fb.category}] Rating {fb.rating}/5:** {fb.comment}")
        lines.append("")

    report_data = {
        "project_id": project.id,
        "title": project.title,
        "domain": project.domain,
        "status": project.status,
        "scores": {
            "novelty": project.novelty_score,
            "duplication": project.duplication_score,
            "clarity": project.clarity_score,
        },
        "duplication": duplication,
        "novelty": novelty,
        "quality": quality,
        "linked_papers_count": len(papers),
        "feedback_count": len(feedback_items),
        "generated_at": generated_at,
    }

    return {
        "title": f"Research Report — {project.title}",
        "report_markdown": "\n".join(lines),
        "report_data": report_data,
    }

"""Deterministic academic tone, clarity, and feasibility evaluation engine."""

import re
from typing import Any, Dict, List


SENTENCE_SPLIT_RE = re.compile(r"[.!?]+")
WORD_RE = re.compile(r"[a-zA-Z0-9'-]+")

RIGOR_TERMS = {
    "propose", "evaluate", "investigate", "analyze", "compare", "measure",
    "hypothesis", "empirical", "evidence", "experiment", "limitation",
    "dataset", "performance", "benchmark", "design", "implement",
}

OVERCLAIM_TERMS = {
    "always", "never", "perfect", "100%", "guarantee", "guaranteed",
    "revolutionary", "unbeatable", "flawless", "prove",
}

HEDGING_OR_VAGUE_TERMS = {
    "maybe", "somehow", "stuff", "things", "etc", "kind", "sort", "basically",
}


def analyze_academic_quality(text: str, title: str = "") -> Dict[str, Any]:
    """Evaluate academic tone, sentence structure, clarity, and claim balance."""
    combined = f"{title}. {text}".strip() if title else text.strip()
    sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(combined) if s.strip()]
    words = WORD_RE.findall(combined)
    lower_words = [w.lower() for w in words]
    word_set = set(lower_words)

    word_count = len(words)
    sentence_count = max(1, len(sentences))
    avg_sentence_len = round(word_count / sentence_count, 2)

    rigor_hits = sorted(word_set & RIGOR_TERMS)
    overclaim_hits = sorted(word_set & OVERCLAIM_TERMS)
    vague_hits = sorted(word_set & HEDGING_OR_VAGUE_TERMS)

    # Clarity score starts from structural baseline and adjusts deterministically
    score = 50.0
    if word_count >= 60:
        score += 15.0
    elif word_count >= 30:
        score += 8.0
    else:
        score -= 10.0

    if 10.0 <= avg_sentence_len <= 28.0:
        score += 15.0
    elif avg_sentence_len > 35.0:
        score -= 8.0
    else:
        score += 5.0

    score += min(20.0, len(rigor_hits) * 4.0)
    score -= min(15.0, len(overclaim_hits) * 5.0)
    score -= min(15.0, len(vague_hits) * 4.0)
    clarity_score = round(max(0.0, min(100.0, score)), 2)

    if word_count < 30:
        tone = "Too Brief"
    elif overclaim_hits:
        tone = "Contains Overstated Claims"
    elif vague_hits:
        tone = "Informal / Needs Precision"
    elif len(rigor_hits) >= 3:
        tone = "Rigorous & Academic"
    else:
        tone = "Clear & Neutral"

    observations: List[str] = []
    if overclaim_hits:
        observations.append(
            f"Replace absolute phrasing ({', '.join(overclaim_hits)}) with evidence-qualified academic language."
        )
    if vague_hits:
        observations.append(
            f"Replace informal terms ({', '.join(vague_hits)}) with precise technical terminology."
        )
    if avg_sentence_len > 28.0:
        observations.append(
            f"Average sentence length is {avg_sentence_len} words; splitting long sentences improves readability."
        )
    if len(rigor_hits) < 2:
        observations.append(
            "Include explicit research actions (e.g., propose, evaluate, benchmark, measure) to strengthen academic framing."
        )
    if not observations:
        observations.append("Academic tone, sentence pacing, and technical specificity are well balanced.")

    return {
        "clarity_score": clarity_score,
        "tone_label": tone,
        "word_count": word_count,
        "sentence_count": sentence_count,
        "average_sentence_length": avg_sentence_len,
        "rigor_indicators": rigor_hits,
        "overclaim_flags": overclaim_hits,
        "informal_flags": vague_hits,
        "suggestions": observations,
    }

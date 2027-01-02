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


POSITIVE_TERMS = {
    "excellent", "great", "good", "helpful", "clear", "supportive", "satisfied",
    "useful", "improved", "engaging", "friendly", "easy", "professional", "achha",
    "badiya", "bht", "accha", "pasand", "shukriya",
}
NEGATIVE_TERMS = {
    "bad", "poor", "difficult", "confusing", "late", "rude", "unhelpful", "frustrating",
    "unclear", "slow", "worst", "complaint", "problem", "kharaab", "bura",
    "muskil", "pareshaan", "naraaz", "nhi", "nahin",
}
ASPECT_TERMS = {
    "Supervisor availability": {"supervisor", "supervision", "availability", "ustad", "teacher", "instructor", "sir", "mam", "helpful"},
    "Topic clarity": {"topic", "subject", "scope", "clear", "unclear", "confusing", "nazariya", "clarity"},
    "Workload": {"workload", "assignment", "assignments", "deadline", "deadlines", "pressure", "busy", "difficult", "muskil"},
    "Facilities": {"lab", "library", "campus", "facility", "facilities", "internet", "computer", "laboratory"},
    "Teaching quality": {"teaching", "lecture", "lectures", "lesson", "taught", "parhai", "parhaya"},
    "Course content": {"content", "curriculum", "course", "syllabus", "module", "nazariya"},
    "Instructor performance": {"instructor", "teacher", "professor", "faculty", "ustad", "sir", "mam"},
    "Assessment methods": {"exam", "exams", "quiz", "assignment", "grading", "marks", "result"},
    "Academic facilities": {"lab", "library", "campus", "facility", "internet", "computer"},
    "Administrative services": {"admin", "administration", "office", "fee", "registration", "timing"},
    "Learning environment": {"environment", "classroom", "class", "online", "learning", "safe"},
}


def analyze_student_feedback(text: str) -> Dict[str, Any]:
    """Classify overall feedback and aspect sentiment using transparent term evidence."""
    words = set(WORD_RE.findall(text.lower()))
    positive_hits = sorted(words & POSITIVE_TERMS)
    negative_hits = sorted(words & NEGATIVE_TERMS)

    if positive_hits and negative_hits:
        sentiment = "mixed"
    elif positive_hits:
        sentiment = "positive"
    elif negative_hits:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    evidence_count = len(positive_hits) + len(negative_hits)
    confidence = round(min(95.0, 50.0 + evidence_count * 10.0), 2)
    roman_urdu_markers = words & {"hai", "hain", "bhi", "achha", "badiya", "nhi", "nahin", "kyun", "ka", "ki", "mein"}

    clauses = [
        clause.strip()
        for clause in re.split(r"[.!?;,]+|\b(?:but|however|although|yet|while)\b", text.lower())
        if clause.strip()
    ]
    aspects: Dict[str, Dict[str, Any]] = {}
    for aspect, terms in ASPECT_TERMS.items():
        if not words & terms:
            continue
        clause_pos: set[str] = set()
        clause_neg: set[str] = set()
        for clause in clauses:
            cwords = set(WORD_RE.findall(clause))
            if cwords & terms:
                clause_pos |= cwords & POSITIVE_TERMS
                clause_neg |= cwords & NEGATIVE_TERMS
        aspect_positive = sorted(clause_pos) if (clause_pos or clause_neg) else positive_hits
        aspect_negative = sorted(clause_neg) if (clause_pos or clause_neg) else negative_hits
        if aspect_positive and not aspect_negative:
            aspect_sentiment = "positive"
        elif aspect_negative and not aspect_positive:
            aspect_sentiment = "negative"
        elif aspect_positive and aspect_negative:
            aspect_sentiment = "mixed"
        else:
            aspect_sentiment = "neutral"
        local_evidence = len(aspect_positive) + len(aspect_negative)
        aspects[aspect] = {
            "sentiment": aspect_sentiment,
            "confidence": round(min(90.0, 50.0 + local_evidence * 10.0), 2) if local_evidence else 50.0,
            "matched_terms": sorted(words & terms),
        }

    return {
        "overall_sentiment": sentiment,
        "sentiment_confidence": confidence if evidence_count else 50.0,
        "positive_terms": positive_hits,
        "negative_terms": negative_hits,
        "aspects": aspects,
        "language": "Roman Urdu / multilingual" if roman_urdu_markers else "English / detected text",
        "alert": "critical recurring concern" if negative_hits and evidence_count >= 3 else None,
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

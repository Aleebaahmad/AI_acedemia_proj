"""Researcher feedback submission and retrieval endpoints."""

from datetime import datetime, timedelta, timezone
from typing import List
import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user, require_roles
from app.database.session import get_db
from app.models.research import CoordinatorAlert, Feedback, Project, User
from app.schemas.research import FeedbackCreate, FeedbackOut
from app.services.sentiment_engine import analyze_student_feedback


router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])


@router.get("/analytics")
def feedback_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return aggregate sentiment and aspect insights from the caller's feedback."""
    rows = (
        db.query(Feedback)
        .filter(Feedback.user_id == current_user.id)
        .order_by(Feedback.created_at.desc())
        .all()
    )
    if not rows:
        return {
            "feedback_count": 0,
            "summary": "No feedback has been submitted yet.",
            "sentiment_distribution": {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0},
            "aspect_distribution": {},
            "critical_alerts": [],
        }

    analyzed = [analyze_student_feedback(item.comment) for item in rows]
    sentiment_distribution = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
    aspect_distribution = {}
    critical_alerts = []
    for item in analyzed:
        sentiment_distribution[item["overall_sentiment"]] = sentiment_distribution.get(item["overall_sentiment"], 0) + 1
        for aspect, details in item["aspects"].items():
            bucket = aspect_distribution.setdefault(aspect, {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0})
            bucket[details["sentiment"]] = bucket.get(details["sentiment"], 0) + 1
        if item["alert"]:
            critical_alerts.append(item["alert"])

    positive = sentiment_distribution["positive"]
    negative = sentiment_distribution["negative"]
    if positive > negative:
        summary = "Most recent feedback is positive overall."
    elif negative > positive:
        summary = "Most recent feedback is negative overall; recurring concerns need review."
    else:
        summary = "Feedback is mixed or neutral overall."

    return {
        "feedback_count": len(rows),
        "summary": summary,
        "sentiment_distribution": sentiment_distribution,
        "aspect_distribution": aspect_distribution,
        "critical_alerts": list(dict.fromkeys(critical_alerts)),
    }


@router.get("/coordinator/analytics")
def coordinator_feedback_analytics(
    _: User = Depends(require_roles("coordinator", "hod", "administrator")),
    db: Session = Depends(get_db),
):
    """Return anonymized cross-student feedback trends with minimum aggregation threshold."""
    rows = db.query(Feedback).order_by(Feedback.created_at.desc()).all()
    min_threshold = max(1, settings.FEEDBACK_MIN_AGGREGATION)
    threshold_met = len(rows) >= min_threshold
    sentiment_distribution = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
    aspect_distribution = {}
    category_distribution = {}
    language_distribution = {}
    monthly_trends = {}
    alerts = []
    window_start = datetime.now(timezone.utc) - timedelta(days=max(1, settings.ALERT_WINDOW_DAYS))
    window_rows = [
        item
        for item in rows
        if item.created_at is not None
        and (
            item.created_at.replace(tzinfo=timezone.utc)
            if item.created_at.tzinfo is None
            else item.created_at
        ) >= window_start
    ]

    for item in rows:
        result = analyze_student_feedback(item.comment)
        overall = result["overall_sentiment"]
        sentiment_distribution[overall] = sentiment_distribution.get(overall, 0) + 1
        category_distribution[item.category] = category_distribution.get(item.category, 0) + 1
        lang = getattr(item, "language", "english") or "english"
        language_distribution[lang] = language_distribution.get(lang, 0) + 1
        month_key = item.created_at.strftime("%Y-%m") if item.created_at else "unknown"
        mbucket = monthly_trends.setdefault(month_key, {"month": month_key, "positive": 0, "negative": 0, "neutral": 0, "mixed": 0})
        mbucket[overall] = mbucket.get(overall, 0) + 1

        for aspect, details in result["aspects"].items():
            bucket = aspect_distribution.setdefault(
                aspect,
                {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0, "evidence": []},
            )
            bucket[details["sentiment"]] = bucket.get(details["sentiment"], 0) + 1
            if details["sentiment"] == "negative" and threshold_met:
                bucket["evidence"].append(
                    item.comment.strip()[:180] + ("..." if len(item.comment.strip()) > 180 else "")
                )
                bucket["evidence"] = bucket["evidence"][-3:]

    window_aspect_distribution = {}
    for item in window_rows:
        result = analyze_student_feedback(item.comment)
        for aspect, details in result["aspects"].items():
            bucket = window_aspect_distribution.setdefault(
                aspect,
                {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0},
            )
            bucket[details["sentiment"]] = bucket.get(details["sentiment"], 0) + 1

    new_alerts_created = False
    for aspect, bucket in aspect_distribution.items():
        window_bucket = window_aspect_distribution.get(aspect)
        if window_bucket is None:
            continue
        negative_count = window_bucket["negative"]
        total_count = negative_count + window_bucket["positive"] + window_bucket["neutral"] + window_bucket["mixed"]
        negative_ratio = negative_count / total_count if total_count else 0.0
        if negative_count >= settings.NEGATIVE_TREND_MIN_COUNT and negative_ratio >= settings.NEGATIVE_TREND_RATIO:
            severity = "critical" if negative_ratio >= 0.80 else "high"
            trend = (
                f"{negative_count} negative comments out of {total_count} detected for {aspect} "
                f"within the last {settings.ALERT_WINDOW_DAYS} days"
            )
            recommendation = f"Review {aspect.lower()} immediately and coordinate a corrective action with the relevant supervisor."
            existing_alert = (
                db.query(CoordinatorAlert)
                .filter(
                    CoordinatorAlert.category == "student_voice",
                    CoordinatorAlert.aspect == aspect,
                    CoordinatorAlert.trend == trend,
                )
                .first()
            )
            if existing_alert is None:
                alert = CoordinatorAlert(
                    severity=severity,
                    category="student_voice",
                    aspect=aspect,
                    trend=trend,
                    supporting_feedback=json.dumps(bucket["evidence"] if threshold_met else []),
                    recommendation=recommendation,
                )
                db.add(alert)
                new_alerts_created = True
            alerts.append(
                {
                    "severity": severity,
                    "category": "student_voice",
                    "aspect": aspect,
                    "trend": trend,
                    "supporting_anonymised_feedback": bucket["evidence"] if threshold_met else [],
                    "recommended_coordinator_attention": recommendation,
                }
            )
    if new_alerts_created:
        db.commit()

    anonymized_rows = (
        [
            {
                "id": item.id,
                "category": item.category,
                "language": getattr(item, "language", "english") or "english",
                "rating": item.rating,
                "comment": item.comment,
                "created_at": item.created_at,
            }
            for item in rows
        ]
        if threshold_met
        else []
    )
    return {
        "feedback_count": len(rows),
        "minimum_aggregation_threshold": min_threshold,
        "aggregation_threshold_met": threshold_met,
        "sentiment_distribution": sentiment_distribution,
        "aspect_distribution": {
            name: {key: value for key, value in bucket.items() if key != "evidence"}
            for name, bucket in aspect_distribution.items()
        },
        "category_distribution": category_distribution,
        "language_distribution": language_distribution,
        "historical_trends": [monthly_trends[k] for k in sorted(monthly_trends.keys())],
        "alerts": alerts,
        "anonymised_feedback": anonymized_rows[:100],
        "anonymisation": (
            "No student or account identifiers are exposed in this faculty/coordinator response."
            if threshold_met
            else f"Privacy protection active: individual anonymized comments are hidden until at least {min_threshold} submissions are recorded."
        ),
    }


@router.get("", response_model=List[FeedbackOut])
def list_feedback(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FeedbackOut]:
    """List feedback entries created by the authenticated researcher."""
    rows = (
        db.query(Feedback)
        .filter(Feedback.user_id == current_user.id)
        .order_by(Feedback.created_at.desc())
        .all()
    )
    return [FeedbackOut.model_validate(item) for item in rows]


@router.post("", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackOut:
    """Persist researcher or advisor feedback."""
    if payload.project_id is not None:
        proj = (
            db.query(Project)
            .filter(Project.id == payload.project_id, Project.user_id == current_user.id)
            .first()
        )
        if proj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced project not found.",
            )

    item = Feedback(
        user_id=current_user.id,
        project_id=payload.project_id,
        category=payload.category,
        language=payload.language,
        is_anonymous=payload.is_anonymous,
        rating=payload.rating,
        comment=payload.comment.strip(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return FeedbackOut.model_validate(item)

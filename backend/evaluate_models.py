"""Reproducible baseline evaluation using an optional labelled JSON dataset.

Dataset format:
{"items": [
  {"text": "...", "label": "duplicate|overlapping|novel"},
  {"text": "...", "sentiment": "positive|neutral|negative"}
]}
"""

import json
from pathlib import Path
from typing import Any, Dict

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.metrics.pairwise import cosine_similarity

from app.services.sentiment_engine import analyze_student_feedback


def evaluate(dataset_path: str) -> Dict[str, Any]:
    path = Path(dataset_path)
    if not path.exists():
        return {
            "status": "blocked",
            "reason": "Labelled evaluation dataset not found.",
            "limitations": ["Do not present synthetic or no-corpus runs as real department performance."],
        }

    payload = json.loads(path.read_text(encoding="utf-8"))
    items = payload.get("items") or []
    novelty_items = [item for item in items if item.get("label")]
    sentiment_items = [item for item in items if item.get("sentiment")]

    results: Dict[str, Any] = {
        "dataset": str(path),
        "item_count": len(items),
        "module1": {},
        "module2": {},
    }

    if novelty_items:
        texts = [item["text"] for item in novelty_items]
        labels = [item["label"] for item in novelty_items]
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(texts)
        similarity = cosine_similarity(matrix)
        predicted = []
        for index, row in enumerate(similarity):
            candidates = [
                candidate
                for candidate in range(len(labels))
                if candidate != index
            ]
            nearest = max(candidates, key=lambda candidate: row[candidate]) if candidates else index
            predicted.append(labels[nearest])
        results["module1"] = {
            "baseline": "TF-IDF nearest-neighbor cosine similarity",
            "precision": round(precision_score(labels, predicted, average="macro", zero_division=0), 4),
            "recall": round(recall_score(labels, predicted, average="macro", zero_division=0), 4),
            "f1": round(f1_score(labels, predicted, average="macro", zero_division=0), 4),
            "matrix_shape": list(matrix.shape),
            "warning": "Results depend on the supplied labelled department dataset and are not real-department performance without one.",
        }

    if sentiment_items:
        texts = [item["text"] for item in sentiment_items]
        labels = [item["sentiment"] for item in sentiment_items]
        lexicon_predicted = [
            analyze_student_feedback(text)["overall_sentiment"].replace("mixed", "neutral")
            for text in texts
        ]
        results["module2"] = {
            "baseline": "Lexicon/aspect term classifier",
            "accuracy": round(accuracy_score(labels, lexicon_predicted), 4),
            "macro_f1": round(f1_score(labels, lexicon_predicted, average="macro", zero_division=0), 4),
        }

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", nargs="?", default="evaluation_dataset.json")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.dataset), indent=2))

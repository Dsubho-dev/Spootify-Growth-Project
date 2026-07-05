from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any


REVIEW_FILE = Path(__file__).with_name("spotify_insights_20260704_155429.jsonl")


def load_reviews(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or REVIEW_FILE
    if not target.exists():
        return []

    reviews: list[dict[str, Any]] = []
    with target.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                reviews.append(payload)
    return reviews


def summarize_review_insights(reviews: list[dict[str, Any]]) -> dict[str, Any]:
    if not reviews:
        return {
            "dominant_theme": "No review data available yet.",
            "user_need": "We need more review signals to build a useful discovery experience.",
            "signals": [],
        }

    texts = [str(review.get("text") or "").strip() for review in reviews if review.get("text")]
    lowered = [text.lower() for text in texts]

    theme_hits = Counter()
    for text in lowered:
        if any(token in text for token in ["recommend", "discover", "repeat", "repetitive", "playlist", "artist", "same", "mood"]):
            if "repeat" in text or "repetitive" in text or "same" in text:
                theme_hits["repetition"] += 1
            if "discover" in text or "discovery" in text or "new music" in text:
                theme_hits["discovery"] += 1
            if "mood" in text:
                theme_hits["mood"] += 1

    dominant_theme = "repetition and discovery friction"
    if theme_hits:
        dominant_theme = max(theme_hits.items(), key=lambda item: item[1])[0].replace("_", " ")

    user_need = (
        "Users want a more intentional discovery experience that feels fresh, context-aware, and less repetitive."
    )
    if dominant_theme == "repetition":
        user_need = "Users want recommendations that break out of familiar loops and offer genuinely new music."
    elif dominant_theme == "discovery":
        user_need = "Users want guided discovery that can adapt to mood, context, and intent."

    return {
        "dominant_theme": f"The strongest theme is {dominant_theme}.",
        "user_need": user_need,
        "signals": texts[:5],
    }


def build_review_overview(reviews: list[dict[str, Any]]) -> dict[str, Any]:
    if not reviews:
        return {
            "total_reviews": 0,
            "source_breakdown": {},
            "dominant_theme": "No review data available yet.",
            "highlights": [
                "Collect more reviews from app stores and feedback sources to surface stronger patterns.",
            ],
            "sentiment_mix": {"positive": 0, "neutral": 0, "negative": 0},
        }

    source_breakdown: Counter[str] = Counter(str(review.get("source") or "unknown") for review in reviews)
    texts = [str(review.get("text") or "").strip() for review in reviews if review.get("text")]
    lowered = [text.lower() for text in texts]

    theme_hits = Counter()
    for text in lowered:
        if any(token in text for token in ["recommend", "discover", "repeat", "repetitive", "playlist", "artist", "same", "mood"]):
            if "repeat" in text or "repetitive" in text or "same" in text:
                theme_hits["repetition"] += 1
            if "discover" in text or "discovery" in text or "new music" in text:
                theme_hits["discovery"] += 1
            if "mood" in text:
                theme_hits["mood"] += 1

    dominant_theme = "repetition and discovery friction"
    if theme_hits:
        dominant_theme = max(theme_hits.items(), key=lambda item: item[1])[0].replace("_", " ")

    sentiment_mix = {"positive": 0, "neutral": 0, "negative": 0}
    for review in reviews:
        rating = review.get("rating")
        if isinstance(rating, (int, float)):
            if rating >= 4:
                sentiment_mix["positive"] += 1
            elif rating <= 2:
                sentiment_mix["negative"] += 1
            else:
                sentiment_mix["neutral"] += 1
        else:
            sentiment_mix["neutral"] += 1

    highlights = []
    if dominant_theme:
        highlights.append(f"The strongest recurring issue is {dominant_theme}.")
    if source_breakdown:
        highlights.append(
            "Feedback was collected across " + ", ".join(source_breakdown.keys()) + "."
        )
    if sentiment_mix["negative"]:
        highlights.append(f"Negative feedback accounts for {sentiment_mix['negative']} reviews.")

    return {
        "total_reviews": len(reviews),
        "source_breakdown": dict(source_breakdown),
        "dominant_theme": f"The strongest theme is {dominant_theme}.",
        "highlights": highlights[:4],
        "sentiment_mix": sentiment_mix,
    }


def build_personalized_plan(user_request: str, reviews: list[dict[str, Any]]) -> dict[str, Any]:
    insights = summarize_review_insights(reviews)
    request_lower = user_request.lower()

    actions: list[str] = []
    if "road trip" in request_lower or "travel" in request_lower:
        actions.append("Create a high-energy, upbeat playlist with a clear mood arc for travel.")
    if "indie" in request_lower:
        actions.append("Blend emerging indie artists with familiar anchors to preserve relevance while expanding taste.")
    if "fresh" in request_lower or "new" in request_lower:
        actions.append("Prioritize lesser-known tracks that still fit the user's listening context.")
    if not actions:
        actions.append("Offer a short list of exploratory recommendations with a reason for each choice.")

    if not reviews:
        summary = "No review data available yet, so the MVP is using a lightweight default plan for discovery guidance."
    else:
        summary = (
            f"The AI prototype translates review signals into a personalized discovery plan for: {user_request}."
        )

    return {
        "summary": summary,
        "recommended_actions": actions,
        "why_ai_matters": (
            "Traditional recommendation systems rely on explicit history and popularity, but AI can infer intent, mood, and novelty from sparse signals."
            " This makes the experience feel conversational, adaptive, and much more useful for discovery."
        ),
        "insights": insights,
    }


def run_demo(user_request: str, reviews: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    review_data = reviews if reviews is not None else load_reviews()
    return build_personalized_plan(user_request, review_data)


if __name__ == "__main__":
    demo = run_demo("I want upbeat indie for a road trip")
    print(json.dumps(demo, indent=2))

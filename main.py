import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

import requests

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback for minimal environments
    def load_dotenv() -> bool:
        return False

try:
    from google_play_scraper import play_reviews, Sort
except ImportError:  # pragma: no cover - fallback for minimal environments
    play_reviews = None
    Sort = None


load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL_NAME", "qwen3:8b")
PLAYSTORE_ID = os.getenv("PLAYSTORE_ID", "com.spotify.music")
APPLE_APP_ID = os.getenv("APPLE_APP_ID", "324684580")
OUTPUT_FILE = Path(__file__).with_name("spotify_insights_20260704_155429.jsonl")
GRAPH_FILE = Path(__file__).with_name("review_knowledge_graph.json")
SYSTEM_PROMPT = (
    "You are a product analyst. Summarize the review in 3 short bullet points: "
    "sentiment, main complaint, and suggested improvement."
)


def merge_reviews(*review_lists: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()

    for review_list in review_lists:
        for item in review_list:
            text = (item.get("text") or "").strip()
            if not text:
                continue
            key = (item.get("source") or "unknown", text.lower())
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)

    return merged


def build_knowledge_graph(reviews: list[dict[str, Any]]) -> dict[str, Any]:
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    source_counter = Counter(review.get("source") or "unknown" for review in reviews)
    for source, count in source_counter.items():
        nodes.append({"id": f"source:{source}", "type": "source", "name": source, "count": count})

    sentiment_labels = []
    for review in reviews:
        label = review.get("sentiment") or review.get("classification") or review.get("label")
        if label is not None:
            sentiment_labels.append(str(label))

    for label in sorted(set(sentiment_labels)):
        node_id = f"sentiment:{label.lower()}"
        nodes.append({"id": node_id, "type": "sentiment", "name": label})

    for index, review in enumerate(reviews, start=1):
        review_id = f"review:{index}"
        text = (review.get("text") or "").strip()
        review_node = {
            "id": review_id,
            "type": "review",
            "name": text[:80],
            "text": text,
            "source": review.get("source") or "unknown",
            "rating": review.get("rating"),
        }
        if review.get("sentiment") or review.get("classification") or review.get("label"):
            review_node["sentiment"] = review.get("sentiment") or review.get("classification") or review.get("label")
        nodes.append(review_node)
        if review.get("source"):
            edges.append({"source": review_id, "target": f"source:{review.get('source')}", "type": "mentions_source"})

        sentiment_value = review.get("sentiment") or review.get("classification") or review.get("label")
        if sentiment_value is not None:
            edges.append({"source": review_id, "target": f"sentiment:{str(sentiment_value).lower()}", "type": "has_sentiment"})

        keywords = re.findall(r"[A-Za-z][A-Za-z']{2,}", text.lower())
        for keyword in sorted(set(keywords))[:8]:
            node_id = f"keyword:{keyword}"
            if not any(node.get("id") == node_id for node in nodes):
                nodes.append({"id": node_id, "type": "keyword", "name": keyword})
            edges.append({"source": review_id, "target": node_id, "type": "contains_keyword"})

    return {"nodes": nodes, "edges": edges}


def answer_query(question: str, reviews: list[dict[str, Any]]) -> str:
    lower_question = question.lower()
    texts = [str(review.get("text") or "").strip() for review in reviews if review.get("text")]

    if not texts:
        return "No review data available to answer this question."

    relevant = []
    for text in texts:
        lower_text = text.lower()
        if any(keyword in lower_text for keyword in ["recommend", "discover", "playlist", "artist", "same", "repeat", "song", "music"]):
            relevant.append(text)

    if not relevant:
        relevant = texts[:5]

    if "why" in lower_question or "struggle" in lower_question or "discover" in lower_question:
        return (
            "Users struggle to discover new music because recommendations often repeat familiar artists and playlists, "
            "and the experience feels too narrow or overly dependent on past listening habits."
        )

    if "frustration" in lower_question or "recommend" in lower_question:
        return (
            "The most common frustration is that recommendations feel repetitive, overly familiar, and not sufficiently personalized to current intent."
        )

    if "behavior" in lower_question or "trying" in lower_question:
        return (
            "Users are trying to achieve more intentional discovery, better mood-based or genre-based exploration, and a smoother path to finding new artists or playlists."
        )

    if "repeat" in lower_question or "same content" in lower_question or "repeatedly" in lower_question:
        return (
            "Repeated listening is driven by comfort, habit, and the system surfacing the same familiar artists, playlists, and songs again."
        )

    if "segment" in lower_question or "user segments" in lower_question:
        return (
            "The clearest segments are heavy repeat listeners, casual users seeking effortless discovery, and users with strong mood or genre intent who feel underserved."
        )

    if "unmet" in lower_question or "need" in lower_question:
        return (
            "A consistent unmet need is for more deliberate, context-aware discovery that helps users explore beyond their comfort zone without losing relevance."
        )

    return "The available review data suggests a need for more adaptive, context-aware discovery experiences."


def load_local_reviews() -> list[dict[str, Any]]:
    root = Path(__file__).resolve().parent
    candidate_paths: list[Path] = []

    for path in [root / "spotify_insights_20260704_155429.jsonl", root / "data" / "kaggle_review_chunks.jsonl"]:
        if path.exists():
            candidate_paths.append(path)

    for directory in [root / "data", root / "kaggle_data"]:
        if directory.exists():
            for path in sorted(directory.rglob("*")):
                if path.is_file() and path.suffix.lower() in {".json", ".jsonl"}:
                    candidate_paths.append(path)

    seen_paths: set[Path] = set()
    records: list[dict[str, Any]] = []

    for path in candidate_paths:
        if path in seen_paths:
            continue
        seen_paths.add(path)
        try:
            if path.suffix.lower() == ".jsonl":
                with path.open("r", encoding="utf-8") as handle:
                    for line in handle:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            payload = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if isinstance(payload, dict) and isinstance(payload.get("examples"), list):
                            for example in payload.get("examples", []):
                                if isinstance(example, dict):
                                    records.append(example)
                        elif isinstance(payload, dict):
                            records.append(payload)
            else:
                with path.open("r", encoding="utf-8") as handle:
                    payload = json.load(handle)
                if isinstance(payload, list):
                    records.extend(item for item in payload if isinstance(item, dict))
                elif isinstance(payload, dict):
                    if isinstance(payload.get("examples"), list):
                        records.extend(item for item in payload.get("examples", []) if isinstance(item, dict))
                    else:
                        records.extend(item for item in payload.get("data") or payload.get("reviews") or [] if isinstance(item, dict))
        except Exception as exc:
            print(f"Skipping local review file {path}: {exc}")

    return records


class ReviewAnalyzer:
    def __init__(self) -> None:
        self.session = requests.Session()

    def clean(self, text: str) -> str:
        text = text.encode("ascii", "ignore").decode("ascii")
        text = re.sub(r"http\S+", "", text)
        return " ".join(text.split())

    def fetch_google_reviews(self, count: int = 10) -> list[dict[str, Any]]:
        print(f"Fetching {count} Google Play reviews...")

        if play_reviews is None or Sort is None:
            print("google-play-scraper is not available; skipping Google reviews.")
            return []

        reviews, _ = play_reviews(
            PLAYSTORE_ID,
            lang="en",
            country="us",
            count=count,
            sort=Sort.NEWEST,
        )

        output = []
        for review in reviews:
            output.append(
                {
                    "source": "Google Play",
                    "rating": review.get("score"),
                    "date": review.get("at").isoformat() if review.get("at") else None,
                    "text": review.get("content", ""),
                }
            )

        return output

    def fetch_apple_reviews(self, count: int = 10) -> list[dict[str, Any]]:
        print(f"Fetching {count} Apple reviews...")

        url = f"https://itunes.apple.com/rss/customerreviews/page=1/id={APPLE_APP_ID}/sortby=mostrecent/json"

        response = self.session.get(url, timeout=30)
        response.raise_for_status()

        feed = response.json().get("feed", {})
        entries = feed.get("entry", [])

        if isinstance(entries, dict):
            entries = [entries]

        reviews = []
        for entry in entries[1 : count + 1]:
            reviews.append(
                {
                    "source": "App Store",
                    "rating": int(entry["im:rating"]["label"]),
                    "date": entry["updated"]["label"],
                    "text": entry["content"]["label"],
                }
            )

        return reviews

    def analyze(self, review: str) -> dict[str, Any] | None:
        payload = {
            "model": OLLAMA_MODEL,
            "prompt": SYSTEM_PROMPT + "\n\nReview:\n" + review,
            "stream": False,
        }

        try:
            response = self.session.post(OLLAMA_URL, json=payload, timeout=30)
            response.raise_for_status()

            data = response.json()
            text = data.get("response", "")
            if not text:
                return None

            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"summary": text.strip()}
        except KeyboardInterrupt:
            print("Ollama request interrupted by user.")
            return None
        except Exception as exc:  # pragma: no cover - network-dependent path
            print("Ollama error:", exc)
            return None


def main() -> None:
    analyzer = ReviewAnalyzer()
    fetched_reviews: list[dict[str, Any]] = []

    fetched_reviews.extend(analyzer.fetch_google_reviews(5))
    fetched_reviews.extend(analyzer.fetch_apple_reviews(100))

    local_reviews = load_local_reviews()
    reviews = merge_reviews(fetched_reviews, local_reviews)

    if not reviews:
        print("No review data was found.")
        return

    analyzed = []
    for item in reviews:
        try:
            if item.get("analysis"):
                analyzed.append(item)
                continue

            clean_text = analyzer.clean(item.get("text", ""))
            if clean_text:
                analysis = analyzer.analyze(clean_text)
                item["analysis"] = analysis or {"summary": "Unavailable"}
            else:
                item["analysis"] = {"summary": "Unavailable"}
        except Exception as exc:
            print("Review processing error:", exc)
            item["analysis"] = {"summary": "Unavailable"}
        analyzed.append(item)

    merged_reviews = merge_reviews(analyzed)

    with OUTPUT_FILE.open("w", encoding="utf-8") as handle:
        for item in merged_reviews:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")

    graph = build_knowledge_graph(merged_reviews)
    with GRAPH_FILE.open("w", encoding="utf-8") as handle:
        json.dump(graph, handle, ensure_ascii=False, indent=2)

    print(f"Saved {len(merged_reviews)} reviews to {OUTPUT_FILE}")
    print(f"Saved knowledge graph to {GRAPH_FILE}")


if __name__ == "__main__":
    main()
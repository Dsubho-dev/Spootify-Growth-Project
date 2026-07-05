"""Preprocess review files from `kaggle_data/` into chunked JSONL for retrieval.

Usage:
    python scripts/preprocess_reviews.py

This script prefers files in the `kaggle_data/` directory. If that directory is empty,
it will exit with a message (so you don't accidentally use the standalone JSONL).
"""
from pathlib import Path
import json
import sys
from typing import List, Dict

import pandas as pd


DATA_DIR = Path(__file__).with_name("..").resolve().parent / "kaggle_data"
OUT_DIR = Path("data")
OUT_DIR.mkdir(exist_ok=True)


def find_candidate_files(data_dir: Path) -> List[Path]:
    if not data_dir.exists():
        return []
    candidates = []
    for p in data_dir.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".json", ".jsonl", ".csv", ".tsv", ".parquet"}:
            candidates.append(p)
    return sorted(candidates)


def read_jsonl(path: Path) -> List[Dict]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def read_json(path: Path) -> List[Dict]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("data") or data.get("reviews") or []
    return []


def read_csv(path: Path) -> List[Dict]:
    df = pd.read_csv(path)
    records = df.to_dict(orient="records")
    return records


def extract_text(record: Dict) -> str:
    for key in ("text", "review", "content", "body", "comment"):
        if isinstance(record.get(key), str) and record.get(key).strip():
            return record.get(key).strip()
    # fallback: try all string values
    for v in record.values():
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def normalize_record(record: Dict) -> Dict:
    text = extract_text(record)
    rating = record.get("rating") or record.get("score") or None
    date = record.get("date") or record.get("created_at") or None
    source = record.get("source") or None
    return {"text": text, "rating": rating, "date": date, "source": source}


def dedupe(records: List[Dict]) -> List[Dict]:
    seen = set()
    out = []
    for r in records:
        t = (r.get("text") or "").strip()
        key = t.lower()
        if not t:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def chunk_records(records: List[Dict], chunk_size: int = 20) -> List[Dict]:
    chunks = []
    for i in range(0, len(records), chunk_size):
        block = records[i : i + chunk_size]
        header = {
            "topic": "user_reviews",
            "count": len(block),
            "range": [i + 1, i + len(block)],
        }
        chunks.append({"header": header, "examples": block})
    return chunks


def main():
    candidates = find_candidate_files(DATA_DIR)
    if not candidates:
        # Fallback: check for a local JSONL file in the repository root
        repo_root = Path(__file__).resolve().parent.parent
        fallback = repo_root / "spotify_insights_20260704_155429.jsonl"
        if fallback.exists():
            print("No files found in 'kaggle_data/'. Using repository JSONL fallback: spotify_insights_20260704_155429.jsonl")
            candidates = [fallback]
        else:
            print("No files found in 'kaggle_data/'. Please download the Kaggle dataset into that folder or add a JSONL file named 'spotify_insights_20260704_155429.jsonl' to the repo root.")
            sys.exit(1)

    records = []
    for p in candidates:
        if p.suffix.lower() == ".jsonl":
            rows = read_jsonl(p)
        elif p.suffix.lower() == ".json":
            rows = read_json(p)
        elif p.suffix.lower() in {".csv", ".tsv", ".parquet"}:
            try:
                rows = read_csv(p)
            except Exception:
                rows = []
        else:
            rows = []

        for r in rows:
            nr = normalize_record(r)
            if nr["text"]:
                records.append(nr)

    if not records:
        print("No extractable review records found in Kaggle files.")
        sys.exit(1)

    records = dedupe(records)
    print(f"Found {len(records)} unique reviews from Kaggle data files.")

    chunks = chunk_records(records, chunk_size=20)
    out_path = OUT_DIR / "kaggle_review_chunks.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"Wrote {len(chunks)} chunks to {out_path}")


if __name__ == "__main__":
    main()

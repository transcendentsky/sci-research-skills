#!/usr/bin/env python3
"""Stage 5: screen candidates.jsonl into shortlist.jsonl."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "of", "on", "or", "the", "to", "using", "via", "with", "risk",
    "source", "question", "evidence", "priority", "research", "study",
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            rows.append(item)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def keywords(text: str, limit: int = 40) -> list[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_+-]{2,}", text.lower())
    counts: dict[str, int] = {}
    for token in tokens:
        if token in STOPWORDS:
            continue
        counts[token] = counts.get(token, 0) + 1
    return [word for word, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]]


def score(row: dict[str, Any], topic_terms: list[str]) -> tuple[float, float, int]:
    blob = f"{row.get('title', '')} {row.get('abstract', '')} {row.get('venue', '')}".lower()
    overlap = sum(1 for term in topic_terms if term in blob)
    relevance = min(1.0, overlap / max(4, min(len(topic_terms), 12)))
    quality = 0.35
    if row.get("doi") or row.get("arxiv_id"):
        quality += 0.2
    if row.get("venue"):
        quality += 0.1
    if row.get("abstract"):
        quality += 0.15
    if row.get("source") in {"openalex", "arxiv", "semantic_scholar"}:
        quality += 0.1
    if row.get("is_placeholder"):
        quality = min(quality, 0.1)
        relevance = min(relevance, 0.2)
    return round(relevance, 3), round(min(1.0, quality), 3), overlap


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="candidates.jsonl")
    parser.add_argument("--problem-tree", default="problem_tree.md")
    parser.add_argument("--topic", default="")
    parser.add_argument("--output", default="shortlist.jsonl")
    parser.add_argument("--min-shortlist", type=int, default=15)
    parser.add_argument("--threshold", type=float, default=0.15)
    args = parser.parse_args()

    candidates = read_jsonl(Path(args.candidates))
    context = args.topic
    problem_tree = Path(args.problem_tree)
    if problem_tree.exists():
        context += "\n" + problem_tree.read_text(encoding="utf-8")
    topic_terms = keywords(context or " ".join(str(c.get("title", "")) for c in candidates))

    scored = []
    for row in candidates:
        relevance, quality, overlap = score(row, topic_terms)
        item = dict(row)
        item["keyword_overlap"] = overlap
        item["relevance_score"] = relevance
        item["quality_score"] = quality
        item["keep_reason"] = (
            "Relevant keyword overlap with traceable metadata"
            if not item.get("is_placeholder")
            else "Placeholder retained only because verified evidence was insufficient"
        )
        scored.append(item)

    filtered = [
        row for row in scored
        if row["relevance_score"] >= args.threshold and not row.get("is_placeholder")
    ]
    if len(filtered) < args.min_shortlist:
        supplement = [
            row for row in scored
            if row not in filtered
        ]
        supplement.sort(key=lambda r: (r.get("is_placeholder", False), -r["relevance_score"], -r["quality_score"]))
        filtered.extend(supplement[: args.min_shortlist - len(filtered)])

    filtered.sort(key=lambda r: (-r["relevance_score"], -r["quality_score"], str(r.get("title", ""))))
    write_jsonl(Path(args.output), filtered[: max(args.min_shortlist, len(filtered))])
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

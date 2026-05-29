#!/usr/bin/env python3
"""Stage 6: extract markdown knowledge cards from shortlist.jsonl."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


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


def safe_slug(text: str, fallback: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return (slug or fallback)[:80]


def infer_problem(row: dict[str, Any]) -> str:
    title = str(row.get("title", ""))
    return f"What does this source contribute to the research question? Source title: {title}"


def infer_method(row: dict[str, Any]) -> str:
    abstract = str(row.get("abstract", ""))
    if not abstract:
        return "Not specified in available metadata."
    method_terms = ["method", "model", "framework", "algorithm", "experiment", "analysis", "benchmark"]
    sentences = re.split(r"(?<=[.!?])\s+", abstract)
    for sentence in sentences:
        if any(term in sentence.lower() for term in method_terms):
            return sentence[:500]
    return abstract[:500]


def infer_metrics(row: dict[str, Any]) -> str:
    abstract = str(row.get("abstract", ""))
    matches = re.findall(r"\b(accuracy|f1|auc|precision|recall|rmse|mae|loss|latency|throughput|p-value|effect size)\b", abstract, re.I)
    return ", ".join(sorted(set(m.lower() for m in matches))) if matches else "Not specified in available metadata."


def write_card(path: Path, row: dict[str, Any], idx: int, web_context: str) -> None:
    title = str(row.get("title") or f"Paper {idx}")
    cite_key = str(row.get("cite_key") or "")
    abstract = str(row.get("abstract") or "")
    findings = abstract[:700] if abstract else "Not specified in available metadata."
    limitations = (
        "Metadata-only extraction; verify against full text before making strong claims."
        if not abstract or row.get("is_placeholder")
        else "Limitations not explicit in metadata; inspect full text."
    )
    relevance = str(row.get("keep_reason", "Selected during screening."))
    if web_context:
        relevance += " Web context was available but should be treated as supporting evidence only."
    content = f"""# {title}

## Cite Key
{cite_key}

## Problem
{infer_problem(row)}

## Method
{infer_method(row)}

## Data
Not specified in available metadata.

## Metrics
{infer_metrics(row)}

## Findings
{findings}

## Limitations
{limitations}

## Relevance
{relevance}

## Citation
- URL: {row.get("url", "")}
- DOI: {row.get("doi", "")}
- arXiv ID: {row.get("arxiv_id", "")}
- Source: {row.get("source", "")}
- Year: {row.get("year", "")}
"""
    path.write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shortlist", default="shortlist.jsonl")
    parser.add_argument("--cards-dir", default="cards")
    parser.add_argument("--web-context", default="")
    parser.add_argument("--max-cards", type=int, default=100)
    args = parser.parse_args()

    rows = read_jsonl(Path(args.shortlist))
    cards_dir = Path(args.cards_dir)
    cards_dir.mkdir(parents=True, exist_ok=True)
    web_context = ""
    if args.web_context and Path(args.web_context).exists():
        web_context = Path(args.web_context).read_text(encoding="utf-8")[:10_000]

    index: list[dict[str, Any]] = []
    for idx, row in enumerate(rows[: args.max_cards], 1):
        slug = safe_slug(str(row.get("cite_key") or row.get("title") or ""), f"card-{idx}")
        path = cards_dir / f"{idx:03d}-{slug}.md"
        write_card(path, row, idx, web_context)
        index.append({"card_id": path.stem, "title": row.get("title", ""), "path": str(path)})

    (cards_dir / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
    print(cards_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

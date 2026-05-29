#!/usr/bin/env python3
"""Stage 3: build search_plan.yaml, sources.json, and queries.json.

Inputs:
  - problem_tree.md
  - optional topic/domain values

Outputs:
  - search_plan.yaml
  - sources.json
  - queries.json
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "for", "from",
    "how", "in", "into", "is", "it", "of", "on", "or", "that", "the",
    "their", "this", "to", "using", "via", "what", "when", "where", "which",
    "with", "without", "within", "research", "study", "paper", "question",
    "evidence", "needed", "priority", "ranking", "risk", "source", "scope",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def keywords(text: str, limit: int = 40) -> list[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_+-]{2,}", text.lower())
    counts: dict[str, int] = {}
    for token in tokens:
        if token in STOPWORDS or token.isdigit():
            continue
        counts[token] = counts.get(token, 0) + 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _ in ranked[:limit]]


def extract_topic(problem_tree: str, explicit_topic: str) -> str:
    if explicit_topic.strip():
        return explicit_topic.strip()
    source = re.search(r"## Source\s+(.*?)(?:\n## |\Z)", problem_tree, re.S | re.I)
    if source:
        lines = [line.strip(" -") for line in source.group(1).splitlines() if line.strip()]
        if lines:
            return lines[0][:180]
    for line in problem_tree.splitlines():
        stripped = line.strip(" #-\t")
        if stripped and len(stripped.split()) >= 3:
            return stripped[:180]
    return "autonomous research topic"


def extract_subquestions(problem_tree: str) -> list[str]:
    block = re.search(r"## Sub-questions\s+(.*?)(?:\n## |\Z)", problem_tree, re.S | re.I)
    text = block.group(1) if block else problem_tree
    questions: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if re.match(r"^\d+[\.)]\s+", stripped):
            cleaned = re.sub(r"^\d+[\.)]\s+", "", stripped).strip()
            if cleaned and not cleaned.lower().startswith(("why it matters", "evidence")):
                questions.append(cleaned)
    return questions[:8]


def compact_query(words: list[str], suffix: str = "", size: int = 5) -> str:
    selected = words[:size]
    if suffix:
        selected.append(suffix)
    return " ".join(selected).strip()


def build_queries(topic: str, problem_tree: str) -> list[str]:
    topic_words = keywords(topic, 16)
    all_words = keywords(problem_tree, 48)
    subquestions = extract_subquestions(problem_tree)

    candidates: list[str] = []
    if topic_words:
        candidates.extend(
            [
                compact_query(topic_words, size=5),
                compact_query(topic_words, "survey", size=4),
                compact_query(topic_words, "benchmark", size=4),
                compact_query(topic_words, "dataset", size=4),
            ]
        )

    for sq in subquestions[:4]:
        sq_words = keywords(sq, 10)
        if sq_words:
            candidates.append(compact_query(sq_words, size=6))
            candidates.append(compact_query(sq_words, "methods", size=4))

    if all_words:
        candidates.extend(
            [
                compact_query(all_words[:8], "evaluation", size=5),
                compact_query(all_words[3:12], "baseline", size=5),
                compact_query(all_words[6:15], "limitations", size=5),
                compact_query(all_words[9:18], "recent advances", size=4),
            ]
        )

    seen: set[str] = set()
    unique: list[str] = []
    for query in candidates:
        query = re.sub(r"\s+", " ", query).strip()
        if not query or query.lower() in seen:
            continue
        seen.add(query.lower())
        unique.append(query)
    while len(unique) < 8:
        unique.append(f"{compact_query(all_words or topic_words or ['research'], size=4)} topic {len(unique) + 1}")
    return unique[:12]


def choose_sources(domain: str) -> list[dict[str, Any]]:
    domain_l = domain.lower()
    sources = [
        {
            "id": "openalex",
            "name": "OpenAlex",
            "type": "api",
            "url": "https://api.openalex.org/works",
            "status": "planned",
        },
        {
            "id": "semantic_scholar",
            "name": "Semantic Scholar",
            "type": "api",
            "url": "https://api.semanticscholar.org/graph/v1/paper/search",
            "status": "planned",
        },
        {
            "id": "arxiv",
            "name": "arXiv",
            "type": "api",
            "url": "https://export.arxiv.org/api/query",
            "status": "planned",
        },
    ]
    if any(term in domain_l for term in ("bio", "medical", "clinical", "pubmed")):
        sources.append(
            {
                "id": "pubmed",
                "name": "PubMed",
                "type": "api",
                "url": "https://pubmed.ncbi.nlm.nih.gov/",
                "status": "planned",
            }
        )
    if any(term in domain_l for term in ("computer", "nlp", "vision", "machine", "learning")):
        sources.append(
            {
                "id": "dblp",
                "name": "DBLP",
                "type": "index",
                "url": "https://dblp.org/",
                "status": "planned",
            }
        )
    return sources


def yaml_quote(value: Any, indent: int = 0) -> str:
    pad = " " * indent
    if isinstance(value, dict):
        lines: list[str] = []
        for key, item in value.items():
            if isinstance(item, (dict, list)):
                lines.append(f"{pad}{key}:")
                lines.append(yaml_quote(item, indent + 2))
            else:
                lines.append(f"{pad}{key}: {json.dumps(item, ensure_ascii=False)}")
        return "\n".join(lines)
    if isinstance(value, list):
        lines = []
        for item in value:
            if isinstance(item, (dict, list)):
                lines.append(f"{pad}-")
                lines.append(yaml_quote(item, indent + 2))
            else:
                lines.append(f"{pad}- {json.dumps(item, ensure_ascii=False)}")
        return "\n".join(lines)
    return f"{pad}{json.dumps(value, ensure_ascii=False)}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problem-tree", default="problem_tree.md")
    parser.add_argument("--topic", default="")
    parser.add_argument("--domain", default="general")
    parser.add_argument("--output-dir", default=".")
    parser.add_argument("--year-min", type=int, default=2020)
    args = parser.parse_args()

    problem_tree = read_text(Path(args.problem_tree))
    topic = extract_topic(problem_tree, args.topic)
    queries = build_queries(topic, problem_tree)
    sources = choose_sources(args.domain)
    generated = now()

    plan = {
        "topic": topic,
        "domain": args.domain,
        "generated": generated,
        "search_strategies": [
            {
                "name": "core_keyword_search",
                "queries": queries[:4],
                "sources": ["openalex", "semantic_scholar", "arxiv"],
                "max_results_per_query": 30,
            },
            {
                "name": "method_benchmark_search",
                "queries": queries[4:8],
                "sources": ["openalex", "semantic_scholar", "arxiv"],
                "max_results_per_query": 30,
            },
            {
                "name": "foundational_and_gap_search",
                "queries": queries[8:] or queries[:4],
                "sources": ["openalex", "semantic_scholar"],
                "max_results_per_query": 20,
            },
        ],
        "filters": {
            "min_year": args.year_min,
            "language": ["en"],
            "peer_review_preferred": True,
        },
        "deduplication": {
            "keys": ["doi", "arxiv_id", "url", "normalized_title"],
            "title_fuzzy_threshold": 0.9,
        },
    }

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "search_plan.yaml").write_text(yaml_quote(plan) + "\n", encoding="utf-8")
    (out_dir / "sources.json").write_text(
        json.dumps({"sources": sources, "count": len(sources), "generated": generated}, indent=2),
        encoding="utf-8",
    )
    (out_dir / "queries.json").write_text(
        json.dumps({"queries": queries, "year_min": args.year_min, "generated": generated}, indent=2),
        encoding="utf-8",
    )
    print(out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

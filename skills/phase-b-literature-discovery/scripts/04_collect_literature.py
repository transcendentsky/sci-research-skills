#!/usr/bin/env python3
"""Stage 4: collect candidate literature into candidates.jsonl.

The script uses public APIs when available and falls back to explicitly marked
placeholder candidates when network/API access fails. Placeholders are for
pipeline continuity only and must not be treated as evidence.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_queries(path: Path) -> tuple[list[str], int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    queries = [str(q) for q in data.get("queries", []) if str(q).strip()]
    return queries or ["research"], int(data.get("year_min", 2020))


def fetch_json(url: str, timeout: float = 12.0) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "phase-b-literature-discovery/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def fetch_text(url: str, timeout: float = 12.0) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "phase-b-literature-discovery/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def normalize_title(title: str) -> str:
    return re.sub(r"\W+", " ", title.lower()).strip()


def cite_key(authors: list[str], year: int | None, title: str) -> str:
    surname = "unknown"
    if authors:
        surname = re.sub(r"\W+", "", authors[0].split()[-1].lower()) or "unknown"
    first_word = re.sub(r"\W+", "", (title.split() or ["paper"])[0].lower()) or "paper"
    return f"{surname}{year or 'nd'}{first_word}"


def openalex_search(query: str, year_min: int, limit: int) -> list[dict[str, Any]]:
    params = {
        "search": query,
        "filter": f"from_publication_date:{year_min}-01-01",
        "per-page": str(limit),
    }
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    data = fetch_json(url)
    rows = []
    for item in data.get("results", []):
        title = item.get("title") or ""
        if not title:
            continue
        authors = [
            a.get("author", {}).get("display_name", "")
            for a in item.get("authorships", [])
            if a.get("author", {}).get("display_name")
        ]
        year = item.get("publication_year")
        doi = item.get("doi")
        rows.append(
            {
                "id": item.get("id", ""),
                "title": title,
                "authors": authors,
                "year": year,
                "venue": (item.get("primary_location") or {}).get("source", {}).get("display_name", ""),
                "doi": doi,
                "arxiv_id": "",
                "abstract": "",
                "url": doi or item.get("id", ""),
                "source": "openalex",
                "query": query,
                "cite_key": cite_key(authors, year, title),
                "collected_at": now(),
            }
        )
    return rows


def arxiv_search(query: str, year_min: int, limit: int) -> list[dict[str, Any]]:
    params = {
        "search_query": f"all:{query}",
        "start": "0",
        "max_results": str(limit),
        "sortBy": "relevance",
    }
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    text = fetch_text(url)
    root = ET.fromstring(text)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    rows = []
    for entry in root.findall("atom:entry", ns):
        title = " ".join((entry.findtext("atom:title", "", ns) or "").split())
        published = entry.findtext("atom:published", "", ns) or ""
        year = int(published[:4]) if published[:4].isdigit() else None
        if year is not None and year < year_min:
            continue
        authors = [
            a.findtext("atom:name", "", ns) or ""
            for a in entry.findall("atom:author", ns)
        ]
        url_id = entry.findtext("atom:id", "", ns) or ""
        arxiv_id = url_id.rstrip("/").split("/")[-1]
        abstract = " ".join((entry.findtext("atom:summary", "", ns) or "").split())
        rows.append(
            {
                "id": url_id,
                "title": title,
                "authors": authors,
                "year": year,
                "venue": "arXiv",
                "doi": "",
                "arxiv_id": arxiv_id,
                "abstract": abstract,
                "url": url_id,
                "source": "arxiv",
                "query": query,
                "cite_key": cite_key(authors, year, title),
                "collected_at": now(),
            }
        )
    return rows


def dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out = []
    for row in rows:
        key = str(row.get("doi") or row.get("arxiv_id") or row.get("url") or normalize_title(str(row.get("title", ""))))
        key = key.lower().strip()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def fallback_candidates(queries: list[str], count: int) -> list[dict[str, Any]]:
    rows = []
    for idx in range(count):
        query = queries[idx % len(queries)]
        title = f"[Unverified placeholder] Candidate {idx + 1} for {query}"
        rows.append(
            {
                "id": f"placeholder-{idx + 1}",
                "title": title,
                "authors": [],
                "year": None,
                "venue": "",
                "doi": "",
                "arxiv_id": "",
                "abstract": f"Placeholder generated because real literature collection failed for query: {query}.",
                "url": "",
                "source": "placeholder",
                "query": query,
                "cite_key": "",
                "collected_at": now(),
                "is_placeholder": True,
            }
        )
    return rows


def bibtex_entry(row: dict[str, Any]) -> str | None:
    if row.get("is_placeholder"):
        return None
    key = row.get("cite_key") or cite_key(row.get("authors", []), row.get("year"), row.get("title", ""))
    title = row.get("title", "Untitled")
    authors = " and ".join(row.get("authors", []) or ["Unknown"])
    year = row.get("year") or "n.d."
    url = row.get("url", "")
    return f"@article{{{key},\n  title={{{title}}},\n  author={{{authors}}},\n  year={{{year}}},\n  url={{{url}}},\n}}"


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="queries.json")
    parser.add_argument("--search-plan", default="search_plan.yaml")
    parser.add_argument("--output-dir", default=".")
    parser.add_argument("--limit-per-query", type=int, default=10)
    parser.add_argument("--min-candidates", type=int, default=20)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    queries, year_min = load_queries(Path(args.queries))
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    real_search = False

    if not args.offline:
        for query in queries:
            for fn in (openalex_search, arxiv_search):
                try:
                    found = fn(query, year_min, args.limit_per_query)
                    if found:
                        real_search = True
                        rows.extend(found)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{fn.__name__} failed for {query}: {exc}")
            time.sleep(0.2)

    rows = dedupe(rows)
    if len(rows) < args.min_candidates:
        rows.extend(fallback_candidates(queries, args.min_candidates - len(rows)))
    rows = dedupe(rows)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(out_dir / "candidates.jsonl", rows)

    bib_entries = [entry for row in rows if (entry := bibtex_entry(row))]
    if bib_entries:
        (out_dir / "references.bib").write_text("\n\n".join(bib_entries) + "\n", encoding="utf-8")

    source_counts: dict[str, int] = {}
    for row in rows:
        source = str(row.get("source", "unknown"))
        source_counts[source] = source_counts.get(source, 0) + 1
    (out_dir / "search_meta.json").write_text(
        json.dumps(
            {
                "real_search": real_search,
                "queries_used": queries,
                "year_min": year_min,
                "total_candidates": len(rows),
                "source_counts": source_counts,
                "errors": errors,
                "generated": now(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(out_dir / "candidates.jsonl")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

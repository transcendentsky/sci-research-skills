---
name: phase-b-literature-discovery
description: Guides Phase B literature discovery for an autonomous research pipeline. Use when designing search strategies, collecting candidate papers, screening relevance and quality, and extracting structured evidence cards for synthesis.
metadata:
  category: autonomous-research
  trigger-keywords: "literature discovery,search strategy,search plan,candidate papers,screening,shortlist,knowledge cards,evidence extraction,phase B,stage 3,stage 4,stage 5,stage 6"
  applicable-stages: "3,4,5,6"
  priority: "1"
  version: "1.0"
  author: codex
---

# Phase B: Literature Discovery

## Purpose

Use this skill to build an auditable evidence base from a scoped research problem. Phase B has four stages:

- Stage 3: Search strategy.
- Stage 4: Literature collection.
- Stage 5: Literature screening.
- Stage 6: Knowledge extraction.

The phase should produce a shortlist of credible sources and structured knowledge cards that can support synthesis and hypothesis generation.

## Stage 3: Search Strategy

Inputs:

- `problem_tree.md`
- User topic and domain.

Outputs:

- `search_plan.yaml`
- `sources.json`
- `queries.json`

Script:

```bash
python scripts/03_build_search_strategy.py \
  --problem-tree problem_tree.md \
  --topic "optional topic override" \
  --domain "optional domain" \
  --output-dir .
```

Run this script first. It reads `problem_tree.md` and writes the three Stage 3 output files. If it fails, manually create the same files from the `problem_tree.md` content and record the fallback assumptions in `sources.json`.

Steps:

1. Convert prioritized sub-questions into search concepts.
2. For each concept, list synonyms, abbreviations, related methods, datasets, benchmarks, and theoretical terms.
3. Create at least 3 complementary strategies:
   - Core keyword search.
   - Method or benchmark search.
   - Citation-chaining or seminal-work search.
4. Generate at least 8 short queries. Keep each query close to 3-6 high-signal words.
5. Select sources appropriate to the domain, such as arXiv, Semantic Scholar, OpenAlex, PubMed, Crossref, DBLP, ACL Anthology, Web of Science, or domain-specific repositories.
6. Define filters:
   - Minimum year.
   - Language.
   - Publication type.
   - Peer-review preference.
   - Domain-specific constraints.
7. Define deduplication rules by DOI, arXiv ID, canonical URL, and title similarity.
8. Record source status and query provenance.

Quality checks:

- Queries trace back to sub-questions.
- Search terms are diverse enough to avoid one-method tunnel vision.
- Sources match the domain.
- Long natural-language topics are shortened into keyword queries.
- `queries.json` contains unique queries and a year filter.

## Stage 4: Literature Collection

Inputs:

- `search_plan.yaml`
- `queries.json`

Outputs:

- `candidates.jsonl`
- `search_meta.json`
- Optional `references.bib`
- Optional `web_context.md`
- Optional `web_search_result.json`

Script:

```bash
python scripts/04_collect_literature.py \
  --search-plan search_plan.yaml \
  --queries queries.json \
  --output-dir .
```

Run this script first. It tries public academic APIs and writes `candidates.jsonl`, `search_meta.json`, and `references.bib` when traceable metadata is available. If network access fails, the script emits explicitly marked placeholder candidates for pipeline continuity; do not treat placeholders as evidence.

Steps:

1. Execute each query against the selected academic sources.
2. Normalize each paper into a consistent record:
   - id.
   - title.
   - authors.
   - year.
   - venue.
   - DOI, arXiv ID, or other stable identifier.
   - abstract.
   - URL.
   - source.
   - query provenance.
   - collection timestamp.
3. Deduplicate candidates.
4. Add foundational or seminal papers when they are clearly relevant.
5. Optionally augment with web or scholar search if academic APIs are sparse.
6. Generate BibTeX entries for real, traceable candidates.
7. Write collection metadata showing query count, year filter, candidate count, source mix, and whether results came from real search or fallback generation.

Quality checks:

- `candidates.jsonl` is non-empty.
- Records are machine-readable JSONL.
- Each candidate is traceable to a source or clearly marked as fallback.
- Placeholder or unverified records are explicitly labeled and should not be treated as evidence.
- Bibliography records should not be fabricated when identifiers are missing.

## Stage 5: Literature Screening

Inputs:

- `candidates.jsonl`
- Research topic.
- Domain labels.
- Quality threshold.

Output:

- `shortlist.jsonl`

Script:

```bash
python scripts/05_screen_literature.py \
  --candidates candidates.jsonl \
  --problem-tree problem_tree.md \
  --output shortlist.jsonl
```

Run this script first. It scores candidates by topic overlap and metadata quality, then writes `shortlist.jsonl`. If it fails, screen `candidates.jsonl` manually using the same scoring intent: topical relevance, methodological quality, metadata traceability, and usefulness for the sub-questions.

Steps:

1. Extract topic keywords from the research topic and domain.
2. Pre-filter candidates by checking title and abstract keyword overlap.
3. If pre-filtering removes everything, return to the original candidate pool and continue cautiously.
4. Screen remaining candidates for:
   - Topical relevance.
   - Methodological quality.
   - Recency or foundational status.
   - Source credibility.
   - Usefulness for sub-questions.
   - Availability of metadata for citation.
5. Preserve source identifiers such as DOI, arXiv ID, paper ID, cite key, and URL.
6. Assign relevance and quality scores.
7. Add a concise keep reason for each shortlisted paper.
8. Keep enough papers to support synthesis. A practical target is at least 15 credible sources unless the domain is genuinely sparse.

Quality checks:

- Shortlist entries are genuinely relevant to the scoped topic.
- Each kept paper has a reason.
- Off-topic but high-quality papers are rejected.
- The shortlist has enough diversity across methods, datasets, baselines, and viewpoints.
- If evidence is weak, reject or repeat collection instead of forcing synthesis.

## Stage 6: Knowledge Extraction

Inputs:

- `shortlist.jsonl`
- Optional `web_context.md`

Output:

- `cards/`

Script:

```bash
python scripts/06_extract_knowledge_cards.py \
  --shortlist shortlist.jsonl \
  --cards-dir cards
```

If `web_context.md` exists, pass it as:

```bash
python scripts/06_extract_knowledge_cards.py \
  --shortlist shortlist.jsonl \
  --web-context web_context.md \
  --cards-dir cards
```

Run this script first. It converts each shortlist entry into a standalone markdown card and writes `cards/index.json`. If it fails, create cards manually with the same sections: Cite Key, Problem, Method, Data, Metrics, Findings, Limitations, Relevance, Citation.

Steps:

1. Create one structured knowledge card per shortlisted paper where feasible.
2. Preserve citation keys and stable identifiers.
3. Extract:
   - Research problem.
   - Method.
   - Data or materials.
   - Metrics.
   - Main findings.
   - Limitations.
   - Relevance to sub-questions.
   - Citation or source link.
4. If web context is available, use it only as supporting context and keep source provenance clear.
5. Write each card as a standalone markdown file.

Quality checks:

- Cards use a consistent schema.
- Claims are grounded in the source metadata or extracted text.
- Limitations and contradictions are captured.
- Cards contain enough information for clustering and gap analysis.
- Citation identifiers are preserved exactly when available.

## Failure Handling

- Always try the stage script before improvising. The script outputs are the interface contract for the next stage.
- If API search fails, switch sources and record the failure.
- If candidate volume is too low, broaden queries before lowering quality standards.
- If metadata is incomplete, keep only records that remain traceable.
- If screening produces a weak shortlist, return to collection rather than manufacturing evidence.
- If knowledge extraction is uncertain, mark uncertainty explicitly in the card.

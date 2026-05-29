---
name: phase-c-knowledge-synthesis
description: Guides Phase C knowledge synthesis for an autonomous research pipeline. Use when clustering evidence cards, identifying research gaps, synthesizing findings, and generating falsifiable hypotheses with measurable predictions and failure conditions.
metadata:
  category: autonomous-research
  trigger-keywords: "knowledge synthesis,evidence synthesis,topic clusters,research gaps,hypothesis generation,falsifiable hypotheses,predictions,novelty,phase C,stage 7,stage 8"
  applicable-stages: "7,8"
  priority: "1"
  version: "1.0"
  author: codex
---

# Phase C: Knowledge Synthesis

## Purpose

Use this skill to transform literature evidence into testable research directions. Phase C has two stages:

- Stage 7: Knowledge synthesis.
- Stage 8: Hypothesis generation.

The phase should bridge literature review and experiment design. It should not merely summarize papers; it must identify gaps and turn them into falsifiable hypotheses.

## Stage 7: Knowledge Synthesis

Inputs:

- `cards/`
- Research topic.

Output:

- `synthesis.md`

Steps:

1. Read knowledge cards as evidence units.
2. Cluster cards by one or more useful dimensions:
   - Problem setting.
   - Mechanism.
   - Method family.
   - Dataset or material.
   - Evaluation metric.
   - Contradiction or unresolved result.
3. For each cluster, summarize:
   - Consensus findings.
   - Representative methods.
   - Common datasets or benchmarks.
   - Reported metrics.
   - Known limitations.
   - Conflicting evidence.
4. Identify at least 2 specific research gaps. A valid gap should name what is missing, why it matters, and what evidence could close it.
5. Rank gaps by novelty, feasibility, expected impact, and alignment with the original goal.
6. Produce prioritized opportunities that can directly feed hypothesis generation.

Recommended `synthesis.md` structure:

```markdown
# Knowledge Synthesis

## Cluster Overview

## Cluster 1

## Cluster 2

## Contradictions and Uncertainties

## Research Gaps

## Prioritized Opportunities

## Implications for Hypothesis Generation
```

Quality checks:

- Every major claim is traceable to one or more knowledge cards.
- Gaps are specific, not generic "more research is needed" statements.
- Negative evidence and contradictions are preserved.
- The synthesis names variables, methods, baselines, datasets, or metrics useful for experiments.
- Prioritized opportunities are feasible under known constraints.

## Stage 8: Hypothesis Generation

Inputs:

- `synthesis.md`
- Optional original topic and constraints.
- Optional candidate-paper metadata for novelty checking.
- Optional human guidance.

Outputs:

- `hypotheses.md`
- Optional `novelty_report.json`
- Optional debate or perspective notes.

Steps:

1. Select the most valuable research gaps from the synthesis.
2. Generate at least 2 hypotheses.
3. For each hypothesis, include:
   - Evidence gap.
   - Hypothesis statement.
   - Rationale.
   - Null hypothesis.
   - Alternative hypothesis.
   - Mechanism or causal story.
   - Measurable prediction.
   - Required controls.
   - Potential confounds.
   - Failure or refutation condition.
   - Feasibility notes.
4. Use competing perspectives when helpful:
   - Innovative perspective: what new idea could work.
   - Pragmatic perspective: what can be tested reliably.
   - Contrarian perspective: why the claim might fail.
5. Revise hypotheses based on human guidance when provided.
6. Optionally check novelty against already collected literature and record the result as advisory, not as a hard gate.
7. Rank hypotheses by novelty, feasibility, expected information gain, and experiment readiness.

Recommended `hypotheses.md` structure:

```markdown
# Hypotheses

## Ranked Summary

## H1

- Evidence gap:
- Hypothesis:
- Rationale:
- Null hypothesis:
- Alternative hypothesis:
- Mechanism:
- Measurable prediction:
- Controls:
- Confounds:
- Failure condition:
- Feasibility:

## H2

## Experiment Design Handoff
```

Quality checks:

- Each hypothesis is falsifiable.
- Each hypothesis maps to measurable variables or comparisons.
- Predictions include direction and, when possible, expected magnitude.
- Failure conditions are explicit.
- Hypotheses are grounded in the synthesis and do not invent evidence.
- The final handoff is sufficient for an experiment design phase.

## Failure Handling

- If synthesis is too thin, return to literature discovery and improve evidence cards.
- If gaps are too broad, narrow by method, dataset, population, metric, or mechanism.
- If a hypothesis cannot be refuted, rewrite it as a measurable comparison.
- If all hypotheses are infeasible, lower scope before moving to experiment design.
- If novelty is weak, either reformulate the mechanism or position the contribution as replication, benchmark, stress test, or synthesis.

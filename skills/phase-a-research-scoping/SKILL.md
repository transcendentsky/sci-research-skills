---
name: phase-a-research-scoping
description: Guides Phase A research scoping for an autonomous research pipeline. Use when turning a broad research topic into a SMART goal, recording feasibility constraints, and decomposing the goal into prioritized sub-questions for downstream literature discovery.
metadata:
  category: autonomous-research
  trigger-keywords: "research scoping,topic initialization,SMART goal,problem decomposition,sub-questions,scope,constraints,feasibility,phase A,stage 1,stage 2"
  applicable-stages: "1,2"
  priority: "1"
  version: "1.0"
  author: codex
---

# Phase A: Research Scoping

## Purpose

Use this skill to convert a user-provided research topic into a bounded, testable research plan. Phase A has two stages:

- Stage 1: Topic initialization.
- Stage 2: Problem decomposition.

The output must be useful to a later literature discovery phase without requiring additional explanation.

## Stage 1: Topic Initialization

Inputs:

- User research topic.
- Optional domain labels.
- Optional project constraints such as compute, data access, timeline, quality threshold, and allowed methods.

Outputs:

- `goal.md`
- `hardware_profile.json`

Hardware detection:

1. Before writing final feasibility assumptions, run the bundled script:

   ```bash
   python scripts/detect_hardware.py --output hardware_profile.json
   ```

2. Read `hardware_profile.json` and use it to ground compute feasibility claims in `goal.md`.
3. The profile must include these top-level fields:
   - `has_gpu`: boolean.
   - `gpu_type`: one of `cuda`, `mps`, or `cpu`.
   - `gpu_name`: accelerator name, or `CPU only`.
   - `vram_mb`: integer or `null`.
   - `tier`: one of `high`, `limited`, or `cpu_only`.
   - `warning`: empty string or a concrete warning.
4. The profile should also include OS, Python, CPU, and memory details. It should not include detection tool paths.
5. If the script fails, or if `hardware_profile.json` is missing or empty, do not stop the phase. Use other available means to infer the environment, such as platform/system commands, runtime metadata, package manager information, or explicit user-provided constraints.
6. If fallback checks still cannot determine a field, write `unknown` or `null`; never assume GPU, CUDA, memory size, or operating system details.

Steps:

1. Run hardware detection and save `hardware_profile.json`.
2. Write `goal.md` with exactly these required top-level sections:
   - `Topic`: the broad research area.
   - `Novel Angle`: the underexplored concrete aspect, why it is timely, and how it differs from standard approaches.
   - `Scope`: a focus narrow enough for one publishable paper.
   - `SMART Goal`: a specific, measurable, achievable, relevant, and time-bounded goal.
   - `Constraints`: compute budget, available tools, and data access limits.
   - `Success Criteria`: concrete outcomes that would make the result publishable.
   - `Generated`: timestamp.
3. Restate the topic as one primary research question within `Topic` or `SMART Goal`.
4. Define scope: domain, system or population, methods in scope, methods out of scope, and expected contribution.
5. Write the `SMART Goal` section:
   - Specific: exact research target.
   - Measurable: outcomes, metrics, or evidence needed.
   - Achievable: feasible with available data, tools, compute, and time.
   - Relevant: why the question matters scientifically.
   - Time-bounded: expected research or pipeline budget when known.
6. Record constraints and assumptions:
   - Data availability.
   - Compute or hardware.
   - Software/tooling.
   - Safety, ethics, and reproducibility.
   - Unknowns that need literature confirmation.
7. Define success criteria for the whole run, including minimum evidence, hypotheses, experiment readiness, quantitative results, and final artifact expectations.
8. Summarize the hardware profile in `Constraints`, including whether execution should assume GPU, CPU-only, limited memory, or unknown resources.

Required `goal.md` template:

```markdown
# Research Goal

## Topic
[Broad research area and primary research question.]

## Novel Angle
[Underexplored concrete aspect. Explain why this is timely and how it differs from standard methods.]

## Scope
[Focused scope narrow enough for one paper, including in-scope and out-of-scope boundaries.]

## SMART Goal
- Specific:
- Measurable:
- Achievable:
- Relevant:
- Time-bounded:

## Constraints
- Compute budget:
- Available tools:
- Data access limits:
- Hardware profile:
- Other assumptions or unknowns:

## Success Criteria
- [Publishable concrete outcome 1]
- [Publishable concrete outcome 2]
- [Publishable concrete outcome 3]

## Generated
[ISO-8601 timestamp]
```

Quality checks:

- The goal is narrower than the original user topic.
- `goal.md` contains all required sections: Topic, Novel Angle, Scope, SMART Goal, Constraints, Success Criteria, Generated.
- `Novel Angle` clearly states the underexplored aspect, timeliness, and difference from standard methods.
- `Scope` is narrow enough for one paper.
- `Success Criteria` describes publishable outcomes, not just pipeline completion.
- The goal implies measurable outcomes.
- Constraints are explicit.
- Unknowns are separated from assumptions.
- The document avoids promising unavailable datasets, APIs, compute, or tools.
- `hardware_profile.json` exists and is valid JSON, or `goal.md` explicitly explains why detection failed and what fallback evidence was used.

## Stage 2: Problem Decomposition

Inputs:

- `goal.md`

Output:

- `problem_tree.md`

Steps:

1. Extract the main variables, mechanisms, outcomes, candidate confounders, and feasibility constraints from `goal.md`.
2. Write `problem_tree.md` with exactly these required top-level sections:
   - `Source`: topic context derived from `goal.md`.
   - `Sub-questions`: at least 4 prioritized sub-questions.
   - `Priority Ranking`: explicit ranking of the sub-questions.
   - `Risks`: potential risk assessment.
3. Create at least 4 prioritized sub-questions.
4. For each sub-question, include:
   - Why it matters.
   - What evidence would answer it.
   - Whether it is primarily literature, experiment, theory, or framing work.
   - Dependencies on other sub-questions.
5. Rank sub-questions by scientific value, feasibility, and dependency order.
6. Identify risks that could invalidate the research direction:
   - Ambiguous task definition.
   - Missing or biased data.
   - Dataset leakage.
   - Metric mismatch.
   - Compute infeasibility.
   - Weak novelty.
7. Add downstream handoff notes within the relevant sections, especially concepts and keywords that should seed literature search.

Required `problem_tree.md` template:

```markdown
# Problem Decomposition

## Source
[Topic context derived from goal.md, including the Topic, Novel Angle, Scope, and key constraints.]

## Sub-questions
1. [Sub-question 1]
   - Why it matters:
   - Evidence needed:
   - Work type:
   - Dependencies:
2. [Sub-question 2]
   - Why it matters:
   - Evidence needed:
   - Work type:
   - Dependencies:
3. [Sub-question 3]
   - Why it matters:
   - Evidence needed:
   - Work type:
   - Dependencies:
4. [Sub-question 4]
   - Why it matters:
   - Evidence needed:
   - Work type:
   - Dependencies:

## Priority Ranking
1. [Highest-priority sub-question and rationale]
2. [Second-priority sub-question and rationale]
3. [Third-priority sub-question and rationale]
4. [Fourth-priority sub-question and rationale]

## Risks
- [Risk 1: likelihood, impact, mitigation]
- [Risk 2: likelihood, impact, mitigation]
- [Risk 3: likelihood, impact, mitigation]
```

Quality checks:

- `problem_tree.md` contains all required sections: Source, Sub-questions, Priority Ranking, Risks.
- At least 3 sub-questions are concrete and answerable.
- Prefer at least 4 prioritized sub-questions.
- Sub-questions are not just topic labels.
- The priority order is justified.
- Later literature search can derive terms from the problem tree.
- Risks include both scientific and operational risks.

## Failure Handling

- If the topic is too broad, narrow it by domain, dataset, method, population, metric, or application.
- If the topic is too vague, make conservative assumptions and label them as assumptions.
- If no measurable outcome exists, rewrite the topic before proceeding.
- If feasibility is unknown, do not block, but record the uncertainty for later stages.
- If `scripts/detect_hardware.py` fails, try a minimal fallback: detect OS, CPU count, memory, and GPU availability with whatever local commands or runtime APIs are available; record unresolved fields as `unknown`.

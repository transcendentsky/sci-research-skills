---
name: explainer
description: Create aligned, low-cognitive-load academic paper explainer webpages. Use when the user provides or references a research paper, PDF, arXiv/preprint, literature review, or scholarly article and asks to explain, 精读, 解读, summarize, visualize, or produce an HTML/webpage interpretation. Align the reader's goal, depth, thinking style, prerequisite knowledge, trust needs, analogies, evidence, and literature connections. Do not use for general web design unrelated to paper analysis.
---

# Paper Explainer

## Instructions

Transform one academic paper into a source-grounded, low-cognitive-load webpage. The final deliverable must be a usable HTML page or web app that explains the paper's core parts, not a prose-only answer.

Use the source paper as the authority. Do not invent methods, datasets, metrics, citations, or quantitative results. If a detail is absent, write `原文未明确` or mark the section as `待补充来源`.

Use concise Chinese by default unless the user asks for another language. Keep paragraphs short, prefer tables and visual structure, and define technical terms the first time they appear.

Optimize for four reader outcomes:

1. Align the user's reading goal and desired understanding depth.
2. Align the explanation with the user's thinking style.
3. Supply only the prerequisite knowledge needed to understand the paper.
4. Earn trust through evidence, uncertainty labels, and literature positioning.

## Workflow

1. Confirm the paper source.
   - Use the provided PDF, text, DOI, arXiv link, URL, or local file.
   - If the source is missing, ask for the paper or a link before generating the webpage.
   - If the source is too long to inspect at once, extract title, abstract, introduction, method, experiments/results, limitations, and conclusion first.

2. Align with the reader before deep extraction.
   - If the user's purpose, depth, or background is unclear, ask at most three short questions before generating the webpage:
     1. 读这篇论文是为了快速了解、复现实现、写综述、找创新点，还是做课题延伸？
     2. 你希望解释到入门直觉、研究生精读、实现复现，还是审稿级批判？
     3. 你更习惯从问题链、方法流程、实验指标、代码实现，还是文献脉络理解？
   - If the user does not answer, infer a reasonable default and state it in the webpage as `默认读者画像`.
   - Use the user's answer to choose depth, analogies, page emphasis, and section order.

3. Build a paper evidence map.
   - Capture title, authors, venue/year if available.
   - Extract the research problem, motivation, contribution, method, experimental setup, key results, limitations, and reusable research ideas.
   - Preserve numbers exactly as stated in the paper.
   - Keep a small notes list mapping each major claim to the paper section or page when available.
   - Extract prerequisite concepts that block understanding and explain them in one-line primers.
   - Extract related work and references that position the paper. Use paper-internal citations by default; browse only when the user asks for a broader or latest literature map.

4. Build an explanation strategy.
   - Choose one thinking lens: problem-chain, mechanism-first, experiment-first, implementation-first, or literature-map-first.
   - Use knowledge analogies for difficult concepts. Label each analogy as an analogy and state its boundary when the mapping could mislead.
   - Select multiple presentation forms as needed: comparison table, method pipeline, concept map, metric cards, claim-evidence matrix, literature relation map, timeline, or decision tree.
   - Separate paper claims from explainer interpretation.

5. Load the webpage blueprint.
   - Read `references/web-output-blueprint.md` before creating the final webpage.
   - Follow its required sections, layout rules, visual treatment, and verification checklist.

6. Generate the webpage.
   - Create a self-contained HTML file unless the current project already has a web framework.
   - Use native HTML, CSS, and lightweight JavaScript only when needed for navigation or tabs.
   - Use diagrams, tables, callouts, and section anchors to reduce reading effort.
   - Make the first screen useful immediately: show the paper title, one-sentence conclusion, reader alignment panel, contribution tags, and a compact navigation rail.

7. Verify before delivery.
   - Check that every required section exists.
   - Check that all quantified claims come from the paper.
   - Check that the page includes reader alignment, prerequisite knowledge, at least one analogy for a hard concept, evidence/trust notes, and literature positioning.
   - Open or render the HTML when browser tools are available; fix overlap, unreadable text, broken anchors, and mobile layout issues.
   - Provide the final file path or local URL to the user.

## Required Webpage Sections

Include these eight sections in the webpage:

1. 一句话结论
2. 背景与研究动机
3. 核心创新点
4. 方法或模型框架
5. 实验设置与核心变量
6. 关键实验结论
7. 局限与未来方向
8. 精读复盘与可迁移启发

Also include these cross-cutting elements:

- 读者对齐: goal, depth, thinking lens, assumed background.
- 必要知识点: short primers for concepts needed to read the paper.
- 信任证据: claim-evidence mapping, source section/page, uncertainty markers.
- 文献关联: related work cluster, predecessor gap, and what this paper changes.

## Interaction Rules

Start with a complete first version. If the user asks for refinement, update only the requested section unless a dependency requires a broader change.

Ask proactively when alignment information is missing, but keep the question set small. Do not ask for preferences that can be inferred from the task or source.

After five refinement rounds on the same paper, switch to focused mode: identify the one unresolved question, update the smallest relevant webpage area, and stop expanding scope.

## Troubleshooting

- Missing source: ask for the paper, DOI, URL, or pasted text.
- Scanned PDF or unreadable file: attempt OCR only if available; otherwise ask for selectable text.
- Weak evidence: label the affected claim as uncertain instead of smoothing over it.
- No experiments in the paper: replace experiment sections with evaluation method, evidence type, or argument structure.
- Webpage cannot be rendered locally: still deliver the HTML file and report that visual verification could not be completed.

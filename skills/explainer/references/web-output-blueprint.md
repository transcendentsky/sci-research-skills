# Web Output Blueprint

Use this blueprint when building the final paper explainer webpage.

## Output Format

- Prefer one self-contained `paper-explainer.html` file with inline CSS.
- Use a framework only if the surrounding project already uses one.
- Do not create a marketing landing page. The first viewport is the explainer itself.
- Do not depend on remote fonts, remote scripts, or CDN assets unless the user explicitly allows network-dependent output.
- Use semantic HTML: `header`, `nav`, `main`, `section`, `table`, `figure`, and `footer`.

## Page Structure

1. Header
   - Paper title.
   - Authors, venue, year, DOI/arXiv/link when available.
   - One-sentence conclusion.
   - Three to five tags: task, method type, dataset/domain, main result, limitation.
   - Reader alignment strip: `阅读目标`, `理解深度`, `思维镜头`, `默认背景`.

2. Navigation
   - Sticky or compact anchor navigation for the eight required sections.
   - Use short labels, not long explanations.

3. Alignment and Trust Blocks
   - Add a compact `读者对齐` block near the top. Show the goal, depth, thinking style, and assumptions used.
   - Add a `必要知识点` block before method details. Include only prerequisite concepts needed for this paper.
   - Add a `信任证据` block or per-section evidence notes. Separate paper claims from interpretation.
   - Add a `文献关联` block. Show predecessor work, the gap this paper targets, and how the paper differs.

4. Eight Content Sections
   - 一句话结论: one direct sentence plus a two-line value summary.
   - 背景与研究动机: problem, gap, why this paper matters.
   - 核心创新点: comparison table with `过往做法`, `过去做法的问题`, `本文做法`, `核心收益`, `具体指标提升`.
   - 方法或模型框架: visual pipeline or layered diagram using HTML/CSS boxes, arrows, or simple SVG.
   - 实验设置与核心变量: datasets, baselines, metrics, tasks, variables.
   - 关键实验结论: quantified findings table with evidence location when available.
   - 局限与未来方向: stated limitations, boundary conditions, next-step research paths.
   - 精读复盘与可迁移启发: reusable ideas, transferable scenarios, follow-up questions.

5. Evidence Footer
   - Include a compact source note listing paper sections/pages used.
   - State any missing or uncertain source areas.
   - List literature links drawn from the paper's references or related work section.

## Content Rules

- Keep each content block scannable: short sentence, table row, or diagram node.
- Define specialized terms on first use in no more than 20 Chinese characters when possible.
- Keep formulas optional. If formula details matter, pair them with a plain-language explanation.
- Preserve numerical values exactly. Do not round or normalize unless the paper already does.
- Use `原文未明确` for absent details.
- Separate paper claims from the explainer's interpretation.
- Use proactive questions only before generation or in a small `待确认` block. Do not interrupt the page with repeated questions.
- Use analogies for hard concepts, but label them as `类比` and add one short `边界` note when the analogy is incomplete.
- Use literature links from the paper first. Browse for broader or newer literature only when the user requests it.
- Use uncertainty labels: `原文明确`, `原文推断`, `解释者判断`, `待补充来源`.

## Visual Rules

- Use a restrained, research-tool feel: high contrast, compact spacing, clear hierarchy.
- Avoid oversized hero copy, decorative background blobs, nested cards, and single-hue palettes.
- Use tables for comparisons and results.
- Use diagrams for method flow, model architecture, and causal logic.
- Use concept maps for prerequisite knowledge and literature relationships when helpful.
- Use metric cards for headline findings and evidence matrices for trust-building claims.
- Ensure mobile layout stacks cleanly and text never overlaps.
- Prefer browser-native icons, text labels, or simple CSS shapes; avoid decorative SVG illustrations.

## Verification Checklist

- The page opens without build steps when self-contained HTML is used.
- All eight sections are present and reachable from navigation.
- The first viewport reveals the title, one-sentence conclusion, and a hint of the analysis below.
- Tables fit on mobile or become horizontally scrollable.
- Method visualization is understandable without reading a long paragraph.
- Every major quantitative claim is traceable to the source paper.
- Missing details are explicitly marked rather than guessed.
- Reader alignment appears near the top and matches the user's request or stated assumptions.
- Prerequisite knowledge is concise and directly needed for the paper.
- At least one hard idea has a useful analogy with a boundary note.
- Literature positioning is present and drawn from source evidence unless broader browsing was requested.
- Trust cues are visible: evidence locations, uncertainty labels, and paper-claim versus interpretation separation.

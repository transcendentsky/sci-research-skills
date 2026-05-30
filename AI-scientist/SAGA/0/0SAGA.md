This report provides a detailed analysis of the research paper titled "Accelerating Scientific Discovery with Autonomous Goal-evolving Agents."

---

### 1. Authors and Institution(s)

The research was conducted by a multi-institutional team:

*   **Yuanqi Du:** Cornell University, Ithaca, NY, USA
*   **Botao Yu:** The Ohio State University, Columbus, OH, USA
*   **Tianyu Liu:** Yale University, New Haven, CT, USA
*   **Tony Shen:** Simon Fraser University, Burnaby, BC, Canada
*   **Junwu Chen:** École Polytechnique Fédérale de Lausanne, Lausanne, Switzerland
*   **Jan G. Rittig:** École Polytechnique Fédérale de Lausanne, Lausanne, Switzerland
*   **Kunyang Sun:** University of California Berkeley, Berkeley, CA, USA
*   **Yikun Zhang:** Northeastern University, Boston, MA, USA; Broad Institute of MIT and Harvard, Cambridge, MA, USA
*   **Aarti Krishnan:** Broad Institute of MIT and Harvard, Cambridge, MA, USA; Massachusetts Institute of Technology, Cambridge, MA, USA; Wyss Institute for Biologically Inspired Engineering, Harvard University, Boston, MA, USA; Whitehead Institute for Biomedical Research, Cambridge, MA, USA
*   **Yu Zhang:** Broad Institute of MIT and Harvard, Cambridge, MA, USA; Massachusetts Institute of Technology, Cambridge, MA, USA; Wyss Institute for Biologically Inspired Engineering, Harvard University, Boston, MA, USA
*   **Daniel Rosen:** Broad Institute of MIT and Harvard, Cambridge, MA, USA; Brigham and Women’s Hospital and Dana-Farber Cancer Institute, Boston, MA, USA
*   **Rosali Pirone:** Broad Institute of MIT and Harvard, Cambridge, MA, USA
*   **Zhangde Song:** Deep Principle, Hangzhou, Zhejiang, China
*   **Bo Zhou:** University of Illinois Chicago, Chicago, IL, USA
*   **Yingze Wang:** University of California Berkeley, Berkeley, CA, USA
*   **Cassandra Masschelein:** École Polytechnique Fédérale de Lausanne, Lausanne, Switzerland
*   **Haorui Wang:** Georgia Institute of Technology, Atlanta, GA, USA
*   **Haojun Jia:** Deep Principle, Hangzhou, Zhejiang, China
*   **Chao Zhang:** Georgia Institute of Technology, Atlanta, GA, USA
*   **Hongyu Zhao:** Yale University, New Haven, CT, USA
*   **Martin Ester:** Simon Fraser University, Burnaby, BC, Canada
*   **Nir Hacohen:** Broad Institute of MIT and Harvard, Cambridge, MA, USA; Massachusetts General Hospital, Krantz Family Center for Cancer Research, Boston, MA, USA
*   **Teresa Head-Gordon:** University of California Berkeley, Berkeley, CA, USA
*   **Carla P. Gomes:** Cornell University, Ithaca, NY, USA
*   **Huan Sun:** The Ohio State University, Columbus, OH, USA
*   **Chenru Duan:** Deep Principle, Hangzhou, Zhejiang, China
*   **Philippe Schwaller:** École Polytechnique Fédérale de Lausanne, Lausanne, Switzerland
*   **Wengong Jin:** Northeastern University, Boston, MA, USA; Broad Institute of MIT and Harvard, Cambridge, MA, USA

Several authors contributed equally, and corresponding authors are affiliated with Cornell University, UC Berkeley, The Ohio State University, Deep Principle, EPFL, and Northeastern University/Broad Institute.

### 2. How This Work Fits into the Broader Research Landscape

Scientific discovery has historically relied on human-driven cycles of hypothesis, experimentation, and observation. However, the increasing scale of hypothesis spaces and the high costs of experimental validation present bottlenecks. Recent advancements in Artificial Intelligence (AI) agents, particularly those based on Large Language Models (LLMs), have begun to address these challenges. Existing AI agents have primarily focused on two areas:
1.  **Pipeline automation:** Streamlining specialized data analysis workflows to reduce manual effort.
2.  **AI Scientist agents:** Autonomously generating and evaluating novel hypotheses through integrated literature search, data analysis, and scientific writing.

This work positions itself within the more ambitious goal of building agents capable of discovering new hypotheses for complex scientific design challenges, such as the development of therapeutic molecules or functional materials. Prior approaches to these design problems have largely focused on developing optimization models that maximize a *manually defined set of quantitative objectives*. These methods, including traditional generative models and LLM-based approaches, have shown effectiveness in optimizing against fixed objectives across various domains.

The critical gap addressed by this research is the assumption that the "right set of objectives is known upfront." In practice, determining appropriate objectives is an iterative process, requiring scientists to constantly refine goals based on emergent results, domain knowledge, and practical constraints. When objectives are fixed and imperfect, optimization algorithms can exploit the discrepancies between models and reality, leading to computationally high-scoring but practically undesirable solutions. The combinatorial vastness of the objective space further complicates manual specification. Therefore, while existing optimization models are efficient at low-level optimization, the high-level objective search process remains a bottleneck, relying on manual trial-and-error. This paper introduces a framework designed to automate this high-level, iterative objective evolution process, thereby extending the capabilities of scientific discovery agents beyond mere optimization of predefined metrics.

### 3. Key Objectives and Motivation

The central objective of this research is to introduce the Scientific Autonomous Goal-evolving Agent (SAGA), a framework designed to automate the iterative process of defining and refining objective functions in scientific discovery. The primary motivation stems from the limitations of current AI-driven scientific discovery agents, which largely operate by optimizing against predefined, fixed quantitative objectives.

Specific motivations and objectives include:

*   **Addressing Imperfect Proxies:** For many grand challenges in science, the quantitative objective functions initially specified by scientists are often imperfect proxies for the true underlying goals. These proxies can lead optimization agents to exploit model inaccuracies, generating solutions that score well computationally but are undesirable in real-world applications (e.g., a molecule predicted to be highly effective but impossible to synthesize or highly toxic). SAGA aims to move beyond these fixed, imperfect proxies.
*   **Automating Objective Function Design:** The paper identifies the automation of objective function design as a crucial, yet unmet, need for scientific discovery agents. Just as scientific discovery involves iterative hypothesis generation and testing, the process of defining relevant objectives itself requires iterative refinement. Manual tweaking of objectives is laborious and inefficient given the large, combinatorial search space of objectives and their relative weights.
*   **Enabling Systematic Exploration of Objectives:** SAGA is designed to allow for systematic exploration of the space of objectives and their trade-offs, rather than treating them as static inputs. This dynamic adaptation is critical in experimental disciplines where computational predictions do not always correlate well with experimental success.
*   **Improving Effectiveness of Discovery Agents:** By making objective formulation a dynamic and autonomous process, the research aims to substantially improve the overall effectiveness of scientific discovery agents, enabling them to navigate complex design spaces more efficiently and produce more practically viable discoveries.
*   **Mimicking Human Scientific Workflow:** The framework is motivated by the observation that human scientists continuously tweak objectives based on intermediate results, domain knowledge, and practical constraints that emerge during exploration. SAGA seeks to formalize and automate this iterative process, offering a more aligned approach to scientific discovery.

In essence, the core objective is to shift the paradigm of AI-assisted scientific discovery from optimizing *fixed goals* to dynamically *evolving goals*, thereby addressing the inherent incompleteness of initial problem formulations in complex scientific endeavors.

### 4. Methodology and Approach

The Scientific Autonomous Goal-evolving Agent (SAGA) framework employs a bi-level architecture designed to automate objective evolution in scientific discovery. This architecture consists of an outer loop, which manages objective evolution, and an inner loop, which performs solution optimization under the current objectives.

**Bi-Level Architecture:**

1.  **Outer Loop (Objective Evolution):** This loop is orchestrated by four interconnected agentic modules:
    *   **Planner:** This agent receives a high-level scientific goal (in natural language), optional context information, and an analysis report from the previous iteration. Its function is to decompose the goal into concrete, measurable objectives. It identifies discrepancies between the current state and desired outcomes, proposing new objectives with descriptions, optimization directions (maximize/minimize), and optional weights.
    *   **Implementer:** This agent takes the proposed objectives from the Planner and converts them into executable scoring functions. It first attempts to match objectives with existing scoring functions (either user-provided or from previous iterations). If no match is found, it autonomously researches relevant computational methods, synthesizes Python code, and validates the implementation. All scoring functions are deployed in isolated Docker containers using a Model Context Protocol (MCP) for reproducibility and safe execution. If an objective is deemed non-computable, the Planner is notified for revision.
    *   **Optimizer:** This module constitutes the inner optimization loop. It receives the current population of candidate hypotheses and the set of objectives with their callable scoring functions. Its role is to generate improved candidates by iteratively generating and assessing them to maximize the specified objective scores. SAGA is flexible, accommodating diverse optimization strategies (e.g., prompt-based LLMs, genetic algorithms, reinforcement learning agents). The default is an LLM-based evolutionary algorithm, involving candidate generation (LLM proposes new candidates based on current top performers) and candidate scoring (evaluating all candidates against objectives and selecting top performers for the next generation).
    *   **Analyzer:** This agent evaluates the optimization status and synthesizes actionable insights. It tracks objective scores across iterations, computes statistical metrics (mean, variance, improvement rates), and identifies trends (convergence, stagnation, conflicts). It also conducts in-depth analysis of specific candidates by writing and executing Python code or utilizing domain-specific tools (from ToolUniverse) to examine structural or property-level characteristics. The Analyzer then generates a structured report, summarizing progress, highlighting issues, providing recommendations for future optimization, and making a termination decision (continue or stop).

2.  **Inner Loop (Solution Optimization):** This loop is embedded within the Optimizer module. It continuously refines candidate hypotheses against the current set of objectives until convergence criteria are met or generation limits are reached.

**Autonomy Levels:** SAGA offers three modes of human-agent interaction, allowing for varied levels of human involvement:
*   **Co-pilot mode:** Scientists collaborate directly with both the Planner and Analyzer, reviewing and revising proposed objectives and analysis reports. The Implementer and Optimizer operate autonomously.
*   **Semi-pilot mode:** Human intervention is limited to providing feedback to the Analyzer, guiding the Planner's subsequent objective proposals. The Planner, Implementer, and Optimizer function autonomously in their execution.
*   **Autopilot mode:** All four modules operate fully autonomously without human intervention, planning objectives, implementing scoring functions, optimizing candidates, and analyzing results independently.

**Workflow:** The overall workflow begins with a natural language goal, optional context, initial objectives, and candidates. It proceeds iteratively through the Planning, Implementation, Optimization, and Analysis phases. Upon termination, a separate Selector agent systematically evaluates all candidates generated throughout the process, selecting final solutions that best satisfy the discovery goal based on multi-criteria assessment. LLMs (e.g., gpt-5, Claude Code agent) are utilized across modules for reasoning, code generation, and analysis.

**Task Configurations:** The framework was applied to five distinct scientific domains: antibiotic design, nanobody design, functional DNA sequence design, inorganic materials design, and chemical process design. For each task, domain-specific initial objectives, evaluation metrics, and optimization strategies (often LLM-based evolutionary algorithms or RL agents) were configured, while maintaining the core SAGA framework. Experimental validation in antibiotic and nanobody design involved wet-lab testing of selected candidates.

### 5. Main Findings and Results

SAGA was demonstrated across a range of scientific design applications, exhibiting the utility of dynamic objective evolution.

**5.1. Antibiotic Design:**
*   SAGA produced candidates with a balanced distribution of antibacterial activity, safety, novelty, drug-likeness, and synthesizability scores. This performance surpassed molecular language models (e.g., TextGrad, MolT5, NatureLM) and a standalone optimizer (SAGA-Opt), which often over-optimized for activity at the expense of chemical integrity.
*   The system demonstrated the ability to dynamically adjust objectives to address failure modes. For instance, in autopilot mode, SAGA identified a negative correlation between predicted potency and drug-likeness, as well as the prevalence of metabolically labile groups (e.g., primary amines, morpholines) in top candidates. It then autonomously introduced and implemented custom drug-likeness and metabolic stability scoring functions.
*   Experimental validation identified a structurally novel compound (compound 8) with antibacterial activity against *E. coli* at 16μg/mL (with PMB) and no cytotoxicity in human HEK293 and HepG2 cell lines at its minimal inhibitory concentration. This compound had a Tanimoto similarity of 0.28 to known antibiotics, indicating novelty.

**5.2. Nanobody Design:**
*   SAGA achieved strong multi-objective optimization performance in designing PD-L1 binders, matching or exceeding the performance of state-of-the-art methods like BoltzGen and Germinal across metrics such as binding confidence, stability, physics-based interactions, and developability. This was achieved with a significantly lower computational cost (2-5 times fewer oracle calls).
*   The framework effectively diagnosed and proposed new objectives. In semi-pilot mode, human feedback prompted SAGA to address low CDR3 pLDDT scores by proposing increased pLDDT weighting and encouraging alpha-helical structures within CDR3 loops.
*   Experimental validation via biolayer interferometry (BLI) confirmed three de novo PD-L1 binders, with dissociation constants (K_D) as low as 300 nM. These binders exhibited high novelty, with CDR3 sequences sharing less than 20% similarity to existing databases. The composite scoring function autonomously evolved by SAGA significantly distinguished binders from non-binders (p=0.03), outperforming individual in silico metrics alone.

**5.3. Functional DNA Sequence Design:**
*   SAGA discovered biologically plausible and cell-type-specific enhancer sequences for the HepG2 cell line, demonstrating improvements of 19.2-176.2% over baselines in metrics such as MPRA specificity, motif enrichment, and sequence stability.
*   The system proposed relevant objectives, including "hepatocyte_motif_enrichment" and "dna_gc_penalty," to enhance HepG2-specific motifs and ensure appropriate GC content. It also proposed penalizing expression levels in non-target cell lines.
*   Designed enhancers were validated to occupy distinct distributional regimes, reflecting systematic exploration. They recapitulated liver-specific transcription factor motifs and generalized well to independent multimodal regulatory predictions (CAGE-seq, DNase-seq), exhibiting strong HepG2-specific signals.

**5.4. Inorganic Materials Design:**
*   SAGA efficiently designed permanent magnets with low supply chain risk (avoiding rare earth elements) and superhard materials for precision cutting. It achieved a more balanced overall score distribution compared to baselines like TextGrad and SAGA-Opt, which tended to over-optimize single objectives.
*   The system proposed critical property objectives aligned with materials science principles, such as magnetocrystalline anisotropy energy (K_1), Elemental Criticality Index (ECI), Vickers hardness, elastic modulus, Pugh ratio, and energy above hull. These objectives led to novel structures with properties validated by Density Functional Theory (DFT) calculations.
*   Designed superhard materials contained light elements (B, C, N, O) and were often transition metal carbides, nitrides, and borides, consistent with experimental findings for superhard materials.

**5.5. Chemical Process Design:**
*   SAGA facilitated the design of practically relevant chemical separation process flowsheets. Starting with product purity as the main objective, SAGA refined objectives to include capital costs and material flow intensity, leading to processes with increased scores in these areas while maintaining high purity.
*   The system identified and implemented early-stage chemical process design objectives such as process complexity and component recovery, addressing issues like excessively complex flowsheets identified in baseline RL agent designs.
*   SAGA effectively utilized text representations of chemical processes to analyze designs and propose new objectives, demonstrating its capability to capture complex process context.

Across all tasks, SAGA's dynamic objective evolution, particularly in autopilot mode, contributed to generating novel and practically viable solutions, often outperforming methods with fixed objectives or exhibiting higher computational efficiency.

### 6. Significance and Potential Impact

The significance of SAGA lies in its introduction of a novel paradigm for accelerating scientific discovery by automating the critical, high-level process of objective evolution. This approach addresses a fundamental limitation in current AI-driven scientific research, where discovery is often bottlenecked not just by the vastness of hypothesis spaces, but by the "creativity" and iterative refinement required to define appropriate objectives.

**Key Contributions and Impact:**

*   **Adaptive Objective Design:** SAGA's primary impact is demonstrating that dynamically evolving objectives based on observed failure modes is a key driver for achieving novel discoveries with practical viability across diverse scientific domains. This moves beyond the limitations of fixed, incomplete, or easily "reward-hacked" surrogate objectives.
*   **Validation through Diverse Applications:** The successful application of SAGA to antibiotic design, nanobody design, functional DNA sequence design, inorganic materials design, and chemical process optimization highlights its generalizability and broad applicability. The experimental validation in antibiotic and nanobody design provides empirical evidence for the framework's ability to yield tangible scientific outputs.
*   **Alignment with Scientific Practice:** SAGA's bi-level architecture, particularly its multi-level autonomy (co-pilot, semi-pilot, autopilot modes), mirrors the iterative nature of human scientific discovery. This allows scientists to interpret intermediate results, revise objectives, and inject domain expertise or practical constraints when necessary, while leveraging automation for efficiency. This interpretability and controllability enhance flexibility and efficiency in research workflows.
*   **Enhanced Discovery Effectiveness:** By enabling the system to learn and adapt its goals, SAGA can guide the optimization process toward solutions that are not only computationally favorable but also align with real-world requirements (e.g., ensuring drug-like properties in antibiotics, structural stability in nanobodies, or low supply chain risk in materials).
*   **Foundation for Automated AI Scientists:** SAGA instantiates a new direction for automated AI scientists. By decoupling the "thinking fast" (inner loop optimization) from "thinking slow" (outer loop objective evolution), it offers a more nuanced approach to complex problem-solving, mimicking human cognitive processes. The autopilot mode's ability to autonomously formulate and implement relevant objectives further pushes the boundaries of automated scientific reasoning.

**Limitations and Future Directions:**

*   **Reliance on Verifiable Objectives:** A current limitation is SAGA's reliance on computationally verifiable objectives. For problems where computational validation is insufficient or absent, the framework would need extensions to incorporate feedback directly from human experts or integrate with autonomous lab-in-the-loop systems for physical experimentation.
*   **Predefined Design Spaces:** The current high-level goals often predefine the design space (e.g., small organic molecules, nanobodies). A natural next step involves enabling SAGA to automatically formulate the design space itself from very high-level goals (e.g., "find a drug for a disease"), determining the appropriate modality (small molecule, protein, nucleic acid) autonomously.

In conclusion, SAGA represents a significant advancement by automating objective formulation in scientific discovery. Its ability to dynamically adapt goals can lead to more robust, practical, and novel scientific breakthroughs, paving the way for more comprehensive and autonomous scientific discovery systems.
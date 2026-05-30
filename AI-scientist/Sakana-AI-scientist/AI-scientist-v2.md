根据您提供的代码库上下文，`AI-Scientist-v2` 的工作流程主要分为以下几个核心阶段：

1.  **构思阶段 (Ideation Phase)**：通过 `perform_ideation_temp_free.py` 脚本，利用 LLM 脑暴并生成研究想法，并与 Semantic Scholar 交互以检查新颖性 [1](#0-0) 。
2.  **实验阶段 (Experimentation Phase)**：由 `AgentManager` 协调，将构思转化为可执行代码，并经历四个子阶段：**初步实现**、**基准调优**、**创意研究**和**消融实验** [2](#0-1) 。
3.  **论文撰写阶段 (Paper Writing Phase)**：在实验完成后，系统会自动分析结果并生成论文草稿（PDF） [3](#0-2) 。

---

## 详细工作流程分解

### 1. 研究构思 (Ideation)
在启动实验之前，您需要先运行 `ai_scientist/perform_ideation_temp_free.py`。该阶段会：
*   接收一个主题描述 Markdown 文件 [4](#0-3) 。
*   生成包含假设、实验设计和相关工作的 `ideas.json` 文件 [5](#0-4) 。

### 2. 实验执行 (Experimentation)
这是系统的核心，由 `AgentManager` 类管理 [6](#0-5) 。它将实验分为四个主要阶段：

| 阶段编号 | 阶段名称 (`main_stage_dict`) | 核心目标 |
| :--- | :--- | :--- |
| 1 | `initial_implementation` | 实现基础功能，确保代码在简单数据集上能跑通 [7](#0-6) 。 |
| 2 | `baseline_tuning` | 优化超参数（如学习率、Epoch 等），但不改变模型架构 [8](#0-7) 。 |
| 3 | `creative_research` | 探索新颖的改进方案，发挥创造力进行站外思考 [9](#0-8) 。 |
| 4 | `ablation_studies` | 进行系统性的组件分析，验证各部分的贡献 [10](#0-9) 。 |

### 3. 树搜索与迭代 (BFTS)
在每个阶段内部，系统使用 **最佳优先树搜索 (Best-First Tree Search, BFTS)** 算法：
*   **ParallelAgent**：并行运行多个实验节点 [11](#0-10) 。
*   **Interpreter**：在沙盒环境中执行生成的 `runfile.py` [12](#0-11) 。
*   **反馈循环**：利用 VLM (视觉语言模型) 分析实验图表，并根据反馈进行代码调试或改进 [13](#0-12) 。

### 4. 产出与可视化
*   **日志与检查点**：每个阶段完成后会保存 `checkpoint.pkl` [14](#0-13) 。
*   **可视化**：生成 `unified_tree_viz.html` 供人类查看搜索树的演进过程 [15](#0-14) 。
*   **最终报告**：实验全部结束后，启动撰写阶段生成 PDF 论文 [16](#0-15) 。

## Notes
*   `AgentManager` 通过 `_check_stage_completion` 函数判断是否满足进入下一阶段的条件 [17](#0-16) 。
*   如果第一阶段在最大迭代次数内未找到可行实现，实验将提前终止 [18](#0-17) 。

Wiki pages you might want to explore:
- [Experimentation Phase (SakanaAI/AI-Scientist-v2)](/wiki/SakanaAI/AI-Scientist-v2#3)
- [Glossary (SakanaAI/AI-Scientist-v2)](/wiki/SakanaAI/AI-Scientist-v2#9)

### Citations

**File:** README.md (L97-117)
```markdown
## Generate Research Ideas

Before running the full AI Scientist-v2 experiment pipeline, you first use the `ai_scientist/perform_ideation_temp_free.py` script to generate potential research ideas. This script uses an LLM to brainstorm and refine ideas based on a high-level topic description you provide, interacting with tools like Semantic Scholar to check for novelty.

1.  **Prepare a Topic Description:** Create a Markdown file (e.g., `my_research_topic.md`) describing the research area or theme you want the AI to explore. This file should contain sections like `Title`, `Keywords`, `TL;DR`, and `Abstract` to define the scope of the research. Refer to the example file `ai_scientist/ideas/i_cant_believe_its_not_better.md` for the expected structure and content format. Place your file in a location accessible by the script (e.g., the `ai_scientist/ideas/` directory).

2.  **Run the Ideation Script:** Execute the script from the main project directory, pointing it to your topic description file and specifying the desired LLM.

    ```bash
    python ai_scientist/perform_ideation_temp_free.py \
     --workshop-file "ai_scientist/ideas/my_research_topic.md" \
     --model gpt-4o-2024-05-13 \
     --max-num-generations 20 \
     --num-reflections 5
    ```
    *   `--workshop-file`: Path to your topic description Markdown file.
    *   `--model`: The LLM to use for generating ideas (ensure you have the corresponding API key set).
    *   `--max-num-generations`: How many distinct research ideas to attempt generating.
    *   `--num-reflections`: How many refinement steps the LLM should perform for each idea.

3.  **Output:** The script will generate a JSON file named after your input Markdown file (e.g., `ai_scientist/ideas/my_research_topic.json`). This file will contain a list of structured research ideas, including hypotheses, proposed experiments, and related work analysis.
```

**File:** README.md (L155-155)
```markdown
Once the initial experimental stage is complete, you will find a timestamped log folder inside the `experiments/` directory. Navigate to `experiments/"timestamp_ideaname"/logs/0-run/` within that folder to find the tree visualization file `unified_tree_viz.html`.
```

**File:** README.md (L156-157)
```markdown
After all experiment stages are complete, the writeup stage begins. The writeup stage typically takes about 20 to 30 minutes in total. Once it finishes, you should see `timestamp_ideaname.pdf` in the `timestamp_ideaname` folder.
For this example run, all stages typically finish within several hours.
```

**File:** ai_scientist/treesearch/agent_manager.py (L20-20)
```python

```

**File:** ai_scientist/treesearch/agent_manager.py (L123-124)
```python
class AgentManager:
    def __init__(self, task_desc: str, cfg: Any, workspace_dir: Path):
```

**File:** ai_scientist/treesearch/agent_manager.py (L143-167)
```python
        self.main_stage_dict: Dict[int, str] = {
            1: "initial_implementation",
            2: "baseline_tuning",
            3: "creative_research",
            4: "ablation_studies",
        }
        self.main_stage_goals: Dict[int, str] = {
            1: """
                - Focus on getting basic working implementation
                - Use a simple dataset
                - Aim for basic functional correctness
                - If you are given \"Code To Use\", you can directly use it as a starting point.""",
            2: """
                - Change hyperparameters such as learning rate, number of epochs, batch size, etc. to improve the performance
                - DO NOT change the model architecture from the previous stage
                - Introduce TWO more new datasets from HuggingFace test the model. Try very hard to think what Huggingface datasets can be used here for testing.""",
            3: """
                - Explore novel improvements
                - Come up with experiments to reveal new insights
                - Be creative and think outside the box
                - MAKE SURE you use THREE HuggingFace dataset in total to test your models""",
            4: """
                - Conduct systematic component analysis that reveals the contribution of each part
                - Use the same datasets you used from the previous stage""",
        }
```

**File:** ai_scientist/treesearch/agent_manager.py (L260-269)
```python
            / "checkpoint.pkl"
        )
        checkpoint = {
            "journals": self.journals,
            "stage_history": self.stage_history,
            "task_desc": self.task_desc,
            "cfg": self.cfg,
            "workspace_dir": self.workspace_dir,
            "current_stage": self.current_stage,
        }
```

**File:** ai_scientist/treesearch/agent_manager.py (L351-361)
```python
        vlm_feedback = self._parse_vlm_feedback(best_node)
        eval_prompt = f"""
        Evaluate if the current sub-stage is complete based on the following evidence:
        1. Figure Analysis:
        {vlm_feedback}

        Requirements for completion:
        - {current_substage.goals}

        Provide a detailed evaluation of completion status.
        """
```

**File:** ai_scientist/treesearch/agent_manager.py (L410-412)
```python
    def _check_stage_completion(self, stage: Stage) -> bool:
        """Check if current stage is complete based on criteria"""
        journal = self.journals[stage.name]
```

**File:** ai_scientist/treesearch/agent_manager.py (L419-429)
```python
            if stage.stage_number == 1:
                # For initial stage, if it didn't even find a working implementation until max iterations,
                # end gracefully and stop the experiment.
                logger.error(
                    f"Initial stage {stage.name} did not find a working implementation after {stage.max_iterations} iterations. Consider increasing the max iterations or reducing the complexity of the research idea."
                )
                print(
                    f"[red]Experiment ended: Could not find working implementation in initial stage after {stage.max_iterations} iterations[/red]"
                )
                self.current_stage = None  # This will cause the run loop to exit
                return True, "Failed to find working implementation"
```

**File:** ai_scientist/treesearch/parallel_agent.py (L37-38)
```python
        logger.error(f"Cannot pickle {name}: {str(e)}")
        return False
```

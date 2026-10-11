# 我的 AI Agent 深度作品集 · 5 个项目全解析

> **用途**：面试时按本页逐项口述；附复现命令；每项都标注「面试问 A，我答 B」。
> **观测/整理日期**：2026-10-11。
> **读者**：面试官（技术面 / 主管面 / HR 面）与我自己。
> **关联**：本文只讲**我实际做过并留下证据的 5 个仓**；目标项目（打算做的）见 [../jobs/AI-Agent求职作品集项目Top100.md](../jobs/AI-Agent求职作品集项目Top100.md) 与本文第 6 节。

---

## 我的能力画像（先看这段）

**⚠️ 开篇先校准（详见 [00-真实项目状态盘点.md](00-真实项目状态盘点.md)）**：
岗位画像写的是「微调小模型 → 设计 agentic 评测 → 跑实验 → 统计检验 → 写可复现论文」全链路。
**我真实覆盖的只是其中前三段**，且每段都有硬限制：
- 微调：单卡 QLoRA，4B 规模，`token acc 84.1%` 是真的，但**规模小、无分布式**
- agentic 评测：**抽取式三分类**，不是 SWE-bench 那类 execution-based；`task_success 62.5%` 只在 n=8 上
- 统计 / 论文：是 pilot 阶段，H1 未达 McNemar 门槛，decision 仅「PROVEN候选」，无投稿成功记录

本篇讲第一个环节。**下面每个数字都从盘上 JSON 读出，不是我记得的。**

```
数据构建(2160条SFT) → QLoRA微调(Qwen3-4B, token acc 84.1%) → agentic eval(task_success 5/8)
                                            ↓
                          评测方法论(1062 case 翻转率 8.66%) + 统计检验(McNemar/CLES/Holm)
                                            ↓
                                    写作与自审(可复跑)
```

**三个与「只会调 prompt 的人」的差别**：① 拿得出小模型微调的 loss 曲线与 eval 数字；② 讨论评测时谈的是翻转率、achieved power、CLES，而不是「感觉更准了」；③ 论文级证据链（哈希 + 复算标记）。

---

## 0. 仓库索引

| 仓 | 一句话 | 最能证明的能力 | 证据文件 | 复现 |
|---|---|---|---|---|
| `paper_agent` | Qwen3-4B QLoRA 全流程 agent | 小模型微调 + agentic 评测 | `outputs/.../trainer_state.json`、`reports/eval_results.json` | `python3 paper_agent/eval/eval_agent.py` |
| `paper_workflow_kb` | 1062 例评测方法论 | 统计思维 + 诚实报告 | `results/merged_1062.json` | 15 stratum 明细可直接读 |
| `paper_joint_mem_forget` | 记忆-协商-成本三联实验 | 假设检验 + 功效分析 | `results/analysis_p3.json` | `recompute` 五项全 True |
| `rag_min_demo` | 零依赖 RAG 基线 | 工程洁癖 + 检索实现 | `recall@3 = 5/5` | `python3 rag_demo.py` |
| `dots-agent` + `mini-agent-runtime-bench` + `enterprise-rag` | 常驻科研 agent 与门禁 | 自审 + 三条做不到 | `MINI_RUNTIME_RULES`、门禁脚本 | `python3 tools/check_gates.py` |

---

## 1. paper_agent — Qwen3-4B QLoRA 论文全流程 agent

### 1.1 问题
给定研究问题（如「LLM agent evaluation」），需要自动完成：检索最新 arXiv → 融合排序 → 抽取 GAP 与基线 → 生成结构化草稿。全流程用 4B 小模型驱动，验证**小模型能否支撑资深研究工作流**。

### 1.2 方案
- **数据**：基座语料 peS2o 541,745 篇；SFT 2,160 条 train / 240 条 val。
- **微调**：Qwen3-4B + QLoRA（`bnb_4bit_NF4`，lora_r=32 / α=16 / dropout 0.05），对 7 个模块插 adapter（q/k/v/o/gate/up/down_proj），seq_len 1024，per_device_bs 1 + grad_accum 16，lr 2e-4 cosine，warmup_ratio 0.03，epochs 2，seed 42。
- **流程**：`build_sft.py` → 训练 → `fuse.py`（检索融合）→ `eval_agent.py`（agentic 评测）→ `infer_agent.py`。
- **检索融合**：多路召回 + RRF 融合（见 `rag_min_demo` 同源思路）。

### 1.3 数字（均出自落盘 JSON，非口述）
| 指标 | 值 | 出处 |
|---|---|---|
| 末步 step | 270 | `outputs/tmlr-qwen3-4b-p1/checkpoint-270/trainer_state.json` |
| eval_loss | 1.0187 | 同上 |
| **eval_mean_token_accuracy** | **0.84115**（83,432 / 99,383 token 级） | 同上 |
| eval_entropy | 0.4124 | 同上 |
| eval_num_tokens | 454,776 | 同上 |
| task_success | 0.625（n=8，即 5/8） | `reports/eval_results.json` |
| grounded_rate | 0.875（n=8，即 7/8） | `reports/eval_results.json` |
| SFT / val | 2,160 / 240 | `README.md` |

⚠️ **我自己写在 `eval_results.json` 里的诚实上限**：`"Holm校正待多配置时启用, bootstrap CI待n>=20"` —— 这句话的意思：n=8 只够描述现状，不够做推断。**面试时我主动说这句，不等对方问。**

### 1.4 踩过的坑
- QLoRA 在 4B 上 `fallback_seq_len 2048` 触发了 OOM，回退 1024 后稳定；说明我把 fallback 路径也实到了配置里，而不是让它崩。
- token 级准确率 84% 看着高，但 task_success 只有 62.5%——**这是「局部对、全局错」的典型暴露**：每个 token 预测准，不等于整段抽取任务成功。这个 gap 是我后面做方法论评测的直接动因。

### 1.5 面试问答映射
- **Q：为什么 token acc 84% 但 task 只 62.5%？** A：token acc 是逐位置独立指标，对「格式正确但内容错」不敏感；我的任务需要跨句指代消解和 GAP 句式识别，错误会跨步传播。所以我后面转向 outcome 级指标 + str


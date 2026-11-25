# Case Study：enterprise-rag — 三个"看起来该赢"的设计点，实测两个无效

> 写于 2026-11-24 · 目的：把作品集从"证明我会做"升级为"证明我怎么做决策"。
> 全部数字来自落盘产物，逐条给出复现命令。**诚实边界先说**：题集仅 10 题，所有"有效/无效"是描述性观察，不是统计结论。
> 项目源码：`F:\deepseek/enterprise-rag`（commit `e0767e4`，0 未提交，无 remote 未 push）。

---

## 1. 问题（为什么要做）

为企业语料做检索。起点不是"我要做个 RAG"，而是一个更窄的问题：**在中文技术文档这个特定语料上，我凭直觉加的几层"高级"设计，到底有没有真的提升检索质量？** 行业默认值是"混合检索 + 重排 + 语义向量一定比纯 BM25 强"，我想验证这个默认在本场景下是否成立。

## 2. 约束（决定了方案边界）

- **零网络、零 API key**：全程本地语料 + 本地模型，避免把"能调 API"当成能力。
- **语料规模小**：537 个 md/py/json 文件，切 11,994 chunks——不是企业库。
- **题集只有 10 题**：这直接决定了所有结论只能是描述性的，不能下统计显著性判断。
- **依赖**：M1 用 numpy + scipy（CSR 稀疏矩阵）；M2 用本地缓存的 sentence-transformers，全程 `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`。

## 3. 方案与取舍

| 阶段 | 做了什么 | 为什么这么选 |
|---|---|---|
| M1 | char-bigram TF-IDF + BM25 融合 + bigram 覆盖率第三级重排 | 从"混合检索"的常规配方起步，先跑通再逐层消融 |
| M1 消融 | 权重扫描 7 点（w_cos=0→0.6）、rerank ON/OFF | 每个设计点单独开关，看它到底贡献了什么 |
| M2 | 主排序换成真语义向量（MiniLM / bge-small-zh）同题对比 | 正面检验"稀疏融合 vs 真语义"这个默认 |
| M3 | 变异测试（metamorphic） | 检验系统对输入变形是否稳定，而非只报一个幸福路径数字 |

## 4. 结果（数字逐条可复算）

| 观察 | 数字 | 落盘证据 |
|---|---|---|
| 基线 recall@3 / MRR | 5/5、1.000（rag_min_demo 单文件版）；融合版 recall 8/10、MRR 0.55 | `enterprise-rag/hybrid/RESULTS_M1.md` |
| **无效点 1：照搬 w_cos=0.6 帮了倒忙** | 纯 BM25（w_cos=0.0）recall 8/10、**MRR 0.633**，反超 w_cos≥0.4 的 0.55 | `RESULTS_M1.md` 权重扫描表；`results/hybrid_m1.json` |
| **无效点 2：第三级 bigram 重排零贡献** | rerank ON/OFF recall 8/10、MRR 0.55 **完全相同** | `RESULTS_M1.md`；因为 bigram 覆盖率与 cosine 的 char-bigram 论据同源，信息量不独立 |
| **无效点 3：真语义向量没赢** | bge-small-zh recall@3 allow-number、MRR@3 0.450 < 稀疏融合 0.550，且 p50 慢约 3× | `RESULTS_M1.md` M2 段；`results/dense_m2.json` |
| 变异测试 | M3 完成并落盘 | `results/metamorphic_m3.json`、`hybrid/RESULTS_M3_METAMORPHIC.md` |

## 5. 失败与决策（这是本 case study 的核心）

1. **rerank 设计错了**：我用 bigram 覆盖率当第三级信号，但它与 cosine 同源——看似加了一层，实则没有引入新信息。**决策**：删掉这一层，而不是给它调参让它"看起来有用"。
2. **融合权重的方向感错了**：我把 `w_cos=0.6` 当默认，仅仅因为 baseline 用 0.6。7 点扫描后最优是纯 BM25。**决策**：把"照搬默认值"记为反面模式，权重必须由数据定。
3. **语义向量的信仰被数据纠正**：M1 的"下一步"原本是"换更好的重排信号"，M2 正面做了，结果稀疏融合没输。**决策**：保留简单的 char-bigram 稀疏方案，不为"用了 embedding"这个标签付复杂度和 3× 延迟。

关键元决策：**当数据与我的设计直觉冲突时，改设计不改结论**。三条"做不到"如实写进 RESULTS，没有藏在附录或改口径掩盖。

## 6. 边界（面试必须一起说）

- 题集 10 题，"有效/无效"是描述性观察，**不能推广**成"embedding 无用"或"重排无效"——换大数据集 + 50 题以上 + 分层才可能下结论（RESULTS_M1.md 原文自陈）。
- 语料是 537 个小文件的中文技术文档，char-bigram 恰好适配；换英文/长文档/跨语言结论可能反转。
- 不是生产级检索器：无 golden 评测集、无在线 A/B、无召回延迟的规模曲线。
- M1/M2/M3 已 commit 到本地 HEAD，但**无 remote、未 push**。

## 7. 复现（每条数字可当场跑）

```bash
cd /home/liuzewen/F:\\deepseek/enterprise-rag
python3 hybrid/hybrid_rag.py                     # M1：融合检索 + 权重扫描 + rerank ON/OFF
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python3 hybrid/dense_rag.py   # M2：真语义向量同题对比
cat hybrid/RESULTS_M1.md                         # 三个无效点的原始记录
cat results/hybrid_m1.json results/dense_m2.json # 落盘数字
python3 -m pytest tests/ -q                      # 测试
```

## 8. 一句话叙事（面试 30 秒版）

"我在一个小语料 RAG 项目里，凭行业直觉加了混合检索、重排、语义向量三层'高级'设计，然后逐层消融验证——结果三层里两个几乎无效、一个帮了倒忙。我把每条无效设计的证据和决策理由都留档了，得出的方法论是：**默认值不是证据，每个设计点都要单独开关测它的边际贡献；样本量不够时，把'做不出统计结论'本身写成结论。**"

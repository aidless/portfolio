# AI Agent 深度作品集

> **⚠️ 先读这一句**：本作品集只收录我**实际做过并留下机检证据**的开源项目。
> 6 个仓里，**`rag_min_demo` 与 `agent-platform` 是零配置 clone 即可跑通的**；
> `paper_agent` / `paper_workflow_kb` / `paper_joint_mem_forget` 需要数据准备阶段；
> `enterprise-rag` 与 `mini-agent-runtime-bench` 在 2026-10-11 由「规约 + 门禁」
> 推进到「契约可执行 / M1 链路可跑」，并**已全部 commit**（clone 即可复现，但未 push）。
>
> 真实状态逐项实测见 [docs/00-真实项目状态盘点.md](docs/00-真实项目状态盘点.md)。
>
> **整理日期**：2026-10-11 · **核验方式**：所有数字均从本仓落盘 JSON 重新读出
> **许可证**：各仓见自身 LICENSE（三个 `paper_*` 仓**尚无** LICENSE）

---

## 一、能力画像

```
数据构建(2160条SFT) → QLoRA微调(Qwen3-4B, token acc 84.1%) → agentic eval(task_success 5/8)
                                            ↓
                     评测方法论(1062 case 翻转率 8.66%) + 统计检验(McNemar/CLES/Holm)
                                            ↓
                                    写作与自审(可复跑)
```

**与「只会调 prompt 的人」的三个差别**：
1. 拿得出小模型微调的 loss / accuracy 曲线与 agentic 评测数字
2. 讨论评测时谈翻转率、achieved power、CLES，而不是「感觉更准了」
3. 论文级证据链（哈希 + 复算标记）

## 二、项目地图（按真实完成度排序）

| # | 仓 | 文件/commits | 真实完成度 | 最硬的数字 | 对应岗位画像环节 |
|---|---|---|---|---|---|
| 1 | `rag_min_demo` | 139 / 8 | ✅ **零配置可跑**（204行纯标准库） | recall@3 **5/5** · MRR **1.000** | 检索层工程 |
| 2 | `paper_agent` | 174 / 262 | ⚠️ 真训练过，但需先备数据 | token acc **84.115%** · task_success **62.5%**(n=8) | 微调小模型 |
| 3 | `paper_workflow_kb` | 663 / 262 | ⚠️ 分析脚本 + 汇总（非基准库） | flip_rate **8.66%**(n=1062) · `no merged inference` | 设计 agentic 评测 |
| 4 | `paper_joint_mem_forget` | 134 / 262 | ⚠️ 真实数据上 H3 不成立 | **已撤回** pilot 的「成本降 42.6% · p_holm 1.16e-10」：真实数据 N=72 里 `cost_tokens` 216 条有 209 条为 0，H3 判 `inconclusive` 且符号相反（`results/analysis_p3.json`） | 统计检验 |
| 5 | `enterprise-rag` | ~40 / 2 | ✅ **M1–M3 已跑通并 commit**：537 docs→11994 chunks，recall@3 8/10 · MRR 0.55 · p50 3.25ms；**三个设计点实测无效**（真语义向量没赢、bigram 重排零贡献、照搬 w_cos=0.6 更差） | hybrid 检索 + 消融 + 变异测试 | 检索层工程 |
| 6 | `mini-agent-runtime-bench` | ~36 / 6 | ✅ **W2 契约可执行，M3 轨迹落盘并 commit**：reset/step/done 闭环 + 八字段轨迹 + 确定性重放 + 8 条真实轨迹（含 3 条被拒路径）；门禁 A1–A3(8) PASS；R1–R5 PASS；R6/R7 需本地有 `nvidia/cuda:12.6.0-base-ubuntu24.04` 镜像，缺镜像时 SKIP 并打印 pull 命令（不伪装 PASS，也不误报隔离失效） | runtime_loop.py + w2_runs.jsonl + 4 项非空性反证 | 自审流程 |
| 7 | `agent-platform` | 64 文件 / 6 commits | ✅ **十个模块全跑通 + 工程化门禁齐备并 commit**：M1 网关 + M2 可观测 + M3/M3b 上下文压缩与真 LLM 摘要 + M4/M4b 工具沙箱与**真 OS 级隔离** + M5 韧性 + M6 数据管道（含 schema 指纹 v2）+ **M7 端到端工单链路** + M8 成本与规模。**零第三方依赖**；另含 `Makefile`（模块自动发现）+ `.github/workflows/gates.yml` + `tools/` 三个检查脚本 + `docs/engineering.md` | 三条自述边界已填实：OS 隔离 8 条攻击断言全 PASS、真摘要命中 2/2 金标省 68%、v2 指纹抓出 v1 漏报的加索引漂移；M7 端到端 9/10 成功含 1 静默失败分类；M8 索引三档全部 SCAN→USING INDEX（**倍数跑一次一个样，见边界表**） | 平台工程 / 可靠性 |

图例：✅ 能跑 · ⚠️ 需数据准备 · 🔧 规约阶段

**「完成度」不是我打的分，是 `find`/`git log`/脚本实跑的结果**，详见 [docs/00-真实项目状态盘点.md](docs/00-真实项目状态盘点.md) 与 M1–M3 的实测记录（`enterprise-rag/hybrid/RESULTS_*.md`、`mini-agent-runtime-bench/docs/m*.md`）。

> **push 状态（2026-10-11 三轮实测）**：`rag_min_demo` / `enterprise-rag` /
> `mini-agent-runtime-bench` / `portfolio` / `agent-platform` 五个仓**已 commit 到
> HEAD、未提交项为 0**，但均无 remote、**未 push**（push 需另行授权）。
> 三个 `paper_*` 仓无 LICENSE、各有 971 项未提交，不建议 push。见
> [docs/04-可push状态盘点.md](docs/04-可push状态盘点.md)。

## 三、六个「面试直接可讲」的洞见

1. **token 84% ≠ task 62.5%**：token 级指标对「格式对、内容错」不敏感，错误跨步传播 → 我转向 outcome 级指标。
2. **判定标准能让 8.66% 的结论翻转**：跨论文比较前必须先对齐口径；同规则下 `r18` 翻 40%、`math` 翻 0%，说明翻转由输入分布驱动而非噪声。
3. **15 层方差过大时，合并不做推断**：我在 note 里写 `descriptive sums...; no merged inference`，而不是给一个平均值。
4. **N=36 不达 McNemar 先验 N=60，所以 decision 是「PROVEN候选」**：功效缺口写进结果，不藏在附录。
5. **三条「做不到」是能力边界不是失败**：A02B（共享 wiki 审查期 deny）、D8（不改自身策略，安全特性）、A11（后台不读写文件，隔离设计）。
6. **smoke 全绿不等于能用**：`agent-platform` 的 M1 两个 bug（client 指定的 model 被无声丢弃、思考型模型的空回答被记成成功）都只在 `--live` + 真服务下才暴露。`qwen3:8b` 空回答耗时 36.35s 却被记 `status=ok` —— 静默失败比报错危险。

## 四、诚实边界（面试前必读）

| 缺口 | 我的表述 |
|---|---|
| 无 execution-based 评测经验 | 「我的评测全是抽取式，所以下个项目是 mini-swe-agent + SWE-bench」 |
| 无安全/对抗经验 | 「guarded 是我自己的判据，不是 prompt injection 攻击面」 |
| 样本量小（n=8 / n=36） | 「我如实报了功率缺口，但没有大规模真实验」 |
| 数据含合成项 | 「`synthetic=True` 已声明，不算真实外推」 |
| 单卡 4B，无分布式 | 「训练规模偏小，需要多卡经验」 |
| `enterprise-rag` 题集只有 10 题 | 「召回数字是 10 题口径，不敢讲统计显著性；规模证据在 paper_agent 侧」 |
| `agent-platform` 的并发数字是假桩 | 「Q1 上游是 sleep(20ms) 的假桩，量的是网关自身是否成为瓶颈，不含网络往返」 |
| **`agent-platform` 的墙钟计时跑一次一个样** | 「同代码同种子连跑三次，p50=47/45/39ms、p95=56/138/63ms——**所以任何单个延迟数字我都不报**，只报区间」 |
| `agent-platform` 的索引加速倍数会变 | 「合成三档数据，连跑四次 1k 档 3.83→5.41 差近一倍；我要说的是 SCAN→USING INDEX 的查询计划变化，不是那个倍数」 |
| `mini-agent-runtime-bench` 的 8 条轨迹不是 bench | 「测的是运行时自洽性，没有 LLM 被调用，无任务完成率」 |
| `agent-platform` 的沙箱不是 OS 隔离 | 「是进程内白名单 + 参数校验，拦得住调错工具，拦不住进程被攻破」 |
| `agent-platform` 的摘要不是 LLM 摘要 | 「summarize 策略的摘要是确定性首句截断，语义摘要没做」 |
| Top100 是别人的项目 | 「只读过源码 / 打算贡献，绝不说成自己做过」 |

## 五、快速入口

- [00-真实项目状态盘点.md](docs/00-真实项目状态盘点.md) — **先读这篇**，含我上一版的夸大之处与改正
- [AI 求职工具箱](https://wanxiangapp.xyz/career/) — 四个本地规则工具，输入文本不上传；公开看板见 `/career/stats.html`，真实用户数目前接近零
- [07-case-study-enterprise-rag.md](docs/07-case-study-enterprise-rag.md) — **唯一按「问题→约束→取舍→失败→结果→边界」写的完整案例**：三个"该赢"的设计点实测两个无效
- [01-paper-agent-深度解析.md](docs/01-paper-agent-深度解析.md) — QLoRA 完整超参 / token vs task gap / OOM 回退
- [02-方法论与检索-深度解析.md](docs/02-方法论与检索-深度解析.md) — 15 stratum 翻转率表 / 统计四件套 / 零依赖 RAG
- [03-目标项目与面试全景图.md](docs/03-目标项目与面试全景图.md) — 4 个目标项目 / 10 个必问题答 / 三版自我介绍
- [04-可push状态盘点.md](docs/04-可push状态盘点.md) — 6 个仓离「面试官能 clone」还差什么
- [05-面试追问预演.md](docs/05-面试追问预演.md) — agent-platform / enterprise-rag 共 13 个追问，每条只引实测数字；含「绝对不能说的话」8 条
- [../jobs/AI-Agent求职作品集项目Top100.md](../jobs/AI-Agent求职作品集项目Top100.md) — 100 个目标项目（**别人的，非我的**）

⚠️ 01/02/03 三篇是**能力视角**的深度解析，其中部分措辞比 00 号盘点乐观；**凡有冲突，以 `00-真实项目状态盘点.md` 的实测结论为准**。

## 六、复现

```bash
# ✅ 零配置、零依赖、无需联网
cd ../rag_min_demo && python3 rag_demo.py

# ✅ 静态作品集站点（无 CDN / 无 JS 框架 / 无追踪脚本，open 即可）
cd portfolio/site && python3 -m http.server 8000   # 或直接 open index.html

# ✅ M1 hybrid 检索（约 3 分钟，需 numpy/scipy + 姊妹仓语料）
cd ../enterprise-rag && python3 hybrid/hybrid_rag.py

# ✅ 门禁 + 8 条真实轨迹（标准库 + 本机 docker）
cd ../mini-agent-runtime-bench && python3 tools/check_gates.py && python3 tools/w2_runs.py

# ✅ 十个模块（零第三方依赖）。一条命令 + 逐模块手跑两种方式
cd ../agent-platform && make smoke-offline      # CI 同款：10 个里的 9 个（M6 需 docker）
cd ../agent-platform && make deps               # 先看环境缺什么

# 想逐个手跑（结果等价）
cd ../agent-platform
for m in m1 m2 m3 m3b m4 m4b m5 m6 m7 m8; do python3 src/${m}_*.py --smoke; done

# ⚠️ 需先按 README 准备数据（build_sft 等）
python3 paper_agent/eval/eval_agent.py
```

## 七、2026-11 新增三仓（推理服务侧，全部本地实测）

三仓都在同一块卡上量出来的（RTX 3060 Laptop 6GB / vLLM 0.33.0 / Qwen3-4B-AWQ / `--enforce-eager`），
数字都能从仓内落盘 JSON 复算，判据在跑前先锁（预注册）。

| 仓 | 一句话 | 最硬的数字 | 诚实边界 |
|---|---|---|---|
| `ttftkit` | 推理服务的四类验收闸（limits / regressions / invariance / stability） | 采样解码下 **flag=0 分叉 2/40**；开确定性 kernel **0/40（Wilson 上界 0.088）**，代价 **吞吐 −58~−63%、TPOT ≈2.7×** | 单卡单模型族；`n<20` 的 p99 是末位样本主导，只引 p50 |
| `cost-per-correct` | 每单位**正确**花多少钱（不是每 token 多便宜） | 换上任务正确率后，最贵那档反而**每正确便宜 2.70×** | 不测正确率，只消费它；延迟不在这把尺里 |
| `private-llm-playbook` | 私有化上线的 fail-closed 清单（11 步全绿，每步绑实测证据） | 单卡 vLLM：并发 **7.44×**、c=16 **261 tok/s**、电费 **¥0.043/1M** | 消费级卡 + AWQ；DPO 已在 AMD 48GB 跑通（50 步 / train_loss 0.01387），但跨两个 seed 的 40 条评测都只有 **2/4** 判据过，且失败项互换——只有 NLL 稳定更低，生成质量无稳健优劣 |

四个「反直觉但可复算」的结论：

1. **分叉率是分母的性质，不是模型的性质**。同一配置，8 条 query 判 3/8（0.375）、
   单 prompt 8 份拷贝判 2/8、40 条不同 query 判 2/40（0.050）。我按 8 条外推期望 15/40，
   实测 2/40，方向相反——预注册判据没改，把未命中照实登记。
2. **确定性自己买不到正确率**。开 `VLLM_BATCH_INVARIANT=1` 成本涨 2.39×、任务正确率
   一动不动；真正改变每正确成本的是 LoRA 适应能力（0.399254 → 0.147809）。
3. **同一组配置能买到确定性、买不到延迟**。交叉格（flag=1 + LoRA）分歧 0/40 通过，
   同一次 `evaluate()` 的 limits 闸 FAIL：c=4 TTFT p99 4752.3 ms、TPOT p99 259–261 ms。
   两条轴分开承诺，不用一处 PASS 暗示另一处。
4. **同一份判据，8 条全过、40 条 2/4、换 seed 还是 2/4 但失败项互换**。8 条生成样本判 4/4（「DPO 全面优于 SFT」）；扩到 40 条后 evd/d2 翻转成 2/4；再换一个采样 seed，仍是 2/4，但 d2/loop 与上一次的结果相反——连「更少复读」都不稳健。判据表一个字没改，只是分母和抽样变了。**判据闸正确 ≠ 小样本结论可靠**；三次结论逐层被推翻、逐层留档（台账 L-ops-830）。

复现（各仓自述更全）：

```bash
cd ../ttftkit && python3 -m pytest tests/ -q && python3 scripts/red_check.py   # 300 绿 / 变异 65 全红
cd ../cost-per-correct && python3 -m costpercorrect.cli examples.lora-determinism-2026-11-19.json
cd ../private-llm-playbook && PYTHONPATH=src python3 -m privatellm.cli playbooks/single-card-vllm.yaml
```

## 站点项目卡

`site/index.html` 现在挂了 16 张 `class="project"` 卡：除项目表里的 7 个仓，还包括
`eval-gate`、`agent-evalkit`、`ttftkit`、`cost-per-correct`、`private-llm-playbook`
以及 2026-12-04 补上的 `agent-harness`、`token-ruler`、`mini-agent-runtime-bench`。
卡片数字与各仓 README 的实测值一致；`CE-09` 用正则数卡，改卡必过验收。

## 验收题库与复算

`eval/cases.jsonl` 是 30 条可执行验收题，覆盖八个口径：普查文件的**结构/判决/预算**
（`second-half-census-2026-11-10.json` 的候选数、日期、verdict 字符串、evidence 条数、
配额差额、以及一个必需失败的 `KeyError`）、站点的**项目卡与标签**（16 张 project 卡、
7 个筛选按钮、7 种去重标签）、站点的**零依赖承诺**（`<script` 1 处、`<link` 1 处、
外部资源域名 0 次）、样式表的**断点与变量**（5 处 `@media`、15 个 `--var`）、
README 的**边界口径**（12 条缺口、6 条洞见），以及面试预演的**追问条数**（13 条）。

本仓主体是静态站 + 文档 + 一份普查 JSON，不是 Python 包，所以 expr 题的写法是
**真读仓内文件再断言**（`json.loads` / `re.findall`），路径从 `sys.path` 反查仓库根，
不受当前目录影响：

```bash
cd portfolio
python3 eval/run_cases.py            # 30/30 cases passed
python3 eval/run_cases.py --save     # 顺带把结果写进 eval/run-report.json
python3 eval/run_cases.py --selftest # 篡改一条期望值，必须变红（29/30，证明这套题会失败）
python3 eval/check_numbers.py        # README 数字 ↔ 站点/题库事实的同源校验
python3 eval/test_run_cases.py      # runner 自身的单测（19 条，验证判定语义）
```

**数字如何复算**：期望值不是抄文档，是先把文件读出来现算一遍再写进 `expected`。
`eval/run-report.json` 里每条 case 都带 `id` / `axis` / `detail`，把 `detail` 与
`cases.jsonl` 的 `verify` 代码一起看，就能从仓内文件复现该数字（例如 `CE-01` 的
`result = len(d['candidates'])` → `14`）；`--save` 重跑一次即可重建整份报告，不需要手工抄数。
改了站点或改了普查 JSON，对应条目会立刻变红——这是它作为验收题的意义，而不是一份快照。

**失败归因**：`run_cases.py` 不只报通过率，失败时按 `axis` 汇总（例如
`site/zero-dep: 1 条 —— CE-13`），直接指出是哪个口径坏了；`--selftest` 的输出同样带
归因行（`census/schema: 1 条 —— CE-01`），所以「变红」本身也是可定位的。

# 五问：portfolio（2026-12-04）

题面：`.agent-memory/prompts/five-questions.md`（工作区级唯一载体）。本轮**既有改动也有审计**：改动见文末「本轮动过什么」，审计只读。
底物：`git log -1 --oneline` → `f9ee02a fix(runner): doc 题禁止 ../ 读到仓库外`；`git status --porcelain` → 空。

## verifier（全部本轮实跑）

- `python3 scripts/resource-guard.py --check` → `EXIT=1`（warn）。故本轮重活只用亚分钟命令，未起长跑。
- `python3 eval/run_cases.py` → `30/30 cases passed` / `EXIT=0`。
- `python3 eval/run_cases.py --selftest` → `29/30 cases passed` / `失败归因（按 axis）：census/schema: 1 条 —— CE-01` / `SELFTEST_EXIT=0`。
- 干净 clone 复跑：`/tmp/pf-clone2` 上 `acceptance exit=0`、`selftest exit=0`。
- `wc -l` → `eval/run_cases.py 160`（守卫后 164）、`site/index.html 587`、`README.md 187`、`make_og_image.py 71`。
- 题库分布（`python3 -c` 直读 `eval/cases.jsonl`）：30 条 = `expr 20 / doc 9 / raises 1`，15 个 axis；最大轴 3 条。
- `python3 scripts/five_questions_probe.py scan --only portfolio` → `loc=554 smells=4 score=92.2`；`dead.defs=11 unused=0`；`git.dirty=0`。

## 第 1 条：性能提升 100 倍

**裁决：不采纳（无瓶颈可提）。** 基线：整套题库 `0.14s`（`/usr/bin/time` 实测，30 条 case）。拆开是每条 ~4.7ms，其中进程启动占大头（`python3 -c pass` 单独约 30–40ms），真正计算是 20 段 `exec` + 9 条正则。100 倍 = 1.4ms，比 Python 解释器冷启动还短，属于没有意义的指标。

若真要做，唯一有量纲的优化是「把 30 条 case 并行」——收益上限 ~0.1s，代价是多进程/依赖，**不采纳**。这是文档仓，验收不是热路径。

## 第 2 条：删掉一半代码、保留所有功能

**裁决：不采纳，删一半必丢功能。** 证据：

- 全仓可执行代码 ~1,010 行，其中 `site/index.html` 587 行是**内容本体**（16 张项目卡 + 简历 + TL;DR），删一半就是删掉一半作品集，属于「缩功能凑数」，题面第 2 条明令作废。
- `probe` 的死代码扫描：`dead.defs=11, unused=0`——没有可删的死函数。
- 重复：`eval/run_cases.py` 只有 5 个 def（`die/load_cases/cmp_value/run_case/main`），无重复抽象；`make_og_image.py` 2 个 def，一次性生成器。
- 真能删的只有 `make_og_image.py`（71 行，生成 `site/og.png` 用一次）。删了以后改标题就得手工重做图，**不采纳**，写进待办作为「可选」。

## 第 3 条：边界条件与逻辑漏洞

按类扫，每类给「查了什么 / 结论 / 复现」：

| 类 | 查了什么 | 结论 |
|---|---|---|
| 输入域 | 未知 `mode`、语法错的 `verify`、空题库、重复 id、缺字段 | 都有 fail-closed：`未知 mode 'bogus'`；`raised SyntaxError: invalid syntax (<Y>, line 1)`；`load_cases` 的 `die("题库为空")` 与 `die(f"重复 id: …")`（`eval/run_cases.py:61-66`） |
| 路径 | `doc` 题的 `verify` 用 `../` 越界 | **真漏洞，已修**：修前 `{"mode":"doc","verify":"../AGENTS.md::## 铁律"}` → `(True, '## 铁律')`，验收题能读邻居仓库；修后 → `(False, '越界路径 ../AGENTS.md')`，仓内路径不受影响（`README.md::portfolio` 仍 True） |
| 数值 | 浮点容差 / 整数与小数串比较 | `cmp_value(1.0000000001,"1.0")` → True（abs_tol 1e-9）；`cmp_value(2,"2.0")` → True；`cmp_value(2,"20")` → False（先数值解析再比，未踩 AGENTS 第 10 条的坑） |
| 异常 | `raises` 模式依赖异常类型名 | 只比类型名（`type(exc).__name__ == expected`），不比对消息——**这是有意的**：消息文案会漂，类型不会。 |
| 耦合 | 站点卡片数与 `CE-09` 断言 | 本轮实测：加卡 13→16 后未改断言即红，改后 30/30——**计数型断言会和内容漂移**，已进待办（见下） |
| 时序/并发 | — | 无并发面（单进程顺序跑 30 条），已查，无命中 |
| 权限 | — | 不写文件（`--save` 才写 `run-report.json`），无权限面 |

不成漏洞但值得记的一条：`exec` 执行题库里的代码（`eval/run_cases.py:90`，带 `noqa: S102`）。题库是本仓自有文件，威胁模型是「自己的题写错」，不是「外部注入」，维持现状。

## 第 4 条：无限时间重审方案

**裁决：方案层不动，只记最贵的那个决定。**

- 现状：JSONL 题库 + 164 行自研 runner（164 行、零依赖，`python3 eval/run_cases.py` 在任何机器上直接跑）。
- 若重做：会让 case 直接引用 pytest 节点（`pytest --json-report`），省掉 runner 与 `cmp_value`。**代价**：引入 pytest 依赖 + 报告解析，且 `.github/workflows/cases.yml` 要改成两步。
- 最贵的决定：**自研 runner**。好处是零依赖、`--selftest` 语义自己掌握；代价是 164 行要自己维护，且**没有它自己的单测**（只有端到端 30 条 + selftest 兜底）。
- 交叉检查：第 1 条结论「无性能问题」在第 4 条方案下不变（pytest 启动更慢）；第 2 条「删一半」在换 pytest 后反而可能成立（runner 164 行可删），但那要先付依赖成本——**不采纳**，迁移成本 > 收益。

## 第 5 条：顶级工程师打磨

只列有判据的差距：

1. **计数型断言手维护**（`eval/cases.jsonl` 的 `CE-09`）：本轮加 3 张卡就要手改一次 13→16，改漏即红。证据：本轮实测红→绿。改法：断言改成 `>=16` 或直接从 `site/index.html` 派生的结构断言。→ 待办。
2. **runner 无单测**：`grep -c "^def " eval/run_cases.py` = 5，仓内没有任何 `test_*.py`；边界行为只靠我这次的临时探针验证过（第 3 条表）。改法：把 `cmp_value` / `load_cases` / 越界守卫抽出来配 3–5 条 `unittest`，用 `python3 -m unittest` 跑（不引依赖）。→ 待办。
3. **CI 两 job 已就位**：`acceptance`（3.10/3.12）+ `selftest`（反证），干净 clone 双绿（见 verifier）。这条已闭合。
4. **站点无生成器**：16 张卡是手写 HTML（587 行），加卡要手改 `CE-09`。判据：本轮一次加卡就触发两处手改。改法：卡片数据化（JSON→渲染），但静态站点手写反而更省依赖——**记为可选**，不进待办。
5. **README 与站点数字同源**：README 的「30 条」「16 张」与 `cases.jsonl`/`index.html` 是两份手写。判据：本轮改卡改了 README 与 case 两处。改法：把计数写进 `CE-*` 题面（已是），README 只引用不重抄。→ 待办。

## 待办 / 未做

- [ ] `CE-09` 改成结构断言（`>=16` 或从 HTML 派生），消除手维护计数。
- [ ] 给 runner 加 3–5 条 `unittest`（`cmp_value` 数值路径、越界守卫、缺字段/重复 id）。
- [ ] README 与站点的计数改为单源（README 引用 case id，不重抄数字）。
- [ ] 可选：删 `make_og_image.py`（若确定不再改标题）；`doc` 题的 `../` 守卫已修（`f9ee02a`），无剩余。
- 第 1、2、4 条均为「不采纳」，理由与证据见各节；未测量项：无（本轮各条都跑了命令）。

## 本轮动过什么

- `43cb0b3` 站点补 3 张卡（13→16）+ 收口 README；`4d167f4` CI 加反证 job；`f9ee02a` `doc` 题越界守卫（第 3 条发现并修）。
- 五问结论一句话：**最值得先做的一件事是把 `CE-09` 这种「数一遍」的断言换成结构断言**——它是这套题库里唯一已知会随内容自然漂移的判据。

## 追加（同日）：数字同源门 `eval/check_numbers.py`

第 5 条待办（README 与站点数字两份手写）落地为可执行门：脚本以**文件事实**为唯一真值
（`class="project"` 数、`cases.jsonl` 行数、`data-filter`/`data-tags`/`@media`/`--var` 计数），
逐条比对 README 散文与代码块里的同一数字，失配打印 `README.md:<行>` 并 exit 1。

- 已抓到并修复的真漂移：README 快速开始仍写 `20/20`、`19/20`（实际 30/30、29/30）；
  `data-index` 16 张卡里 0/4/7 各重复两次（JS/CSS 均不读，已重排为 0..15 并纳入连续性断言）。
- 反证（注入违规必红）：README `挂了 16 张`→`17 张` → exit 1；`CE-09 expected 16`→`15` → exit 1；复原后 PASS。
- CI：`acceptance` job 在跑题前先跑本门；干净克隆 `check_numbers: PASS` + `30/30`。
- 第 1 条待办（CE-09 手维护）仍成立，但改漏现在会**当场变红**而不是静默漂移。

## 追加（同日·2）：runner 单测落地，待办 2 关闭

`eval/test_run_cases.py` 共 19 条（`unittest`，无新依赖，0.004s）：`load_cases` 的坏输入
一律 exit 2；`cmp_value` 的数值/字符串/bool 三条路径；`run_case` 的 expr 异常、raises 类型名、
doc 越界与缺文件、未知 mode。反证：把越界守卫临时改成 `if False`，对应测试立即失败。

至此五问待办 1、2、5 的状态：1 由 `check_numbers.py` 兜住、2 本轮关闭、5 由同源门兜住；
第 4 条（站点卡片数据化）仍记为「不采纳」。CI 顺序：runner 单测 → 数字同源 → 验收题。



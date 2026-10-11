# 可 push 状态盘点：6 个仓离「面试官能 clone」还差什么

> 2026-10-11 实测（三轮）。判定标准不是"看起来像开源项目"，而是
> **一个陌生人在空机器上 clone 下来，能不能跑起来、能不能复核结论**。

## 一句话结论

| 仓 | commit | 未提交 | LICENSE | remote | 陌生人 clone 后 |
|---|---|---|---|---|---|
| `rag_min_demo` | 9 | **0** | MIT ✅ | 无 | ✅ **能跑**（`python3 rag_demo.py` 或 `bash demo.sh`，纯 stdlib） |
| `enterprise-rag` | 2 | **0** | MIT ✅ | 无 | ✅ M1–M3 全在版本里，clone 即可复现；⚠️ 需 numpy/scipy，⚠️ 默认读姊妹仓 |
| `mini-agent-runtime-bench` | 7 | **0** | MIT ✅ | 无 | ✅ 门禁 + 8 条轨迹都在版本里（stdlib + 本机 docker） |
| `agent-platform` | 1 | **0** | MIT ✅ | 无 | ✅ 六个模块全在版本里（零第三方依赖；M6 需 docker 里的 Postgres） |
| `portfolio` | 3 | **0** | MIT ✅ | 无 | ✅ 纯文档作品集 |
| `paper_agent` | 264 | **971** | ❌ **无** | 无 | ❌ 4.4G 含 checkpoint，无 LICENSE，且 971 项未提交 |
| `paper_workflow_kb` | 264 | 971 | ❌ **无** | 无 | ❌ 5.1G，971 项未提交 |
| `paper_joint_mem_forget` | 264 | 971 | ❌ **无** | 无 | ❌ 971 项未提交 |

**第三轮已完成（2026-10-11，新增 agent-platform）**：

1. `agent-platform` 提交 `fe22d1f`：26 文件 3752 行，M1–M6 六个企业级模块。
   **陌生人 clone 实测 6/6 模块可复跑**（m1–m5 纯标准库，m6 需 docker 里的
   PostgreSQL）。零第三方依赖。
2. 该轮真跑暴露两个只有在 live 下才出现的 bug，都已修并留断言：
   client 指定的 model 被无声丢弃；思考型模型（qwen3）的空回答被记成成功
   （实测空回答 36.35s 却报 `status=ok`）。
3. `portfolio` 同步回填为 6 仓口径，并新增第 6 条洞见（smoke 全绿 ≠ 能用）。

**第二轮已完成（2026-10-11，不是计划）**：

1. `enterprise-rag` 提交 `e0767e4`：M1 hybrid 检索 + M2 真语义向量对比 +
   M3 变异测试，代码/报告/JSON 共 9 文件入版本。
2. `mini-agent-runtime-bench` 提交 `fdc1c58`：M2 运行时接口 + M3 八条轨迹 +
   裁判金标门 + A3 门禁误报修复，共 11 文件入版本；README 另提交一次。
3. `rag_min_demo` 提交 `ac4aac2`：README 回填 B 线迁移已落地，并写明大库口径
   （8/10、MRR 0.55）与 toy 口径（5/5）**不可比**的三条理由。
4. 五个仓（`rag_min_demo` / `enterprise-rag` / `mini-agent-runtime-bench` /
   `portfolio` / `agent-platform`）的 `git status --porcelain` 均为 **0**，
   `git remote` 均为空。

**仍未解决的两个硬事实**（这些是"没做"，不是"做完"）：

1. **三个 paper_* 仓都没有 LICENSE**。没有 LICENSE 的代码在法律上默认
   "保留所有权利"——别人不能合法复用，写在简历上属于可扣分项。
2. **三个 paper_* 仓各有 971 项未提交**，且都含 TB 级历史（`paper_agent` 4.4G）。
   直接 push 会把 checkpoint、tokenizer、临时备份（`*.bak_*`）一起推上去。

## 不同仓的差异（别一刀切）

- `rag_min_demo` 仍然是真的干净：9 个 commit、0 未提交、MIT、`demo.sh` +
  `tests/` 齐。它的问题是**太空**——README 说明它是 toy 复现，规模证据不在本仓。
  本轮已补上"B 线迁移已落地"的交叉引用，避免面试时把它当生产检索器讲。
- `enterprise-rag` / `mini-agent-runtime-bench` 本轮已 commit，结构上可 push
  （`.gitignore` 已排除 venv / 凭证 / pyc；历史里 `git grep` 绝对路径零命中）。
- 三个 `paper_*` 是**另一个量级的问题**：不是整理一下就能 push，
  而是要先决定"push 什么"（见下）。

## 直接 push 的三个风险（不要做）

1. **敏感文件**：`paper_agent/outputs/` 下有 `cfg_snapshot.json`、
   `trainer_state.json`、`all_results.json`，`paper_workflow_kb` 下有
   `tokenizer.json`（10.6MB）。`.gitignore` 目前**没覆盖**这些。
2. **体积**：`paper_agent` 含 checkpoint；`paper_workflow_kb` 5.1G。
   GitHub 单文件硬限 100MB，仓库软限约 5GB，超了 push 会被拒。
3. **历史里的路径**：A3 门禁在 mini-bench 里专门禁绝对路径
   （`/home/`、`/root/`、`/data1`），说明这类泄漏在本工作区真实发生过。
   push 前必须扫历史，不只是扫工作区。

## 剩余待办（按「面试价值 ÷ 风险」排）

1. ✅ ~~提交本次两项新产出~~（本轮已完成，见上）。
2. ✅ ~~`rag_min_demo` 补边界声明~~（本轮已完成：README 写明与 B 线口径不可比）。
3. ✅ ~~`portfolio/` 补 git init + MIT~~（已完成）。
4. **三个 `paper_*` 先补 LICENSE + 决定 push 范围**，最后才碰。
   在 LICENSE 和 `.gitignore` 就位前，**不建议 push**。

需要说明的是，第 4 项我仍然**没有动**：971 项未提交文件我一个都还没逐项看过，
`cfg_snapshot.json` / `tokenizer.json` 这类文件是否含不该外泄的内容没有结论。

## 现状与承诺的差距

原始承诺是"整理成 5 仓可 push 结构"。实际做到的是：
**3 个仓（`rag_min_demo` / `enterprise-rag` / `mini-agent-runtime-bench`）
从"代码在磁盘上"变成"代码在版本里、clone 可复现"**；
另 2 个实体（`portfolio/` 文档目录 + 三个 `paper_*` 论文仓）未达 push 状态。

所以这句承诺只兑现了三分之二，而且三分之二里没有任何一项 push 到远端——
**push 需要你明确授权**（涉及公开代码、LICENSE 对外声明、GitHub 账号归属）。

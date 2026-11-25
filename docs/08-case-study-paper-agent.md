# Case Study：paper_agent — 84.1% token 准确率背后的那次指标换尺

写于 2026-11-24。本文只复述已经落盘的训练状态、评测报告和判决文件；每个数字后面都给出证据文件与复现命令。这里没有"生产级系统"，只有一个小样本原型，以及它把一次"看起来赢了"的判断纠正过来的过程。姊妹仓：`paper_agent/`。

## 1. 问题

最初的问题很朴素：用 QLoRA 微调一个 4B 模型，让它对"论文标题 → 证据绑定"这条任务变得更可靠。训练面板很快给出了一个好看的数：checkpoint-270 的 `eval_mean_token_accuracy` 是 0.8411524467170238，约 84.1%（`paper_agent/outputs/tmlr-qwen3-4b-p1/checkpoint-270/trainer_state.json`）。

但同一轮训练里，`eval_loss` 从 step 68 的 0.7181041836738586 连续四轮上升到 step 270 的 1.0187163352966309，best step 仍是 68（`paper_agent/outputs/tmlr-qwen3-4b-p1/checkpoint-270/trainer_state.json`）。于是真正的问题变成：**token 对了约 84.1%，任务是否真的完成了？哪个指标有资格决定下一步？**

## 2. 约束

- 模型与量化在配置快照中锁定：基座 `Qwen/Qwen3-4B`、量化 `bnb_4bit_NF4`、`lora_r=32`、`lora_alpha=16`、`seq_len=1024`、`lr=0.0002`、`epochs=2`、`seed=42`（`paper_agent/outputs/tmlr-qwen3-4b-p1/cfg_snapshot.json`）。
- 固定评测集只有 8 条：`paper_agent/data/eval_fixed.jsonl` 共 8 行，其中 `pred_ok=true` 5 条。评测脚本逐行读取该文件，按 `pred_ok` 计数，写出 `reports/eval_results.json`（`paper_agent/eval/eval_agent.py:30-47`）。
- 训练/验证数据规模 2160 / 240 行（`paper_agent/data/sft_p0v2_train.jsonl`、`paper_agent/data/sft_p0v2_val.jsonl`）。
- `reports/eval_results.json` 自己的 note 写明：`Holm校正待多配置时启用, bootstrap CI待n>=20`。n=8 只够描述，不够做稳定性结论。

## 3. 方案与取舍

| 选项 | 表面收益 | 实际代价 / 为什么放弃 |
| --- | --- | --- |
| 继续用 token 级准确率选 checkpoint | 0.8411524467170238（checkpoint-270）与 0.8481714894374212（checkpoint-68）都可从 trainer_state 直读 | 它只回答"下一个 token 猜得准不准"，不回答"这条论文标题有没有被正确绑定证据"；且与同时上升的 eval_loss 指向不同 |
| 用任务级完成率作为主判据 | 与真实用例同构：8 条里成功 5 条，`task_success=0.625`、`grounded_rate=0.875` | n=8，一个样本就是 12.5pp；只能做方向性判断，必须显式标注边界 |
| 把"证据绑定率"与"循环复读"等过程指标一起看 | 能暴露"看起来对、其实在复读"的失败模式 | 需要固定判据表，否则事后挑判据会把失败解释成噪声 |

**真实决策：把主尺从 token 级换成 outcome 级。**不是因为 token 数错了，而是因为 84.1% 与 62.5% 测的不是同一件事：前者来自 `trainer_state.json` 的 `eval_mean_token_accuracy`，后者来自 `eval_results.json` 对 8 条 `pred_ok` 的计数。两个数字都真，但只有后者对应用户要的任务。

## 4. 结果（数字 → 证据文件）

| 数字 | 含义 | 证据文件 |
| --- | --- | --- |
| `eval_mean_token_accuracy=0.8411524467170238`（≈84.1%） | checkpoint-270 的 token 级准确率 | `paper_agent/outputs/tmlr-qwen3-4b-p1/checkpoint-270/trainer_state.json` |
| step 68/136/204/270 的 eval_loss `0.7181041836738586/0.8828815221786499/1.005629301071167/1.0187163352966309` | 验证损失连续四轮上升 | 同上（log_history 中 eval_loss 条目） |
| `best_global_step=68`、`global_step=270` | 最佳步仍在早期 | 同上 |
| `n=8`、`task_success=0.625`、`grounded_rate=0.875` | 任务级结果 | `paper_agent/reports/eval_results.json` |
| 8 行中 `pred_ok=true` 5 行 | 0.625 = 5/8 的逐行来源 | `paper_agent/data/eval_fixed.jsonl` |
| 2160 / 240 行 | SFT 训练 / 验证集规模 | `paper_agent/data/sft_p0v2_train.jsonl`、`paper_agent/data/sft_p0v2_val.jsonl` |
| 预注册四判据：val NLL p2≤p1v2、evd p2≥p1v2、d2 p2≥p1v2、loop p2≤p1v2 | DPO 判"正收益"前锁定的表 | `paper_agent/notes/2026-11-20-dpo-eval-on-amd.md:27-40` |

## 5. 失败与决策

**反转一：token 84.1% ≠ task 62.5%。**训练日志显示 token 级准确率长期在 0.841–0.848 之间（`trainer_state.json` 四个 eval 点），而任务级评测只有 5/8 成功（`eval_results.json` + `eval_fixed.jsonl`）。如果继续拿 token 准确率汇报，会得到"模型已经学会"的错误印象；把它换成 outcome 级之后，下一步重点变成"为什么 8 条里错 3 条"，而不是"如何再把 token 准确率抬高一点"。

**反转二：小样本全过是假象。**在 DPO vs SFT 的对照里，8 条 fixture 上四条预注册判据全过：`paper_agent/reports/eval_3way_p2.verdict.json` 中 `passed=true` 4/4。把分母扩到 40 条后，同一套判据只剩 2/4，失败项是"证据绑定率不退化"与"distinct-2 不下降"（`paper_agent/reports/eval_3way_p2_ng40.verdict.json`）。换 seed 到 123 仍是 2/4，但失败项互换为"证据绑定率不退化"与"循环复读不增加"（`paper_agent/reports/eval_3way_p2_ng40_s123.verdict.json`）。**机器没出错，是分母太小。**这正是 token → outcome 换尺之后的第二层：分母也必须换。

**关键元决策：判据表在读数前锁定，预注册判据不随结果改。**四判据与算术写在 `paper_agent/eval/judge_p2.py:12-17,33-63`，CLI 退出码 0/1/2 分别表示全过/有失败/结构错误（`paper_agent/eval/judge_p2.py:66-97`）。8 条里一条样本就是 12.5pp（`paper_agent/notes/2026-11-20-dpo-eval-on-amd.md:74`），所以"4/4 全过"只说明 fixture 太小，不足以写成结论。

## 6. 边界

- 本文不声称模型达到任何生产可用水平；`task_success=0.625` 的分母是 8，一个样本 12.5pp。
- token 准确率与任务成功率不是同一个指标，不可在文中互换；本文只采用落盘 trainer_state 中的原始准确率字段，不采用缺少落盘分子分母的 token 计数。
- 20 以下样本不做 bootstrap CI，多配置未做 Holm 校正；这是 `eval_results.json` 自己写下的约束，不是本文补写的事后解释。
- 8/40/换 seed 的三次判决来自同一套预注册判据，但只覆盖这一条线的一个 QLoRA 设置与一次 DPO 对照；不外推到别的基座、别的任务。

## 7. 复现

```bash
cd 'F:\deepseek'
python3 - <<'PY'
import json
p='paper_agent/outputs/tmlr-qwen3-4b-p1/checkpoint-270/trainer_state.json'
d=json.load(open(p)); ev=[x for x in d['log_history'] if 'eval_loss' in x]
print('best',d['best_global_step'],'final_step',d['global_step'])
print([(x['step'],x['eval_loss'],x['eval_mean_token_accuracy']) for x in ev])
print(json.load(open('paper_agent/reports/eval_results.json')))
rows=[json.loads(l) for l in open('paper_agent/data/eval_fixed.jsonl') if l.strip()]
print(len(rows),sum(r['pred_ok'] for r in rows))
for f in ['paper_agent/reports/eval_3way_p2.verdict.json','paper_agent/reports/eval_3way_p2_ng40.verdict.json','paper_agent/reports/eval_3way_p2_ng40_s123.verdict.json']:
 d=json.load(open(f)); print(f,sum(r['passed'] for r in d['rows']),'/',len(d['rows']),[r['criterion'] for r in d['rows'] if not r['passed']])
PY
```

## 8. 一句话叙事

我没有把模型变差归因于训练失败，而是承认自己量错了东西：token 84.1% 与任务 62.5% 测的不是一事，换尺到 outcome 之后又发现 8 条全过到 40 条 2/4 的小样本假象；预注册判据没改，改的是分母与指标。

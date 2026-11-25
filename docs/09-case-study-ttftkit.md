# Case Study：ttftkit — "全过"只是分母太小，确定性要拿延迟换

写于 2026-11-24。本文只写落盘可读的判决与延迟表；每个数字附证据文件与复现命令。这里没有"生产级加速方案"，只有一个把"8 条全过"当成结论之后，被 40 条读数逐层推翻、却坚持保持预注册判据原样的原型实验。姊妹仓：`ttftkit/`。文中会引用一次跨仓（paper_agent）的同类反转作为方法学对照，来源与本文仓内数据分开标注。

## 1. 问题

原始问题是：vLLM 的 batch 不变性是否撑得住采样解码？贪心解码下，8 条 query 的输出与基准逐字节一致（8/8，`ttftkit/results/invariance-2026-11-10/verdict.md:3,17`），看起来没问题。但采样解码在 c=4 下出现 2/8 分歧、c=16 下 1/8 分歧（`ttftkit/results/invariance-2026-11-10/verdict-matrix.json`）。于是真正的问题是：**要让分歧率降到稳定性上限以下，该付出什么代价，又该用多大的分母才敢下结论？**

## 2. 约束

- 稳定性判据在读数前锁定：`max_divergence_rate=0.2`（cap），Wilson 95% 上/下界参与判定（`ttftkit/results/invariance-2026-11-10/verdict-queries40-runE.json`、`ttftkit/docs/FINDINGS.md:54`）。
- 样本量的判定力有硬边界：n=8 时 0/8 的 Wilson 上界 0.324、3/8 的下界 0.137，两个方向都不决定性；n=16 的零分歧才能把上界压到 0.2 以下；判"约 0.2 这一档"要 n≈40（0/40 上界 0.088、3/40 上界 0.199、4/40 上界 0.231）（`ttftkit/docs/FINDINGS.md:54-55`）。
- 基线噪声必须纳入：同机 5 次真实基线运行（8 请求的小样本）里 TTFT p50 中位数 38.49 ms、p95 范围 39.00–118.33 ms、throughput 31.81–50.08 tok/s、degradation_ratio 0.62–1.66（`ttftkit/baselines/README.md:31-56`）。
- 跨仓对照里，判据机 `paper_agent/eval/judge_p2.py` 的退出码 0/1/2 分别代表全过/有失败/结构错误（`paper_agent/eval/judge_p2.py:66-97`）；"判据正确"与"分母够用"是两件事。

## 3. 方案与取舍

| 选项 | 表面收益 | 实际代价 / 为什么放弃 |
| --- | --- | --- |
| 只看贪心 8 条逐字节一致 | 8/8 输出与基准一致，TTFT p99 82.93 → 170.05 ms（`verdict.md:15,17`） | 贪心不覆盖采样解码；采样侧已经出现 2/8 与 1/8 分歧（`verdict-matrix.json`），8 条样本不足以判总体率 |
| 扩大到 40 条独立 query，仍用默认 flag=0 | c=4 与 c=16 各 2/40=0.050，Wilson [0.014, 0.165]，两组 `PASS_DECISIVE`（`verdict-queries40-runE.json`） | 只是"判得开"，不是"没分歧"；跨 40 条仍有 2 条翻动，且失败 query 索引在 c=4 与 c=16 不同（flipped_indices [2,3] 与 [25,33]） |
| 开确定性 kernel（flag=1） | 0/40，Wilson 上界 0.088 < cap 0.2，决定性 PASS（`verdict-queries40-pair.md:13-15`） | 吞吐与 TPOT 明显变差：c=4 60.4→22.4 tok/s（−63%）、TPOT p50 63.3→176.4 ms；c=16 180.3→75.5 tok/s（−58%）、68.3→174.2 ms；整轮墙钟 14.5→38 min（2.6×）（同文件 :31-35） |
| 确定性 flag + LoRA 交叉格 | flag=1 + LoRA 也是 0/40、上界 0.088，决定性 PASS（`ttftkit/docs/FINDINGS.md:73`） | 延迟闸 FAIL：c=4 TTFT p99 4752.3 ms > 2000，TPOT p99 259–261 ms > 200（同文件 :74）——确定性拿到手，延迟预算没了 |

**真实决策：把"差异率是否过线"与"延迟是否可接受"分成两道闸，分别报；不为保住好看的延迟去改稳定判据，也不为拿到确定性就忽略 p99。**预注册按 8 条外推期望 15/40 `FAIL_DECISIVE`，实测 2/40，方向相反，但判据保持原样、读数照写（`verdict-queries40-pair.md:21`、`ttftkit/docs/FINDINGS.md:85-86`）。

## 4. 结果（数字 → 证据文件）

| 数字 | 含义 | 证据文件 |
| --- | --- | --- |
| 8/8 输出逐字节一致；TTFT p99 82.93 → 170.05 ms | 贪心解码基线与候选对照 | `ttftkit/results/invariance-2026-11-10/verdict.md:15,17,19` |
| c=4 2/8（rate 0.250）、c=16 1/8（rate 0.125） | 采样解码的分歧读数 | `ttftkit/results/invariance-2026-11-10/verdict-matrix.json` |
| 8 条 multirun：c=1 8/8、c=4 3/8=0.375、c=16 4/8=0.500 | 扩样本前的 8 条外推依据 | `ttftkit/results/invariance-2026-11-10/verdict-queries-multirun.md` |
| cap 0.2；flag=0 c=4/c=16 各 2/40=0.050，Wilson [0.014, 0.165]，`PASS_DECISIVE`；flipped_indices [2,3]/[25,33] | 40 条独立 query 判决 | `ttftkit/results/invariance-2026-11-10/verdict-queries40-runE.json` |
| flag=1 0/40，上界 0.088；预注册期望 15/40、实测 2/40 | 确定性 kernel 与预注册未命中 | `ttftkit/results/invariance-2026-11-10/verdict-queries40-pair.md:13,21` |
| c=16 92.43→220.88（2.39×）GPU 分钟/1M output tokens；c=1 1080.09→2904.20（2.69×） | 确定性 kernel 的算力成本 | `ttftkit/docs/FINDINGS.md:40` |
| flag=1 + LoRA 0/40、上界 0.088；c=4 TTFT p99 4752.3 ms、TPOT p99 259–261 ms | 交叉格：确定性成立但延迟 FAIL | `ttftkit/docs/FINDINGS.md:73-74` |

## 5. 失败与决策

**反转一：8 条"全过"不等于总体率。**贪心侧 8/8 逐字节一致（`verdict.md`），采样侧 multirun 在 c=4 是 3/8=0.375、c=16 是 4/8=0.500（`verdict-queries-multirun.md`）。按这个比例预注册外推，40 条的期望是 15/40 `FAIL_DECISIVE`；实测是 2/40（flag=0 两跑），方向完全相反（`verdict-queries40-pair.md:21`）。**判据没改成"事后吻合"的版本，期望落空被原样登记。**

**反转二：判得开 ≠ 没问题，也 ≠ 付得起。**40 条把分歧率压进 Wilson [0.014, 0.165]，低于 cap 0.2，两组 `PASS_DECISIVE`（`verdict-queries40-runE.json`）。但开 flag=1 拿到 0/40、上界 0.088 的确定性之后，代价是吞吐 −58~−63%、TPOT p50 抬到 174.2–176.4 ms、整轮墙钟 14.5→38 min（2.6×）（`verdict-queries40-pair.md:31-35`），折算 c=16 GPU 分钟是 92.43→220.88（2.39×）（`FINDINGS.md:40`）。再叠 LoRA，确定性依然 0/40，延迟闸却 FAIL（`FINDINGS.md:73-74`）。所以结果是两条独立的闸：稳定性 PASS，延迟预算 FAIL。

**跨仓对照：同样的逐层推翻，在 paper_agent 里是 4/4 → 2/4 → 2/4（失败项互换）。**8 条 fixture 上四条预注册判据全过（`paper_agent/reports/eval_3way_p2.verdict.json`，4/4）；扩到 40 条剩 2/4，失败项"证据绑定率不退化"与"distinct-2 不下降"（`paper_agent/reports/eval_3way_p2_ng40.verdict.json`）；换 seed 到 123 仍 2/4，但失败项换成"证据绑定率不退化"与"循环复读不增加"（`paper_agent/reports/eval_3way_p2_ng40_s123.verdict.json`）。判据在读数前锁定于 `paper_agent/notes/2026-11-20-dpo-eval-on-amd.md:27-40`，不随结果改。这条对照说明 ttftkit 的纪律不是孤例：**小样本全过是假象；两次 2/4 看似稳定，失败项互换才暴露噪声。**

**关键元决策：预注册判据保持原样。**ttftkit 的 cap 0.2、Wilson 区间与 n 的判定力写在 `FINDINGS.md:54-55` 和判决 JSON 里；paper_agent 的四判据写在 `judge_p2.py:12-17,33-63`。两边都选择"登记落空 + 保留判据"，而非事后换阈值。

## 6. 边界

- 0/40 的上界 0.088 是在 cap 0.2 下的"决定性 PASS"，不代表总体差异严格为零；40 条 flag=0 仍有 2 条分歧。
- 延迟代价是这组硬件与这组负载上的实测（`verdict-queries40-pair.md`、`FINDINGS.md:40`），不外推到别的 GPU、别的并发档。
- flag=1 + LoRA 的 0/40 与延迟 FAIL 同时成立；只报前者会写成"又稳又快"。
- 4/4 → 2/4 → 换 seed 2/4 的数字来自 paper_agent，不来自 ttftkit；在此只作为分母纪律的跨仓对照，来源已逐条列出。

## 7. 复现

```bash
cd 'F:\deepseek'
python3 - <<'PY'
import json
p='ttftkit/results/invariance-2026-11-10/'
d=json.load(open(p+'verdict-queries40-runE.json'))
print('cap',d['cap'],'n',d['n_query'],[(x['candidate'],x['diverged'],x['total'],x['rate'],round(x['wilson_low'],3),round(x['wilson_high'],3),x['decisiveness'],x['flipped_indices']) for x in d['rows']])
m=json.load(open(p+'verdict-matrix.json'))
print([(x['path'],x['candidate_c'],x['observed']) for x in m])
for f in ['paper_agent/reports/eval_3way_p2.verdict.json','paper_agent/reports/eval_3way_p2_ng40.verdict.json','paper_agent/reports/eval_3way_p2_ng40_s123.verdict.json']:
 j=json.load(open(f)); print(f,sum(r['passed'] for r in j['rows']),'/',len(j['rows']),[r['criterion'] for r in j['rows'] if not r['passed']])
PY
grep -n '15/40\|0/40\|0.088\|180.3\|75.5\|60.4\|22.4\|68.3\|174.2\|14.5\|38 min' ttftkit/results/invariance-2026-11-10/verdict-queries40-pair.md
grep -n '2.39\|4752.3\|259–261\|0.324\|0.199\|0.231\|15/40' ttftkit/docs/FINDINGS.md
```

## 8. 一句话叙事

我把"8 条全过"当成结论，40 条就把它翻成 2/40；拿到确定性的 0/40 又发现要用吞吐 −58~−63% 与 p99 4752.3 ms 去换——判据从头到尾没改，改的是分母、闸的拆分和愿不愿意把落空照实登记。

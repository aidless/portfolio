#!/usr/bin/env python3
"""校验作品集页面上的硬数字能被产它的落盘产物复算出来。

为什么需要这个：页面自称「每个数字都能从落盘 JSON 回读」。2026-12-03 的真事是
`paper_joint_mem_forget` 卡片写着「成本降 42.6% · p_holm 1.16e-10」——那两个数
来自合成 pilot，而真实数据（N=72）的 `results/analysis_p3.json` 里 H3 判
`inconclusive`、成本方向相反。数字在某个 md 里出现过，不等于它成立。

规则：
  1. 每条声明必须同时满足「页面里出现」和「产物里能取到」。
  2. 产物优先 JSON；只允许极少量的 md（且要写明为什么只能引 md）。
  3. 取不到 = FAIL，不许静默跳过。

用法：python3 portfolio/check_page_numbers.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent          # portfolio/
REPO = ROOT.parent                             # 工作区根
PAGE = ROOT / "site" / "index.html"


def page_text() -> str:
    return PAGE.read_text(encoding="utf-8")


def load_json(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


# 每条：卡片名 / 页面上该出现的片段 / 从产物取值的函数 / 产物路径 / 期望
CHECKS: list[dict] = []


def check(card: str, on_page: list[str], artifact: str, extract, expect, note: str = ""):
    CHECKS.append({"card": card, "on_page": on_page, "artifact": artifact,
                   "extract": extract, "expect": expect, "note": note})


# ---- agent-evalkit：审计集分离度 ----
def _audit_local():
    tasks = json.loads((REPO / "agent-evalkit/evals/tasks-audit.jsonl").read_text(encoding="utf-8")
                       .replace("}\n{", "}\n{")) if False else None
    return None


def _audit_passed(name: str) -> tuple[int, int]:
    sys.path.insert(0, str(REPO / "agent-evalkit"))
    from evalkit.grade import grade_all            # noqa: E402
    from run_agent import load_tasks               # noqa: E402
    tasks = load_tasks(str(REPO / "agent-evalkit/evals/tasks-audit.jsonl"))
    run = json.loads((REPO / f"agent-evalkit/results/{name}").read_text(encoding="utf-8"))
    rep = grade_all(tasks, run["results"])
    return rep["passed"], rep["total"]


check(
    "agent-evalkit",
    ["7/20", "20/20"],
    "agent-evalkit/results/run-audit-local1.json + run-audit-gw3.json",
    lambda: (_audit_passed("run-audit-local1.json"), _audit_passed("run-audit-gw3.json")),
    ((7, 20), (20, 20)),
)

# ---- paper_joint_mem_forget：撤回 pilot 数字后的真实结论 ----
def _joint():
    d = load_json("paper_joint_mem_forget/results/analysis_p3.json")
    h2 = {e["comp"]: e for e in d["H2_mem_hit"]}
    return {
        "N": d["N_pairs_pooled"],
        "h2_noNegot_diff": round(h2["abl_noNegot"]["mean_diff"], 4),
        "h3_cost_ok": d["H3"]["cost_ok"],
        "h3_decision": d["H3"]["decision"],
        "h2_noForget_diff": round(h2["abl_noForget"]["mean_diff"], 4),
    }


check(
    "paper_joint_mem_forget",
    ["+0.1004", "0.0000", "inconclusive", "已撤回的数字"],
    "paper_joint_mem_forget/results/analysis_p3.json",
    _joint,
    {"N": 72, "h2_noNegot_diff": 0.1004, "h3_cost_ok": False,
     "h3_decision": "inconclusive", "h2_noForget_diff": 0.0},
    note="pilot 的 42.6% / 1.16e-10 已被真实数据推翻，页面必须写明撤回",
)

# ---- enterprise-rag：recall@3 8/10 与 MRR 0.55 ----
def _erag():
    m = load_json("enterprise-rag/results/hybrid_m1.json")["main"]
    return {"recall": f"{m['recall_at_3']}/{m['n']}", "mrr": m["mrr"]}


check(
    "enterprise-rag",
    ["recall@3", "8/10", "0.55"],
    "enterprise-rag/results/hybrid_m1.json",
    _erag,
    {"recall": "8/10", "mrr": 0.55},
)

# ---- paper_agent：token acc 与 task success ----
def _paper_agent():
    tr = load_json("paper_agent/outputs/tmlr-qwen3-4b-p1/checkpoint-270/trainer_state.json")
    ev = load_json("paper_agent/reports/eval_results.json")
    # token 准确率在 log_history 的 eval 条目里，不叫 token_acc
    acc = [e["eval_mean_token_accuracy"] for e in tr["log_history"]
           if "eval_mean_token_accuracy" in e][-1]
    token_pct = f"{acc * 100:.3f}%"                      # 84.115%
    return {"token": token_pct, "task": ev["task_success"] * 100, "n": ev["n"]}


check(
    "paper_agent",
    ["84.115%", "62.5%"],
    "paper_agent/outputs/.../trainer_state.json + reports/eval_results.json",
    _paper_agent,
    {"token": "84.115%", "task": 62.5, "n": 8},
)

# ---- ttftkit：Wilson 上界 0.088 与 TTFT p99 4752.3 ----
def _ttft():
    raw = (REPO / "ttftkit/results/invariance-2026-11-10/verdict-queries40-runG.json").read_text(encoding="utf-8")
    v = json.loads(raw)
    return {
        "wilson_high_3dp": f"{v['rows'][0]['wilson_high']:.3f}",
        "has_4752_3": "4752.3" in raw,
        "n_query": v["n_query"],
    }


check(
    "ttftkit",
    ["0.088", "4752.3"],
    "ttftkit/results/invariance-2026-11-10/verdict-queries40-runG.json",
    _ttft,
    {"wilson_high_3dp": "0.088", "has_4752_3": True, "n_query": 40},
)


# ---- eval-gate：demo 10/10 与 PyPI 版本 ----
def _evalgate():
    bench = (REPO / "eval-gate/docs/BENCHMARK.md").read_text(encoding="utf-8")
    pyproj = (REPO / "eval-gate/pyproject.toml").read_text(encoding="utf-8")
    version = next(l.split('"')[1] for l in pyproj.splitlines() if l.startswith("version"))
    name = next(l.split('"')[1] for l in pyproj.splitlines() if l.startswith("name"))
    return {"demo_claim": "10/10 符合预期" in bench, "version": version, "dist_name": name}


check(
    "eval-gate",
    ["10/10", "4/4", "eval-verdict"],
    "eval-gate/docs/BENCHMARK.md + pyproject.toml",
    _evalgate,
    {"demo_claim": True, "version": "0.2.0", "dist_name": "eval-verdict"},
)


def run() -> int:
    page = page_text()
    failures: list[str] = []
    for item in CHECKS:
        missing = [frag for frag in item["on_page"] if frag not in page]
        if missing:
            failures.append(f"{item['card']}: 页面缺片段 {missing}")
            print(f"[FAIL] {item['card']} 页面缺 {missing}")
            continue
        try:
            got = item["extract"]()
        except Exception as exc:                     # 取不到就是失败，不静默跳过
            failures.append(f"{item['card']}: 产物取值抛错 {exc}")
            print(f"[FAIL] {item['card']} 产物取值抛错: {exc}")
            continue

        if item["expect"] is None:
            print(f"[INFO] {item['card']} 页面片段齐备，产物可读（{item['note'] or '无额外断言'}）")
            continue

        ok = got == item["expect"]
        print(f"[{'PASS' if ok else 'FAIL'}] {item['card']} 产物={got}")
        if not ok:
            failures.append(f"{item['card']}: 产物 {got} != 期望 {item['expect']}")

    # 已撤回的数字不许在别处又当成结论出现。
    # 允许出现的前提：同一行里带「撤回」字样（说明是在讲它被撤掉这件事）。
    STALE = [
        ("42.6%", ["README.md", "docs/", "site/index.html"]),
        ("1.16e-10", ["README.md", "docs/", "site/index.html"]),
        ("H3 PROVEN", ["README.md", "docs/"]),
    ]
    for token, where in STALE:
        for rel in where:
            target = ROOT / rel
            if target.is_file():
                files = [target]
            else:
                files = sorted(target.rglob("*.md")) + sorted(target.rglob("*.html"))
            for f in files:
                if not f.is_file():
                    continue
                lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
                for i, line in enumerate(lines, 1):
                    if token not in line:
                        continue
                    # 撤回说明常在同一段的下一行，取 ±2 行窗口判定
                    window = "\n".join(lines[max(0, i - 3):i + 2])
                    if "撤回" in window or "已撤" in window:
                        continue
                    failures.append(f"{f.relative_to(ROOT)}:{i} 仍在把已撤回的「{token}」当成结论")
                    print(f"[FAIL] {f.relative_to(ROOT)}:{i} 未标注撤回就引用 {token}")

    # 撤回标记必须还在：删掉「已撤回」就等于把旧数字又当成结论
    if "已撤回的数字" not in page:
        failures.append("页面缺少「已撤回的数字」标记，pilot 数字可能被重新当成结论")

    if failures:
        print(f"\n{len(failures)} 处不通过：")
        for f in failures:
            print("  -", f)
        return 1
    print(f"\n{len(CHECKS)} 条卡片数字检查通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())

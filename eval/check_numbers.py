#!/usr/bin/env python3
"""README 里的数字与仓内事实的同源校验。

背景：16 张项目卡这个数字同时出现在三处——site/index.html 的 class="project"、
eval/cases.jsonl 的 CE-09 expected、README.md 的§站点项目卡。改一处忘另一处，
验收题照样全绿，README 却已经撒谎。这里用"事实"当唯一真值，README 只是被检查方。

只查能从文件独立算出来的数字；无法复算的说法不在此列（那些归五问文档）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
HTML = ROOT / "site" / "index.html"
CSS = ROOT / "site" / "style.css"
CASES = ROOT / "eval" / "cases.jsonl"


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _count_cards(html: str) -> int:
    return len(re.findall(r'class="project"', html))


def _max_index_plus_one(html: str) -> int:
    idx = [int(m) for m in re.findall(r'data-index="(\d+)"', html)]
    return max(idx) + 1 if idx else 0


def _count_cases(cases: str) -> int:
    return sum(1 for line in cases.splitlines() if line.strip())


def _ce09_expected(cases: str) -> str:
    for line in cases.splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("id") == "CE-09":
            return str(rec.get("expected", ""))
    raise SystemExit("check_numbers: eval/cases.jsonl 里找不到 CE-09")


def facts() -> dict[str, str]:
    html, css, cases = _read(HTML), _read(CSS), _read(CASES)
    n_cards = _count_cards(html)
    tags: set[str] = set()
    for m in re.findall(r'data-tags="([^"]*)"', html):
        tags.update(m.split())
    return {
        "cards": str(n_cards),
        "cards_index": str(_max_index_plus_one(html)),
        "ce09": _ce09_expected(cases),
        "cases": str(_count_cases(cases)),
        "filters": str(len(re.findall(r'data-filter="', html))),
        "tags": str(len(tags)),
        "media": str(len(re.findall(r"@media", css))),
        "vars": str(len(set(re.findall(r"--[a-z0-9-]+\s*:", css)))),
    }


def checks(f: dict[str, str]) -> list[tuple[str, str, str, str]]:
    """(名字, 期望值, README 正则, 正则说明)。第一个捕获组必须是数字。"""
    return [
        ("项目卡数", f["cards"], r"挂了 (\d+) 张 `class=\"project\"` 卡", "README 站点项目卡段：挂了 N 张"),
        ("项目卡数(正文)", f["cards"], r"(\d+) 张 project 卡、",
         "README 验收题库段：N 张 project 卡、"),
        ("筛选按钮", f["filters"], r"(\d+) 个筛选按钮", "README 验收题库段：N 个筛选按钮"),
        ("标签种类", f["tags"], r"(\d+) 种去重标签", "README 验收题库段：N 种去重标签"),
        ("@media", f["media"], r"(\d+) 处 `@media`", "README 验收题库段：N 处 @media"),
        ("CSS 变量", f["vars"], r"(\d+) 个 `--var`", "README 验收题库段：N 个 --var"),
        ("验收题数", f["cases"], r"(\d+) 条可执行验收题", "README 验收题库段：N 条可执行验收题"),
        ("跑分代码块", f"{f['cases']}/{f['cases']}", r"run_cases\.py\s+#\s+(\d+/\d+) cases passed",
         "README 快速开始：N/N cases passed"),
        ("自检代码块", f"{int(f['cases']) - 1}/{f['cases']}", r"必须变红（(\d+/\d+)，证明这套题会失败）",
         "README 自检说明：(N-1)/N"),
    ]


def main() -> int:
    f = facts()
    problems: list[str] = []

    # 1) 卡号连续：data-index 从 0 到 N-1，和卡数一致
    if f["cards"] != f["cards_index"]:
        problems.append(
            f"  index 连续性：class=\"project\"={f['cards']} 但 data-index 最大+1={f['cards_index']}"
        )
    # 2) CE-09 的 expected 必须等于实际卡数
    if f["ce09"] != f["cards"]:
        problems.append(f"  eval/cases.jsonl CE-09 expected={f['ce09']}，实际卡数={f['cards']}")

    # 3) README 散文/代码块里的数字必须等于事实
    text = _read(README)
    for name, expected, pattern, hint in checks(f):
        m = re.search(pattern, text)
        if not m:
            problems.append(f"  {name}: README 里找不到「{hint}」")
            continue
        got = next((g for g in m.groups() if g), None)
        if got != expected:
            line = text[: m.start()].count("\n") + 1
            problems.append(f"  {name}: README.md:{line} 写 {got}，实测 {expected}")

    if problems:
        print("check_numbers: FAIL")
        for p in problems:
            print(p)
        return 1

    print("check_numbers: PASS")
    print(
        "  cards=%s cases=%s filters=%s tags=%s media=%s vars=%s"
        % (f["cards"], f["cases"], f["filters"], f["tags"], f["media"], f["vars"])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

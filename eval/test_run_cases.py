#!/usr/bin/env python3
"""run_cases.py 的单测：题库加载、比较口径、三种 mode 的边界。

为什么要有：验收题库本身是代码，改错它比改错站点更隐蔽——题全绿只说明
「断言这么写」，不说明「断言写得对」。这里钉住 runner 的判定语义，五问
2026-12-04 的待办第 2 条。

跑法：python3 eval/test_run_cases.py -v
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_cases  # noqa: E402


def _row(**kw):
    base = {"id": "T-1", "axis": "t", "question": "q", "expected": "1",
            "mode": "expr", "verify": "result = 1", "source": "t"}
    base.update(kw)
    return base


class LoadCasesTests(unittest.TestCase):
    def _write(self, text: str) -> Path:
        d = tempfile.mkdtemp()
        p = Path(d) / "cases.jsonl"
        p.write_text(text, encoding="utf-8")
        return p

    def test_blank_and_comment_lines_are_skipped(self):
        p = self._write("\n// 注释\n" + json.dumps(_row()) + "\n")
        self.assertEqual(len(run_cases.load_cases(p)), 1)

    def test_missing_file_exits_2(self):
        with self.assertRaises(SystemExit) as cm:
            run_cases.load_cases(Path("/nonexistent/cases.jsonl"))
        self.assertEqual(cm.exception.code, 2)

    def test_malformed_json_exits_2(self):
        with self.assertRaises(SystemExit) as cm:
            run_cases.load_cases(self._write("{oops}\n"))
        self.assertEqual(cm.exception.code, 2)

    def test_missing_field_exits_2(self):
        row = _row()
        del row["source"]
        with self.assertRaises(SystemExit) as cm:
            run_cases.load_cases(self._write(json.dumps(row) + "\n"))
        self.assertEqual(cm.exception.code, 2)

    def test_duplicate_id_exits_2(self):
        text = json.dumps(_row()) + "\n" + json.dumps(_row()) + "\n"
        with self.assertRaises(SystemExit) as cm:
            run_cases.load_cases(self._write(text))
        self.assertEqual(cm.exception.code, 2)

    def test_real_cases_have_unique_ids(self):
        rows = run_cases.load_cases(run_cases.CASES)
        self.assertGreaterEqual(len(rows), 30)
        self.assertEqual(len({r["id"] for r in rows}), len(rows))


class CmpValueTests(unittest.TestCase):
    def test_int_matches_integral_float_string(self):
        self.assertEqual(run_cases.cmp_value(14, "14.0"), (True, "14"))

    def test_float_compares_numerically(self):
        self.assertTrue(run_cases.cmp_value(2.0, "2")[0])

    def test_string_path_does_not_truncate_decimals(self):
        # AGENTS.md 第 10 条：字符串路径若把 "2.0" 剔标点成 "20" 就会误判。
        self.assertFalse(run_cases.cmp_value("2.0", "2")[0])
        self.assertTrue(run_cases.cmp_value("2.0", "2.0")[0])

    def test_bool_is_not_numeric(self):
        self.assertTrue(run_cases.cmp_value(True, "true")[0])
        self.assertFalse(run_cases.cmp_value(True, "1")[0])

    def test_float_uses_absolute_tolerance(self):
        self.assertTrue(run_cases.cmp_value(0.1 + 0.2, "0.3")[0])

    def test_non_numeric_expected_fails_closed(self):
        self.assertFalse(run_cases.cmp_value(14, "fourteen")[0])


class RunCaseModeTests(unittest.TestCase):
    def test_expr_mode(self):
        self.assertTrue(run_cases.run_case(_row(verify="result = 1"))[0])

    def test_expr_mode_exception_is_failure_not_crash(self):
        ok, detail = run_cases.run_case(_row(verify="result = 1/0"))
        self.assertFalse(ok)
        self.assertIn("ZeroDivisionError", detail)

    def test_raises_mode_checks_type_name(self):
        row = _row(mode="raises", expected="KeyError", verify="{}['x']")
        self.assertTrue(run_cases.run_case(row)[0])
        row["expected"] = "TypeError"
        self.assertFalse(run_cases.run_case(row)[0])

    def test_doc_mode_hit_and_miss(self):
        self.assertTrue(run_cases.run_case(_row(mode="doc", expected="hit",
                                              verify=r"README.md::验收题库"))[0])
        ok, detail = run_cases.run_case(_row(mode="doc", verify=r"README.md::不存在的串xyz"))
        self.assertFalse(ok)
        self.assertIn("未命中", detail)

    def test_doc_mode_refuses_path_outside_repo(self):
        # 2026-12-04 实测过 ../AGENTS.md 可读；必须挡在"读"之前。
        ok, detail = run_cases.run_case(_row(mode="doc", verify=r"../AGENTS.md::## 铁律"))
        self.assertFalse(ok)
        self.assertIn("越界路径", detail)

    def test_doc_mode_missing_file(self):
        ok, detail = run_cases.run_case(_row(mode="doc", verify="eval/no-such.md::x"))
        self.assertFalse(ok)
        self.assertIn("文件不存在", detail)

    def test_unknown_mode_fails_closed(self):
        ok, detail = run_cases.run_case(_row(mode="mystery"))
        self.assertFalse(ok)
        self.assertIn("未知 mode", detail)


if __name__ == "__main__":
    unittest.main()

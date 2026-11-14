# 验收与回归入口。全部命令都在仓库根执行，不依赖已安装的包。
PY ?= python3

.PHONY: help test eval gate clean

help:
	@echo "make test   —— 跑验收题库（eval/cases.jsonl，20 条）"
	@echo "make eval   —— 同 test，别名"
	@echo "make gate   —— 跑 test 并落盘 eval/run-report.json（按 axis 归因）"
	@echo "make clean  —— 删掉 run-report.json"

test:
	$(PY) eval/run_cases.py

eval: test

gate: test
	$(PY) eval/run_cases.py --save

clean:
	rm -f eval/run-report.json

---
applyTo: "lhb/**,tests/**,packaging/**,research/**"
---

- 主程序 `lhb/`、`tests/`、`packaging/` 只使用 Python 3.10+ 标准库，不新增 pip 依赖。
- `research/probability/` 的 worker 可使用 Python 3.14 与 numpy、pandas、lightgbm。
- 时间统一使用 `config.now_cn()`、`today_cn()`、`iso_now()`，不要依赖本机时区。
- `lhb/holdings_ocr.py` 的 `_PS_SCRIPT` 必须保持纯 ASCII。
- 按 `docs/ai/FEATURE_INDEX.md` 定位模块和测试，修改后运行全量 unittest。

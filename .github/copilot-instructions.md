# GitHub Copilot 项目说明

本项目的完整 AI 协作上下文在仓库根目录的 `AGENTS.md`（架构、命令、API、约定、易踩坑、本次会话全部改动）。

开始改代码前先读 `AGENTS.md` 的 §0、§1、§2。要点：

- 主程序只用 Python 3.10+ 标准库；前端是 `web/app.js` 原生 JS 单文件（无构建步骤）。
- 改动后跑 `python -m unittest discover -s tests -q`（69 tests）与 `node --check web\app.js`。
- 时间统一北京时间 UTC+8；`lhb/holdings_ocr.py` 的 `_PS_SCRIPT` 必须纯 ASCII。
- 不要提交 `data/access_token.txt`、`data/holdings.json`、日志、`build/`、`release/`。

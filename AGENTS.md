# AGENTS.md — 龙虎游资成本雷达

> 所有 AI 工具先读本文件。这里只保留每次必须知道的约束；不要把它重新扩成项目百科。

## 项目

本机运行的 A 股龙虎榜研究工具：Python 标准库 HTTP 服务 + 原生 JS 单页前端 + SQLite。核心链路为东方财富龙虎榜采集、每日同步、知名游资席位匹配、FIFO/净额加权成本估算和网页展示。

## 接续协议

1. 开始任何任务前先读 `docs/ai/HANDOFF.md`，以其中“下一步”和“风险与待确认”为准，不要重新询问已经记录的约束。
2. 任务结束前替换过期交接内容，运行 `python scripts\handoff.py check`。
3. 验证通过且工作区只包含本任务改动时，运行 `python scripts\handoff.py checkpoint --message "handoff: <摘要>" --push`，让其他设备只需 `git pull` 即可继续。若存在无关改动、敏感文件或推送失败，不提交并明确报告原因。

## 必须遵守

1. 中文回复，UI 与文档使用中文。
2. 主程序仅用 Python 3.10+ 标准库，不新增 pip 依赖。`research/probability` 例外，仅 worker 使用 `py -3.14` 与 numpy/pandas/lightgbm。
3. 前端是 `web/app.js` 原生 JS 单文件，无 npm、构建步骤或外部库。动态文本必须用 `esc()`，属性值用 `attr()`。
4. 时间固定北京时间 UTC+8，使用 `config.now_cn()` / `today_cn()` / `iso_now()`。
5. `lhb/holdings_ocr.py` 的 `_PS_SCRIPT` 必须是纯 ASCII。
6. 需要跨设备同步的本机数据（当前包括 `data/lhb_radar.db` 与经用户授权同步的 `data/holdings.json`）随任务提交并推送；绝不提交 `data/access_token.txt`、日志、数据库 WAL/SHM、`build/`、`release/`。
7. 不要整文件加载 `web/app.js`、`analytics.py` 等大文件；先用 `rg` 按函数名定位，再读命中附近代码。
8. 修复要带针对性测试；完成后至少运行单元测试和 `node --check web\app.js`。涉及前端、服务启动或打包时按验证文档补做冒烟测试。
9. 不在本文件追加会话日志。稳定事实写入架构或功能索引，已完成事项写入 `CHANGELOG.md`，当前状态写入 `STATE.md`。

## 按需读取

| 何时读取 | 文件 |
| --- | --- |
| 每次接续或开始任务 | [实时交接](docs/ai/HANDOFF.md) |
| 先定位任务涉及的文件、函数和测试 | [功能索引](docs/ai/FEATURE_INDEX.md) |
| 跨模块修改、API、数据库或架构问题 | [架构](docs/ai/ARCHITECTURE.md) |
| 运行测试、重启服务、浏览器冒烟、打包 | [验证](docs/ai/VERIFY.md) |
| 接续开发前了解当前状态与已知问题 | [当前状态](docs/ai/STATE.md) |
| 需要历史背景 | [更新日志](CHANGELOG.md) |

只读与当前任务相关的章节。不要默认读取 `docs/archive/`、历史对话、`README.md`、数据库或运行日志。

## 工作流程

1. 读取实时交接，再用功能索引和 `rg` 定位代码，确认现有模式与测试。
2. 做最小范围修改，不顺手重构无关代码。
3. 运行对应测试和语法检查；前端改动按 `docs/ai/VERIFY.md` 做浏览器冒烟。
4. 更新实时交接；行为、入口或状态变化时再更新 `FEATURE_INDEX.md`、`STATE.md` 或 `CHANGELOG.md` 中真正受影响的一份。
5. 跨电脑接续或整理 AI 上下文时使用 `$cross-computer-dev`；Skill 源码位于 `.codex/skills/cross-computer-dev/`。

# 验证与运行

## 环境

- 主程序：Python 3.10+，只用标准库。
- 前端语法检查：Node.js。
- Windows 打包与研究 worker：Python 3.14，另有 PyInstaller、Pillow、numpy、pandas、lightgbm。
- 持仓 OCR 只在 Windows 10/11 可用。

若 `python` 不可用，先找实际解释器：

```powershell
Get-Command python,py -ErrorAction SilentlyContinue
py -0p
```

新电脑没有 `data/` 运行数据时，单元测试仍应通过；需要完整页面数据时再启动服务同步。不要为了测试复制真实持仓或配对码。

## 跨电脑实时接续

其他设备只需拉取同一分支：

```powershell
git pull
```

打开 Agent 后，项目根规则会要求先读 `docs/ai/HANDOFF.md`，无需重新解释任务。当前项目不要求其他设备安装全局 Skill；Skill 只是可复用的上下文搭建工具。

开始任务前可查看交接与 Git 状态：

```powershell
python scripts\handoff.py show
```

任务结束前检查交接内容：

```powershell
python scripts\handoff.py check
```

验证通过且工作区只有本任务改动时，创建并推送跨设备检查点：

```powershell
python scripts\handoff.py checkpoint --message "handoff: 简要说明" --push
```

`checkpoint` 会更新元数据、暂存全部非忽略改动、提交并推送当前分支。出现无关改动、疑似秘密文件、未配置上游或推送失败时会停止；不要把个人运行数据强行加入 Git。

## 通用 Skill

新项目优先在 GitHub 使用模板 [`yuanbugai/painless-cross-agent-dev`](https://github.com/yuanbugai/painless-cross-agent-dev)，或在 clone 后运行其 `scripts/bootstrap_project.py`。已有项目再用本 Skill 迁移，避免重复搭建协议。

新电脑首次 clone 后安装通用 Skill；`auto` 会安装到 Codex，并在检测到 Claude Code 配置时同步安装：

```powershell
python .codex\skills\cross-computer-dev\scripts\install_skill.py
```

安装后新开 Codex 会话即可通过 `$cross-computer-dev` 在其他项目复用。仓库上下文是否仍符合体积和链接约束，可用内置审计检查：

```powershell
python .codex\skills\cross-computer-dev\scripts\audit_context.py --strict
```

Skill 安装位置为 `$CODEX_HOME/skills/cross-computer-dev`（默认 `~/.codex/skills/cross-computer-dev`）和 `~/.claude/skills/cross-computer-dev`。可用 `--target codex|claude|all` 显式选择。

## Agent 任务完成通知

Windows 上可让 Codex 在每轮任务完成后发送系统通知。通知标题包含项目名，正文使用最终回复摘要，因此正在查看其他会话或页面时也能收到提示。

新电脑首次 clone 后安装：

```powershell
python scripts\install_agent_notifier.py
```

安装器会把通知脚本复制到 `$CODEX_HOME\notifications\notify-turn-complete.ps1`，并幂等写入 `$CODEX_HOME\config.toml` 顶层 `notify`。若 `python` 别名不可用，使用机器上的实际 Python 3.10+ 解释器。

安装后需要让 Codex 宿主重新读取配置：VS Code 中执行 `Developer: Reload Window`，CLI 则新开一个 `codex` 进程。正在运行的扩展宿主或 CLI 会话不会热更新 `notify`。可先手动验证系统通知：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .codex\notifications\notify-turn-complete.ps1 -Test
```

新版 Codex 会把 `agent-turn-complete` 与 JSON 作为多个参数传给 `notify`，通知脚本同时兼容事件名加 JSON、单独 JSON 和仅事件名三种形式。

如果完成事件包含有效 `thread-id`，Toast 主体和“打开任务会话”按钮都会使用 `vscode://openai.chatgpt/local/<thread-id>`。点击通知应复用现有 VS Code 窗口并导航到原任务，而不是启动空白窗口。可先直接验证扩展深链接：

```powershell
Start-Process "vscode://openai.chatgpt/local/<thread-id>"
```

再使用实际任务 ID 触发一条通知并点击：

```powershell
$payload = '{"type":"agent-turn-complete","thread-id":"<thread-id>","cwd":"E:\\longhu_rader","last-assistant-message":"点击通知打开原任务。"}'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .codex\notifications\notify-turn-complete.ps1 -PayloadJson $payload
```

缺失或格式无效的 `thread-id` 会被忽略，通知仍会发送但不会附带会话跳转。

Windows 专注助手、勿扰模式或关闭系统通知会拦截弹窗。通知失败不会影响任务结果，错误记录到 `%TEMP%\codex-task-notifier.log`。

## Codex 多面板并行

需要同时查看多个任务时，不要反复切换侧边栏会话。执行命令面板中的 `Codex: New Codex Agent`（命令 ID：`chatgpt.newCodexPanel`），每次都会在编辑器区域创建一个独立 Codex Chat 面板。

用 `Ctrl+\` 拆分编辑器组，再把不同的 Codex 面板拖到并排的组中，即可同时查看多个任务的实时进度。需要更多面板时继续拆分，或在目标编辑器组中再次执行 `Codex: New Codex Agent`。

## 基础检查

```powershell
python -m unittest discover -s tests -q
node --check web\app.js
```

只改文档时至少检查 Markdown 链接和 `git diff --check`。改 Python、JS、模板或数据契约时运行全量测试与 JS 语法检查。

## 按改动选择测试

| 改动 | 优先测试 |
| --- | --- |
| 成本模型、同步去重 | `test_cost_models.py`、`test_sync_selection.py` |
| 技术指标、K 线、本地缓存 | `test_technical.py`、`test_local_kline.py` |
| 行情、资金流、分时、异动 | `test_quotes.py`、`test_fundflow.py`、`test_intraday.py`、`test_intraday_market.py` |
| 买卖提示、持仓 | `test_trade_signals.py`、`test_portfolio.py` |
| OCR | `test_holdings_ocr.py`；另在 Windows 真机测截图 |
| LAN、启动、概率 | `test_lan_auth.py`、`test_app_startup.py`、`test_live_probability.py` |
| 个股日聚合 | `test_stock_lhb_daily.py` |

单文件示例：

```powershell
python -m unittest tests.test_technical -v
```

## 启动源码服务

使用其他端口验证，避免影响正在运行的服务：

```powershell
python app.py --no-browser --quiet --port 8793
Invoke-RestMethod http://127.0.0.1:8793/api/health
```

常用模式：

```powershell
python app.py --local --no-browser --quiet
python app.py --lan
python app.py --sync-once
```

需要重启自己启动的服务时，只结束确认属于当前工作区的 PID。不要无条件结束机器上的所有 `python.exe`。

## 前端浏览器冒烟

前端没有自动化框架。涉及页面结构、事件、轮询或 K 线时，用 headless Edge + CDP：

1. 启动服务到验证端口，例如 8793。
2. 启动 Edge：

```powershell
& 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' `
  --headless=new --disable-gpu --no-first-run `
  --remote-debugging-port=9350 `
  --user-data-dir="$PWD\build\edge-tmp" about:blank
```

3. 从 `http://127.0.0.1:9350/json/list` 取得 `webSocketDebuggerUrl`，通过 Node WebSocket 发送 `Page.navigate`、`Runtime.evaluate`、`Page.captureScreenshot`。
4. 验证关键元素存在、数量、文本以及点击/输入后的状态；截图确认无重叠和空白。
5. 结束自己启动的 Edge 进程并删除临时 profile、脚本和截图。

常用检查：

```javascript
document.querySelector("#stock-list-body")
document.querySelector(".stock-filter-bar")
document.querySelector("#stock-kline-slot .kline-block")
document.querySelector(".kline-seat-pop")
```

## 打包验证

Windows 便携包：

```powershell
py -3.14 packaging\build_windows.py
```

然后必须运行包内程序，而不是只验证源码：

```powershell
release\LonghuRadar-Windows\LonghuRadar.exe --local --no-browser --quiet --port 8793
Invoke-RestMethod http://127.0.0.1:8793/api/stocks/600719/extra
```

确认：

- 包内 `web/app.js` 包含本次前端改动。
- 关键 API 返回 `technical.chart`、`fund_flow_daily`、`lhb_daily`。
- 涉及 OCR 时，用包内 exe 实测 Windows OCR。
- 不覆盖或污染真实 `data/holdings.json`。
- 更新 `release/README.txt` 与 `release/SHA256SUMS.txt`。

跨平台源码包：

```powershell
python packaging\build_cross_platform.py
```

检查压缩包包含预期脚本、模型与文档，不包含秘密数据和运行日志。

## 提交前

```powershell
git diff --check
git status --short
```

确认暂存区没有 `data/access_token.txt`、日志、数据库 WAL/SHM、`build/` 或 `release/`；`data/holdings.json` 仅在用户已授权同步持仓时纳入暂存区。

# 当前工作交接

> 这是跨电脑、跨 Agent 的实时工作记忆。开始任务前先读，结束任务前替换过期内容，不要追加聊天流水账。

<!-- HANDOFF_META_START -->
- 更新时间: 2026-12-19T07:32:33Z
- 分支: `main`
- 基线提交: `1ab0b841c449`
- 快照包含变更: `.codex/notifications/notify-turn-complete.ps1`, `CHANGELOG.md`, `docs/ai/FEATURE_INDEX.md`, `docs/ai/HANDOFF.md`, `docs/ai/STATE.md`, `docs/ai/VERIFY.md`, `scripts/install_agent_notifier.py`, `tests/test_agent_notifier.py`
<!-- HANDOFF_META_END -->

## 当前目标

为 Codex Agent 增加任务完成后的后台通知，用户在其他会话或页面时也能及时知道任务已经结束。

## 当前状态

实现、本机安装和验证均已完成。新开的 Codex 会话会加载用户级 `notify` 命令，后续每轮任务结束自动发送 Windows 系统通知。

## 用户意图与约束

- 任务完成后必须主动通知用户，不依赖用户停留在当前会话。
- 通知应包含项目名和最终回复摘要，不自动切换或抢占当前页面。
- 仓库方案必须可复现，不能只改本机配置。
- 保留其他会话已经提交的跨电脑协作改动，不覆盖或回退。

## 已完成

- 新增 `.codex/notifications/notify-turn-complete.ps1`，读取 Codex 完成事件并显示 Windows Toast，失败时回退到 NotifyIcon。
- 新增 `scripts/install_agent_notifier.py`，复制通知脚本并幂等写入 `$CODEX_HOME\config.toml` 顶层 `notify`。
- 已在本机安装到 `C:\Users\1\.codex\notifications\notify-turn-complete.ps1`，并更新 `C:\Users\1\.codex\config.toml`。
- 新增 `tests/test_agent_notifier.py`，并更新 `VERIFY.md`、`FEATURE_INDEX.md`、`STATE.md` 和 `CHANGELOG.md`。

## 关键决策

- 使用 Codex 官方每轮完成回调 `notify`，而不是依赖模型在回复中记得提醒。
- 安装到用户级 `$CODEX_HOME`，确保同一台电脑上的其他项目和会话也能生效。
- 通知脚本保持纯 ASCII，中文标题通过 UTF-8 Base64 解码，避免 Windows PowerShell 5.1 的源码编码问题。
- 配置写入前用 `tomllib` 校验，安装器重复运行保持幂等。

## 工作区变更

本任务新增 `.codex/notifications/notify-turn-complete.ps1`、`scripts/install_agent_notifier.py`、`tests/test_agent_notifier.py`，并更新验证、功能索引、状态、更新日志和本交接文件。

## 验证结果

- `python -m unittest tests.test_agent_notifier -v`：4 项通过。
- `python -m unittest discover -s tests -q`：74 项通过。
- `node --check web\app.js`：通过。
- `git diff --check`：通过。
- 安装器 `--dry-run` 和重复安装：均通过，第二次报告配置已是最新。
- `C:\Users\1\.codex\config.toml`：TOML 解析通过，顶层 `notify` 只有一条。
- 仓库脚本与本机安装副本 SHA-256 一致。
- PowerShell `-Test`：成功发送系统测试通知，退出码 0。
- 独立 `codex exec --ephemeral` 单轮会话成功完成，未产生新的通知器错误日志。
- `codex doctor --summary --ascii`：配置加载成功，无失败项。

## 下一步

用户需要新开一个 Codex 会话加载通知配置。后续任意会话完成一轮任务时，应收到带项目名和最终回复摘要的 Windows 系统通知。

其他设备拉取本仓库后运行：

```powershell
python scripts\install_agent_notifier.py
```

然后新开会话。

## 风险与待确认

- 已运行的 Codex 会话不会热更新 `notify`，必须新开会话或重启客户端。
- Windows 专注助手、勿扰模式或关闭系统通知会拦截弹窗；通知失败只写入 `%TEMP%\codex-task-notifier.log`，不会影响任务结果。
- 当前 `python` 别名不可用，本机验证使用 Python 3.15；其他设备需使用 Python 3.10+。

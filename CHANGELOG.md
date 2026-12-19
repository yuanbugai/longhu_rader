# 更新日志（Changelog）

本文件记录龙虎游资成本雷达的版本维护变更，格式参考 Keep a Changelog，版本号遵循语义化版本。

## [未发布] - 2026-12-19

### 新增

- 新增 Codex Agent 任务完成通知：每轮结束显示项目名与最终回复摘要，正在查看其他会话或页面时也能收到 Windows 系统通知。
- 新增 `scripts/install_agent_notifier.py`，可幂等复制通知脚本并写入用户级 `notify` 配置。

### 文档

- 将约 35 KB 的 `AGENTS.md` 拆分为精简常驻入口和 `docs/ai/` 按需文档，新增架构、功能索引、验证和当前状态文档。
- 为 Claude Code、Gemini CLI、Cursor、GitHub Copilot 提供统一的短入口和路径级规则，避免复制完整上下文。
- 将早期会话记录和历史对话移入 `docs/archive/`，避免默认加载。
- 新增通用 `$cross-computer-dev` Skill、跨电脑安装脚本和上下文审计脚本。
- 新增实时 `HANDOFF.md` 和 Git checkpoint 协议，其他设备拉取后可由任意 Agent 自动接续当前任务。
- 发布公共 GitHub Template `yuanbugai/painless-cross-agent-dev`，内置跨 Agent 入口、上下文分层、首次项目自举、统一验证、可选持续部署、Dependabot 和每周模板同步。
- `$cross-computer-dev` Skill 默认推荐使用该基项目；新项目无需在目标设备预装 Skill，派生项目会自动同步通用托管文件。
- Skill 安装器新增 Claude Code 支持，可自动安装到 Codex 与检测到的 Claude Code 配置目录，并支持 `--target codex|claude|all`。

### 测试

- 本地 K 线测试改为自建临时缓存数据，不再依赖本机被 Git 忽略的研究文件，保证新克隆可直接运行。
- 新增 `tests/test_agent_notifier.py`，覆盖顶层配置写入、幂等更新和 PowerShell 通知内容生成；全量单元测试 74 项通过。

## [1.1.0] - 2026-12-18

### 修复

- 本地服务重复启动时，若默认端口 8765 已被同版本龙虎雷达占用，不再报 `[WinError 10048]` 启动失败；改为检测本机 `/api/health`，确认是同版本实例后复用现有服务并打开页面（`--no-browser` 时仅输出服务地址），不结束任何占用端口的进程。

### 测试

- 新增 `tests/test_app_startup.py`，覆盖端口冲突时复用已运行服务的行为。
- `python -m unittest discover -s tests -q`：70 项测试通过。
- `node --check web\app.js`：通过。

### 文档

- 在 `AGENTS.md` 记录本次启动冲突修复与测试数量更新。

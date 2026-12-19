# 当前工作交接

> 这是跨电脑、跨 Agent 的实时工作记忆。开始任务前先读，结束任务前替换过期内容，不要追加聊天流水账。

<!-- HANDOFF_META_START -->
- 更新时间: 2026-12-19T07:05:50Z
- 分支: `main`
- 基线提交: `0fe011881ea1`
- 快照包含变更: `.codex/skills/cross-computer-dev/SKILL.md`, `.codex/skills/cross-computer-dev/agents/openai.yaml`, `.codex/skills/cross-computer-dev/references/agent-entrypoints.md`, `.codex/skills/cross-computer-dev/references/context-pack.md`, `.codex/skills/cross-computer-dev/scripts/audit_context.py`, `.codex/skills/cross-computer-dev/scripts/handoff.py`, `.codex/skills/cross-computer-dev/scripts/install_skill.py`, `.cursor/rules/project.mdc`, `.cursorrules`, `.github/copilot-instructions.md`, `.github/instructions/python.instructions.md`, `.github/instructions/web.instructions.md`, `.gitignore`, `AGENTS.md`, `CHANGELOG.md`, `CLAUDE.md`, `GEMINI.md`, `README.md`, `docs/ai/ARCHITECTURE.md`, `docs/ai/FEATURE_INDEX.md` 等 30 个文件
<!-- HANDOFF_META_END -->

## 当前目标

建立跨电脑、跨 Agent 的无痛项目接续：代码、当前任务、关键决策、验证结果和下一步全部进入仓库；其他设备拉取后，由项目入口自动引导继续开发。

## 当前状态

已完成并形成可拉取检查点。其他设备拉取后，Agent 可从本文件直接恢复当前项目状态和后续工作方式。

## 用户意图与约束

- 换设备后只拉取项目，不需要手动配置 Agent 或重新解释项目。
- Codex、Claude、Gemini、Cursor、Copilot 及其他能读取仓库说明的 Agent 都应适用。
- 尽量复刻当前开发状态，包括目标、决策、改动、验证和下一步。
- 不提交访问令牌、真实持仓、日志、数据库临时文件或无关用户改动。

## 已完成

- 根 `AGENTS.md` 已拆成精简入口，架构、功能索引、验证和状态分别按需读取。
- 各 Agent 入口已统一指向根规则。
- 通用 `$cross-computer-dev` Skill 已创建并安装。
- 实时交接脚本 `scripts/handoff.py` 已加入项目，并验证初始化、快照、完整性检查、提交和敏感文件拒绝。
- 根规则已强制每次任务先读并结束前更新实时交接。

## 关键决策

- 原始聊天线程无法跨厂商原样迁移，因此采用模型无关的仓库内工作记忆。
- `HANDOFF.md` 保存当前任务，`STATE.md` 保存项目状态，`CHANGELOG.md` 保存历史。
- 未提交或未推送的内容无法被其他设备获取，因此验证通过后使用 Git checkpoint 作为传输边界。

## 工作区变更

本次检查点包含上下文分层、各 Agent 入口、通用 Skill、独立 K 线测试夹具和实时交接协议。精确文件列表、分支与基线提交由 `snapshot` 自动写入上方元数据。

## 验证结果

- `python -m unittest discover -s tests -q`：70 项通过。
- `node --check web\app.js`：通过。
- `scripts/handoff.py check`：通过。
- 上下文审计：0 错误，0 警告。
- Skill 官方校验：通过；仓库源码与本机安装副本一致。
- 临时 Git 仓库测试：checkpoint 成功；修改 `.env` 时敏感文件保护成功阻止提交。

## 下一步

其他设备只需执行 `git pull` 并打开项目；Agent 读取根规则和本文件后即可接续。开始用户的新任务前，先用功能索引定位相关代码，并在任务完成后更新本文件。

## 风险与待确认

- 无法把私有聊天原文无损迁移到其他厂商的模型；交接文件只保留可执行工作状态。
- 自动 checkpoint 只能同步已经纳入 Git 且允许提交的内容，秘密和个人运行数据仍必须留在本机。
- 当前开发机的 `python` 别名不可用，验证使用了机器上已有的 Python 3.15 解释器；其他设备需保证有 Python 3.10+ 可用解释器。

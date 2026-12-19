# 当前工作交接

> 这是跨电脑、跨 Agent 的实时工作记忆。开始任务前先读，结束任务前替换过期内容，不要追加聊天流水账。

<!-- HANDOFF_META_START -->
- 更新时间: 2026-12-19T07:27:02Z
- 分支: `main`
- 基线提交: `1b75151adb7a`
- 快照包含变更: `.codex/skills/cross-computer-dev/SKILL.md`, `.codex/skills/cross-computer-dev/agents/openai.yaml`, `.codex/skills/cross-computer-dev/references/context-pack.md`, `CHANGELOG.md`, `README.md`, `docs/ai/HANDOFF.md`, `docs/ai/STATE.md`, `docs/ai/VERIFY.md`
<!-- HANDOFF_META_END -->

## 当前目标

发布可复用的“无痛跨设备、跨 Agent、跨模型开发基项目”，并将本项目的 `$cross-computer-dev` Skill 切换到该模板，供后续所有项目直接复用。

## 当前状态

基项目已发布并标记为 GitHub Template，远端工作流验证通过；本项目的 Skill、入口说明和交接记录已完成更新，并随本检查点推送到远端。

## 用户意图与约束

- 后续其它项目也要沿用同一套流程，不再逐项目手工搭建。
- 从基项目创建的仓库无需安装全局 Skill；任何设备拉取后由仓库内入口自动接续。
- Codex、Claude Code、Gemini CLI、Cursor、Copilot、Cline、Roo、Windsurf、Continue、Aider、Junie 等 Agent 都应通过薄入口读取同一套仓库规则。
- 不同厂商无法原样迁移私有聊天线程，必须迁移可执行的项目状态、决策、验证和下一步。
- 不提交访问令牌、真实持仓、日志、数据库临时文件、构建产物或无关用户改动。

## 已完成

- 创建并推送公共 GitHub Template：`https://github.com/yuanbugai/painless-cross-agent-dev`，默认分支 `main`，已启用 template 仓库和主题标签。
- 基项目包含精简 `AGENTS.md`、各 Agent 薄入口、`docs/ai/` 分层文档、实时交接与 checkpoint、上下文审计、首次项目自举、统一验证入口、可选持续部署和模板同步脚本。
- 基项目已配置 `Verify`、`Deploy`、`Template Sync` 工作流和 Dependabot；最新工作流均通过，已被手动升级取代的两个 Dependabot PR 已关闭。
- 派生项目每周自动同步基项目的通用入口与托管脚本，不覆盖业务代码、架构、功能索引、验证逻辑或部署逻辑。
- 本项目 `$cross-computer-dev` Skill 已默认指向该基项目，并重新安装到本机 Codex；仓库源码与安装副本哈希一致。
- 本项目的 `README.md`、`docs/ai/VERIFY.md`、`STATE.md` 和 `CHANGELOG.md` 已补充基项目入口与协作约定。

## 关键决策

- 基项目是通用协作协议的单一来源；派生仓库自带完整规则和脚本，不依赖目标设备预装 Skill。
- `HANDOFF.md` 保存当前任务，`STATE.md` 保存项目快照，架构与功能索引保存稳定事实，`CHANGELOG.md` 保存历史。
- Git checkpoint 是跨设备传输边界；验证通过且没有敏感或无关改动时才自动提交并推送。
- 自动模板同步只更新 `.painless-template.json` 中列出的通用托管文件，避免覆盖项目专属逻辑。
- 持续部署默认安全跳过，只有配置 `DEPLOY_COMMAND` 或项目专属部署脚本后才执行。

## 工作区变更

本检查点更新 `$cross-computer-dev` Skill、项目入口与交接文档；精确文件列表、分支与基线提交由 `snapshot` 自动写入上方元数据。

## 验证结果

- 基项目 `scripts/verify.py`：上下文审计 0 错误、0 警告，交接检查通过。
- 基项目 `scripts/sync_template.py --check`：基项目模式下安全跳过。
- GitHub API：模板仓库 `is_template=true`，开放 PR 为 0，最新 `Verify`、`Deploy` 工作流通过，手动 `Template Sync` 曾通过。
- Skill 源码与本机安装副本 SHA-256 一致。
- 本项目文档与 Skill 更新后：上下文审计 `0 errors, 0 warnings`，交接检查通过，`git diff --check` 通过。

## 下一步

新项目在 GitHub 点击 `Use this template` 或直接 clone `painless-cross-agent-dev`；首次打开时由 Agent 运行 `scripts/bootstrap_project.py` 并替换模板文档。已有项目继续使用 `$cross-computer-dev` 迁移；日常开发只需 `git pull`，由仓库规则自动完成上下文恢复、验证和 checkpoint。

## 风险与待确认

- 无法把私有聊天原文无损迁移到其他厂商的模型；交接文件只保留可执行工作状态。
- 自动 checkpoint 只能同步已经纳入 Git 且允许提交的内容，秘密和个人运行数据仍必须留在本机。
- 持续部署需要项目确定目标环境后配置 `DEPLOY_COMMAND` 或专属部署脚本；未配置前不会执行外部部署。
- 当前开发机的 `python` 别名不可用，验证使用机器上已有的 Python 3.15 解释器；其他设备需保证有 Python 3.10+ 可用解释器。

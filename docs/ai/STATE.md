# 当前状态

> 当前快照，不是流水账。发生里程碑变化时替换相关内容。

- 最近验证：2026-12-19
- 版本：`1.1.0`
- 基线：主程序单元测试 74 项；前端 `node --check web\app.js` 通过。
- 当前阶段：公共 GitHub Template `yuanbugai/painless-cross-agent-dev` 已发布并启用；本项目 `$cross-computer-dev` Skill 已默认使用该模板，后续项目可直接复用整套跨设备协作协议。

## 已完成能力

- 龙虎榜同步、知名游资匹配、FIFO/净额加权/买入加权成本估算。
- 热门股、席位、每日记录、方法页和个股/席位抽屉。
- 日K、均线/MACD、资金流、龙虎榜席位浮窗、分时和盘中异动。
- 盘中买卖提示、浏览器通知、我的持仓、Windows 持仓截图 OCR。
- LAN 配对、后台同步、实时概率 worker、Windows 便携包。
- 重复启动时复用同版本服务。
- Codex 每轮任务完成后会发送 Windows 系统通知，标题包含项目名，正文包含最终回复摘要；仓库提供可重复安装脚本。
- 通用跨电脑开发 Skill 已放入仓库，并安装到本机 Codex 与 Claude Code；安装器支持按 Agent 目标自动选择。
- 公共基项目包含各 Agent 薄入口、分层上下文、实时交接、自动 checkpoint、上下文审计、首次自举、CI、可选 CD、Dependabot 和每周模板同步。
- 当前任务通过 `HANDOFF.md` 和 Git checkpoint 跨电脑传递。

## 已知问题与限制

- OCR 仅支持 Windows 10/11；名称反查依赖外部搜索接口。
- Agent 完成通知仅支持 Windows 10/11；安装后需新开 Codex 会话加载，系统勿扰模式会抑制弹窗。
- 实时概率 worker 需要 Python 3.14 及第三方研究依赖，主程序不依赖它们。
- `technical.chart` 最多返回 90 根前复权日K。
- `web/app.js` 仍有旧绘图死代码，清理前需确认无引用。
- README 仍有部分旧描述与 API 摘要未同步，以 `ARCHITECTURE.md` 和代码为准。

## 建议下一步

1. 清理 `web/app.js` 旧绘图死代码，并做浏览器冒烟。
2. 同步 README 的 API、启动脚本和平台限制。
3. 为前端关键流程补一个可重复运行的轻量浏览器冒烟脚本。

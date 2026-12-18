# 更新日志（Changelog）

本文件记录龙虎游资成本雷达的版本维护变更，格式参考 Keep a Changelog，版本号遵循语义化版本。

## [1.1.0] - 2026-12-18

### 修复

- 本地服务重复启动时，若默认端口 8765 已被同版本龙虎雷达占用，不再报 `[WinError 10048]` 启动失败；改为检测本机 `/api/health`，确认是同版本实例后复用现有服务并打开页面（`--no-browser` 时仅输出服务地址），不结束任何占用端口的进程。

### 测试

- 新增 `tests/test_app_startup.py`，覆盖端口冲突时复用已运行服务的行为。
- `python -m unittest discover -s tests -q`：70 项测试通过。
- `node --check web\app.js`：通过。

### 文档

- 在 `AGENTS.md` 记录本次启动冲突修复与测试数量更新。

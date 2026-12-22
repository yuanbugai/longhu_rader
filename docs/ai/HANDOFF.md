# 当前工作交接

> 这是跨电脑、跨 Agent 的实时工作记忆。开始任务前先读，结束任务前替换过期内容，不要追加聊天流水账。

<!-- HANDOFF_META_START -->
- 更新时间: 2026-12-21T10:14:36Z
- 分支: `codex/today-feature-updates`
- 基线提交: `6f13e95a1134`
- 快照包含变更: `data/lhb_radar.db`, `lhb/holdings_ocr.py`, `lhb/holdings_review.py`, `lhb/limit_up.py`, `lhb/portfolio.py`, `lhb/web.py`, `tests/test_holdings_review.py`, `tests/test_portfolio.py`, `web/app.js`, `web/styles.css`
<!-- HANDOFF_META_END -->

## 当前目标

完成首页大盘提醒、股票详情资金流与交易所异动追踪，并将龙虎榜数据回看窗口扩大到 60 天、数据覆盖前移一个月；持仓行可打开个股详情，持仓均线穿越会弹窗播报，全市场盘中异动排除 ST 与创业板。

## 当前状态

- 既有打板页与仅名称/代码持仓功能已落地；持仓股票名称和代码可点击并复用 `open-stock` 导航打开个股详情；持仓页用实时价格与 MA5/MA10 比较新上穿/下破，并以持仓提醒方式播报；全市场盘口异动排除 ST、*ST、S*ST/SST 与创业板 300/301 代码，持仓盘口提醒不排除；当前工作区仍含多轮未提交改动，`data/lhb_radar.db` 为不可提交的本机运行数据。
- 本轮新增 `lhb/index_market.py`：东方财富拉取上证、深证、创业板、科创50指数；返回四指数等权综合状态，单指数 ±1.5% 快速波动、±2.5% 大幅波动提醒。
- 新增 `/api/market-status`（及 `/api/market-anomalies` 兼容路径），顶栏展示大盘状态与指数涨跌幅，进入新异动或综合状态变化时弹出可关闭提醒；15 秒轮询。
- Python 编译、JS 语法、23 项定向测试、`git diff --check` 通过；8793 独立服务健康检查成功，打板 API 返回六个池（当时各池 10–155 条），名称“中交”和拼音“zjfz”检索均返回匹配结果。真实浏览器冒烟尚未完成：Magpie Browser 未连接，需用户连接浏览器后再测交互与布局。
- `DEFAULT_LOOKBACK_DAYS` 与 meta 的 `lookback_days` 已改为 60，数据覆盖起点由 2026-11-16 提前到 2026-10-17；已执行 backfill，47 个交易日、3138 条个股主记录、22492 条席位记录入库，记录起点仍为 2026-12-16。
- 股票详情已新增东方财富交易所异常波动追踪卡片，展示公开异常波动/严重异动记录，暂无记录时显示空态。

## 用户意图与约束

- 中文 UI 与回复；上涨/偏强红色，下跌/偏弱绿色。
- 大盘状态及指数异动醒目显示在全局顶部，触发时必须有弹窗。
- 主程序 Python 3.10+ 标准库；原生 JS 单文件，动态文本用 `esc()`、属性值用 `attr()`。
- 不提交真实持仓、数据库运行变化、日志或构建产物。

## 已完成

- 新增 `lhb/index_market.py`、`tests/test_index_market.py` 和 `tests/test_stock_flow_signal.py`。
- 更新 `lhb/web.py` 路由、`web/app.js`、`web/index.html`、`web/styles.css`，并调整架构/功能/变更文档。
- `/api/stocks/{code}/extra` 新增 `current_fund_flow.signal`；现有资金流接口失败时不作方向判断。前端资金/涨跌提示跟随实时行情刷新。

## 关键决策

- 指数覆盖上证指数、深证成指、创业板指、科创50；四者等权平均只作为简化盘面状态，不代表官方市场广度指标。
- 首份行情只建立基线，后续新出现的单指数阈值异常或综合状态切换才弹窗，避免刷新页面立即重复告警。
- 市场异动弹窗使用独立根节点，不覆盖持仓编辑等已有模态框。

## 工作区变更

本轮涉及 `lhb/index_market.py`、`lhb/stock_unusual.py`、`lhb/config.py`、`lhb/web.py`、`tests/test_index_market.py`、`tests/test_stock_unusual.py`、`tests/test_sync_selection.py`、`web/app.js`、`web/index.html`、`web/styles.css`、`CHANGELOG.md`、`docs/ai/ARCHITECTURE.md`、`docs/ai/FEATURE_INDEX.md`、`docs/ai/HANDOFF.md`、`docs/ai/STATE.md`。`data/lhb_radar.db` 仍必须排除提交。

## 验证结果

- `python -m py_compile lhb/web.py lhb/fundflow.py lhb/index_market.py lhb/limit_up.py lhb/portfolio.py`、`node --check web/app.js`：通过。
- `python -m unittest tests.test_stock_flow_signal tests.test_index_market tests.test_fundflow tests.test_limit_up tests.test_portfolio tests.test_holdings_review -q`：23 项通过。
- 8793 独立服务 `/api/health` 返回正常；`/api/limit-up` 返回竞价、涨停、冲刺、连板、炸板、强势六个池；`/api/stock-search?q=中交` 与拼音 `zjfz` 均返回匹配项。
- `python -m py_compile lhb/stock_unusual.py lhb/web.py`、`node --check web/app.js`：通过；`python -m unittest tests.test_stock_unusual tests.test_stock_flow_signal tests.test_fundflow tests.test_intraday tests.test_index_market -q`：17 项通过。
- 8793 服务实测 `/api/stocks/002642/extra` 返回 `stock_unusual.items=[]` 正常空态；另以公开接口当前有记录的 920575 验证，返回已触发状态、偏离值、阈值和规则文本。服务已停止。
- `python -m unittest tests.test_sync_selection tests.test_cost_models tests.test_app_startup -q`：15 项通过；60 天回看边界测试已同步更新。
- backfill 实跑：2026-10-17 至 2026-12-22，47 个交易日、3138 条个股主记录、22492 条席位记录，275 只股票日K更新无错误；数据库最早交易日 2026-10-19，`coverage_start=2026-10-17`。
- 持仓行的股票名称和代码已改为可点击按钮，复用 `open-stock` 打开个股详情；新服务已在 8765 重启且 `/api/health` 正常，尚未手动点击验证页面。
- 新增 MA5/MA10 持仓穿越提醒与全市场异动 ST/创业板过滤；8765 健康检查和全市场异动过滤 API 冒烟通过。最近对本轮代码运行 52 项定向单测、`node --check web/app.js`、`git diff --check` 与 handoff 检查，均通过；均线弹窗未做手动浏览器交互验证。

## 下一步

1. 用户连接 Magpie Browser 后，验证持仓名称/代码点击打开详情及 MA5/MA10 穿越弹窗；不得编辑或提交真实持仓。
2. 完成大盘顶部显示/弹窗及个股资金提示的浏览器检查；按需补测接口异常路径。
3. 运行 `python scripts/handoff.py check`；提交/推送前排除数据库及其他敏感、无关改动，不可盲目使用全量暂存 checkpoint。

## 风险与待确认

- 东方财富指数 API 可能限流或字段变动；所有指数不可用时 API 失败，前端应保留重试。
- 阈值和状态分档是本项目观察口径，非官方市场风险评级。
- 之前全量测试的 7 项 `test_agent_notifier` 有本机 PowerShell UTF-8 解码错误，和本轮无关。

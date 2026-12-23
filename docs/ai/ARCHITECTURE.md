# 项目架构

> 稳定的系统结构和跨模块事实。任务定位先看 [功能索引](FEATURE_INDEX.md)，这里只读相关章节。

## 总览

- 运行形态：本机或局域网运行的 Python HTTP 服务、原生 JS 单页应用、SQLite 数据库。
- 主入口：`app.py` → `lhb.app.main()`。
- 前端：`web/index.html` 加载 `web/app.js`，样式位于 `web/styles.css`。
- 主程序不依赖第三方 Python 包；研究模型 worker 独立运行。
- 版本以 `lhb/__init__.py` 为准，当前为 `1.1.0`。

```text
东方财富龙虎榜/席位
        ↓
lhb.eastmoney → lhb.sync → SQLite
                              ↓
                 成本模型与统计（lhb.analytics）
                              ↓
                         lhb.web API
                              ↓
                    web/app.js 单页前端

腾讯/东财行情、日K、分时、资金流
        ↓
quotes / technical / fundflow / intraday / trade_signals
```

## 后端模块

| 文件 | 职责与关键符号 |
| --- | --- |
| `lhb/config.py` | 路径、环境变量、北京时间、调度时段；`now_cn`、`today_cn`、`iso_now` |
| `lhb/db.py` | SQLite schema、连接、事务和 meta |
| `lhb/eastmoney.py` | 东财龙虎榜/席位、腾讯与东财日K采集 |
| `lhb/sync.py` | `run_sync`、`canonical_daily_rows`、`canonical_seat_events`、`SyncManager` |
| `lhb/analytics.py` | 成本模型与查询：`load_window`、`compute_position_metrics`、`get_stock_detail`、`get_stock_lhb_daily` |
| `lhb/roster.py` | 知名游资标签匹配；数据来自 `data/famous_seats.json`，默认配置在 `lhb/roster_default.json` |
| `lhb/technical.py` | 均线、MACD、前复权日K chart；`fetch_technical` |
| `lhb/local_kline.py` | 研究 worker 的本地日K缓存；`load_bars` |
| `lhb/quotes.py` | 实时行情；`market_prefix`、`fetch_quote`、`fetch_quotes` |
| `lhb/fundflow.py` | 日级与分时资金流；`fetch_fund_flow`、`fetch_intraday_fund_flow` |
| `lhb/intraday.py` | 个股分时与价格异动；`fetch_intraday` |
| `lhb/intraday_market.py` | 热门股范围的盘口异动，可选排除 ST/创业板；`build_anomalies` |
| `lhb/holdings_alerts.py` | 持仓范围的盘口异动与优先级；`build_holding_alerts` |
| `lhb/stock_intelligence.py` | 持仓概念、F10 主营业务/竞争力和巨潮公告；`build_holdings_intelligence`、`build_stock_intelligence` |
| `lhb/trade_signals.py` | 规则化盘中买卖提示；`build_signals`、`build_previous_signals`（前一日日K近似回放，10 分钟缓存）、`evaluate_position` |
| `lhb/portfolio.py` | 本机持仓读写与分析；`analyze_holdings`、`upsert_many` |
| `lhb/holdings_ocr.py` | Windows OCR、持仓布局解析、名称反查代码；`recognize_image`、`parse_ocr_payload` |
| `lhb/duizi.py` | “对子顶”形态提示；`analyze_quote` |
| `lhb/lan.py` | 局域网配对码与地址 |
| `lhb/web.py` | HTTP 路由、鉴权、静态文件和 `AppContext` |
| `lhb/app.py` | CLI、服务启动、调度、概率 worker、端口复用 |

## 数据与成本口径

- 默认回溯起点 `2026-12-16`，回看 60 天（数据覆盖起点 = 回溯起点 − 60 天），默认展示窗口 30 天。
- 同步流程：抓取 → 同股同日多榜去重并选主披露 → 席位明细按 `TRADE_ID` 去重 → 入库 → 补前复权日K → 重建成本快照。
- 成本主口径为 FIFO 剩余持仓成本；同时提供净额加权（对话口径）和买入加权交叉校验。实现与边界条件在 `analytics.compute_position_metrics` 和 `tests/test_cost_models.py`。
- 交易日和展示时间必须按北京时间处理。
- 后台同步由 `AppContext.manager` 管理；`/api/sync` 触发，`/api/status` 查询。自动调度时段为工作日 17:35、19:40、21:20。

## 数据库

Schema 位于 `lhb/db.py`。

| 表 | 主键 | 内容 |
| --- | --- | --- |
| `meta` | `key` | 跟踪起点、回看窗口等设置 |
| `stocks` | `code` | 股票基础信息 |
| `lhb_stock_daily` | `(trade_date, code)` | 每日龙虎榜主披露 |
| `seat_events` | `(trade_date, code, seat_key)` | 每日每席位买卖金额 |
| `prices` | `(code, trade_date)` | 日K OHLCV |
| `sync_log` | `id` | 同步记录 |
| `cost_snapshots` | `(snapshot_date, code, seat_key)` | 每日成本快照 |

## HTTP API

路由在 `lhb/web.py`。错误统一为 `{error: "..."}`；鉴权失败返回 401 与 `{code:"pairing_required"}`。

GET：

| 路径 | 用途 |
| --- | --- |
| `/api/health` | 版本、运行模式、是否需要配对 |
| `/api/lan-info` | 局域网地址与配对码，仅本机 |
| `/api/meta` | 标签、覆盖与方法摘要 |
| `/api/overview` | 首页汇总、热门股、游资榜、今日动向 |
| `/api/stocks` | 热门股列表 |
| `/api/stocks/{code}` | 个股成本、席位、龙虎榜记录和价格历史 |
| `/api/stocks/{code}/extra` | 资金流、技术分析、分时、龙虎榜日聚合；含 `current_fund_flow` 供详情生成资金/涨跌组合提示，以及 `stock_unusual` 交易所异常波动记录 |
| `/api/stocks/{code}/probability` | 实时概率 worker 输出 |
| `/api/quote/{code}` | 实时行情与对子顶提示 |
| `/api/seats`、`/api/seats/{alias}` | 席位列表与详情；详情中每条持仓组合附 `latest_event`、`change_pct`，并由 `web.py` 批量附加 `live_price` / `live_change_pct` 实时行情 |
| `/api/records`、`/api/status` | 记录、同步日志与后台同步状态 |
| `/api/market-status` | 上证、深证、创业板、科创50指数行情、大盘状态与阈值异动 |
| `/api/intraday-anomalies`、`/api/trade-signals` | 全市场盘口异动（不含 ST、*ST、S*ST/SST 及创业板 300/301 代码）、买卖提示（含 `previous` 前一日对比） |
| `/api/holdings`、`/api/stock-search?q=` | 本机持仓分析/CRUD；返回 MA5/MA10 均线值供穿越播报；按名称、拼音或代码搜索 A 股，持仓可仅保存股票名称与代码 |
| `/api/limit-up?date=` | 打板观察页：竞价、涨停、冲刺、连板、炸板、强势股池；数据源为东方财富公开行情接口 |
| `/api/holdings/intraday-alerts` | 当前持仓的盘中重点异动与优先级 |
| `/api/holdings/intelligence` | 当前持仓的概念分类与最新官方公告 |
| `/api/stocks/{code}/intelligence` | 单只股票的概念、F10 业务说明与官方公告 |
| `/api/export/positions.csv` | 导出成本估算 CSV |

POST：

| 路径 | 用途 |
| --- | --- |
| `/api/sync` | 触发增量或回补同步 |
| `/api/lan/rotate-token` | 更换配对码 |
| `/api/holdings`、`/api/holdings/delete` | 新增/更新或删除持仓 |
| `/api/holdings/import` | 批量合并或覆盖持仓 |
| `/api/holdings/ocr` | 上传持仓截图并识别 |

LAN 模式通过 `X-Access-Token`、`lhb_token` Cookie 或 `?token=` 鉴权；`LHB_TRUST_LOOPBACK=0` 时回环请求也需配对。

## 前端

`web/app.js` 是单个 IIFE，约 6000 行。它是模块定位最大的文件，必须按符号读取。

- 状态集中在 `state`；路由由 `getRoute`、`handleRouteChange`、`renderView` 管理。
- 页面路由：`stocks`、`holdings`、`seats`、`records`、`method`。
- 抽屉路由：`#/stock/<code>`、`#/seat/<alias>`，由 `renderStockDrawerHtml`、`renderSeatDrawerHtml` 渲染。
- 事件委托：`handleClick`、`handleInput`、`handleChange`；初始化在 `attachEventHandlers`。
- 转义：动态文本用 `esc()`，属性值用 `attr()`；图标使用 `icon()`。
- 个股详情结构：成本卡片与始终展开的席位明细 → `#stock-kline-slot` 日K → 技术指标 → 分时/概率/资金流 → 龙虎榜与全部席位。
- 概念与公告状态：持仓页使用 `holdingIntelligence*` 批量轮询；股票详情页使用 `stockDetailIntelligence*` 单股轮询，只更新 `#stock-detail-intel-slot`，不重绘抽屉。完整弹窗共用 `holdingIntelligenceDetail` 与 `renderStockIntelligenceModal`。
- K 线链路：`stockExtraPayload` → `buildKlineChartHtml` → `renderKlineSlots`；悬停用 `handleKlineHover`，点击龙虎榜用 `handleKlineLhbClick` 与 `showKlineSeatPop`。
- 顶部快速搜索：`renderStockSearchPop`、`syncStockSearchInputs`、`hideStockSearchPop`、`firstQuickSearchCode`。
- 轮询：盘口异动 30 秒、买卖提示 60 秒、个股行情 8 秒、扩展包 30 秒、概率 15 秒、持仓 30 秒；离开视图时停止。
- 持仓重点异动只在持仓页轮询，使用独立基线、独立系统通知标签和独立弹窗容器，不与首页全市场异动共享状态；MA5/MA10 上穿下破提醒使用持仓分析返回的实时价格/均线，在页面轮询间比较状态并只播报新穿越。
- 全市场盘口异动接口排除 ST、*ST、S*ST/SST 名称及创业板 300/301 代码；持仓专属异动接口不排除，保留用户已添加持仓的提醒。
- 持仓概念和公告按股票异步加载，不阻塞行情与盈亏；列表只展示最多 3 个优先概念，点击后打开详情弹窗。概念/公告缓存 5 分钟，F10 与巨潮 `orgId` 缓存 6 小时；公告外链只允许巨潮官方 PDF。

## 本地缓存与运行文件

- `data/lhb_radar.db`：历史研究数据库，跨设备同步时提交。
- `data/famous_seats.json`：游资标签配置，可提交。
- `data/holdings.json`：真实持仓数据，按用户同步策略提交并推送；不进入测试数据。
- `data/access_token.txt`：配对凭据，禁止提交。
- `data/live_probability.json`：概率 worker 输出，不提交。
- `research/probability/live_state/klines_live.csv.gz`：worker 实时日K缓存。
- `research/probability/data/*.csv.gz`：研究数据缓存，不提交。
- `research/probability/artifacts/`：worker 所需模型，应保留。
- `release/`、`build/`：构建产物，不提交。

## 稳定约束

- OCR 仅支持 Windows 10/11 的 `Windows.Media.Ocr`；无代码名称布局依赖腾讯 smartbox，东财基金搜索兜底；仅显示“市值 + 证券代码”的券商持仓概览页（如长江证券）走 `market_value` 布局，数量按市值÷现价估算，成本价留空由用户填写。
- `technical.fetch_technical` 返回最多 90 根前复权日K；优先新鲜本地缓存，再远程数据，最后过期本地缓存。
- 真实持仓文件可按用户同步策略进入 Git，但不应进入测试数据；配对码和 access token 只存在本机，禁止进入 Git。新持仓可只记录股票代码/名称，不要求成本或股数，历史记录中的可选数量/成本字段仅为兼容旧数据。
- `web/app.js` 存在少量旧绘图死代码；清理前必须用 `rg` 确认无引用。

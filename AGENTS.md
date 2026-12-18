# AGENTS.md — 龙虎游资成本雷达 · AI 协作上下文

> 给所有 AI 编程助手（Codex / Claude Code / Gemini CLI / Cursor / Copilot / 其他模型）的项目上下文入口。
> 由 2026-12-16 ~ 2026-12-18 的完整开发会话整理，最后更新 **2026-12-18**。
> 用户语言：中文。回复、UI 文案、文档都用中文。
> 与 [README.md](README.md) 的关系：README 面向使用者，本文件面向**要修改代码的 AI**。先读本文件 §0、§1、§2。

---

## 0. 30 秒了解项目

- **本机运行的 A 股龙虎榜研究工具**：Python 标准库 HTTP 服务（`lhb/web.py`）+ 原生 JS 单页前端（`web/app.js`）+ SQLite（`data/lhb_radar.db`）。
- 核心链路：东方财富龙虎榜数据 → 每日同步入库 → 识别"知名游资"营业部 → 估算每个席位在每只股票上的持仓成本（FIFO 主口径 / 净额加权对话口径 / 买入加权交叉校验）→ 网页展示。
- 页面（hash 路由）：`#/stocks` 热门股首页、`#/holdings` 我的持仓、`#/seats` 游资席位、`#/records` 每日记录、`#/method` 方法说明；抽屉：`#/stock/<code>` 个股详情、`#/seat/<alias>` 游资详情。
- 其他功能：分时图、盘中异动、盘中买卖提示、日K线 + 均线/MACD + 资金流叠加、龙虎榜席位浮窗、持仓截图 OCR。
- 版本：`lhb/__init__.py` → `__version__ = "1.1.0"`。
- 开发机 Windows，工作目录 `C:\Users\lilong\Documents\deepseek-harness\default-workspace`（因机器而异，代码里用相对路径）。
- 免责声明：只处理公开数据，成本是估算，不构成投资建议。

---

## 1. 硬约束（先看，别违反）

1. **主程序只用 Python 3.10+ 标准库**。不要引入 pip 依赖（`requests` / `pandas` 等）。研究模型 `research/probability` 例外：它用 `py -3.14` + numpy/pandas/lightgbm，仅 worker 使用。
2. **前端是原生 JS 单文件 `web/app.js`**（约 6100 行，单个 IIFE），没有构建步骤、没有 npm、没有框架、没有外部库。改完必须 `node --check web\app.js`。样式都在 `web/styles.css`。
3. HTML 由 JS 模板字符串生成；插入动态文本必须 `esc()`，属性值 `attr()`（定义在 app.js 顶部）。
4. **时间固定北京时间 UTC+8**：`config.now_cn()` / `today_cn()` / `iso_now()`。不要用本机时区。
5. `lhb/holdings_ocr.py` 的 `_PS_SCRIPT` 必须是**纯 ASCII**（PowerShell 脚本里放中文会解析失败）。
6. **改动后要真验证**：`python -m unittest discover -s tests -q`（当前 70 个测试）、`node --check web\app.js`，再重启源码服务（§2）。涉及打包的改动必须重新打包，并**用包里的 exe** 实测（曾出现源码能跑、冻结包 OCR 失败）。
7. 不要提交 `data/access_token.txt`、用户持仓 `data/holdings.json`、日志、构建产物到 GitHub（见 §9）。
8. 端口默认 8765，但验证常用 `--port 8793` 等其他端口，不要硬编码。
9. 不要破坏已有功能：改完跑全量测试；前端没有自动化测试，用 headless Edge + CDP 冒烟（§8 有模板）。
10. 用户偏好：直接动手实现、少问、一次性交付；中文回复；结尾不要问"是否需要继续"。

---

## 2. 常用命令

```powershell
# 启动源码服务（后台）——默认 127.0.0.1:8765
python app.py --no-browser --quiet
python app.py --no-browser --quiet --port 8793   # 其他端口
python app.py --lan        # 手机（局域网）模式
python app.py --local      # 强制仅本机

# 测试 / 语法
python -m unittest discover -s tests -q     # 70 tests, OK
node --check web\app.js

# 打包 Windows 便携包（需要 py -3.14 + pyinstaller + pillow）
py -3.14 packaging\build_windows.py
# 产物：release\LonghuRadar-Windows\（onedir）与 release\LonghuRadar-Windows-Portable.zip

# 打包后更新发布元数据
Copy-Item release\LonghuRadar-Windows\使用说明.txt release\README.txt -Force
# release\SHA256SUMS.txt 内容：<sha256><两空格><文件名>
```

重启源码服务（Windows，之前会话一直这样用）：

```powershell
$targets = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and ($_.CommandLine -match 'app\.py|live_worker\.py') }
foreach($p in $targets){ Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 700
Start-Process -FilePath 'python' -ArgumentList 'app.py','--no-browser','--quiet' -WindowStyle Hidden
Start-Sleep -Seconds 5
Invoke-RestMethod 'http://127.0.0.1:8765/api/health' -TimeoutSec 5
```

打包验证：运行 `release\LonghuRadar-Windows\LonghuRadar.exe --local --no-browser --quiet --port 8793`，等 ~15–20 秒再请求 API。

**本机环境**：`python` 是 Python 3.12（32 位），`py -3.14` 是 64 位（打包/研究模型用）。主程序 `python app.py` 不需要任何第三方包。

---

## 3. 目录结构

```text
app.py                    启动入口（调 lhb.app.main）
sync_once.py              源码模式单次同步（计划任务用）
README.md                 用户文档（安装、口径、API 摘要）
AGENTS.md                 本文件（AI 协作上下文）
CHANGELOG.md              版本维护更新日志
lhb/
  config.py               路径、端口、环境变量、北京时间工具、调度时段
  db.py                   SQLite schema / 连接 / meta
  eastmoney.py            东财龙虎榜 + 腾讯/东财日K 采集
  sync.py                 抓取→去重→入库→行情→成本快照→后台同步管理器
  scheduler.py            内置盘后自动同步
  analytics.py            成本模型、热门股/席位/记录统计、get_stock_detail、get_stock_lhb_daily
  roster.py               知名游资标签匹配（data/famous_seats.json）
  roster_default.json     默认标签
  technical.py            均线/MACD + chart（日K OHLCV + 均线序列）
  local_kline.py          本机 K 线缓存（worker 写出的 live_state/klines_live.csv.gz 等）
  quotes.py               实时行情（腾讯为主、东财备用）
  fundflow.py             资金流向（超大/大/中/小单，按日 + 分时）
  intraday.py             个股分时 + 盘中异动（5分钟急拉/跳水等）
  intraday_market.py      全市场盘口异动（东财盘口异动接口）
  trade_signals.py        规则化"盘中买卖提示"
  portfolio.py            我的持仓（本地 holdings.json）与组合分析
  holdings_ocr.py         券商持仓截图 OCR（Windows.Media.Ocr）+ 名称反查代码
  duizi.py                "对子顶"价格形态提示
  lan.py                  局域网配对码 / IP
  web.py                  HTTP 服务、路由、鉴权、静态文件
  app.py                  启动服务、调度、概率 worker
web/
  index.html  app.js  styles.css  favicon.svg  apple-touch-icon.png  manifest.webmanifest
tests/                    单元测试（unittest）
packaging/
  build_windows.py        Windows 便携包（PyInstaller onedir + 使用说明 + 种子数据）
  build_cross_platform.py 跨平台源码包
  windows/                便携包内 .bat/.ps1 脚本
research/probability/     下一交易日涨跌概率模型（py -3.14 + numpy/pandas/lightgbm）
  live_worker.py          每 15 秒更新实时概率 → data/live_probability.json
  live_state/             worker 写出的 klines_live.csv.gz（技术指标兜底）
docs/                     截图 + 早期对话素材（deepseek_conversation.*）
data/                     运行时数据（见 §7）
release/                  构建产物（zip + 解压目录 + README.txt + SHA256SUMS.txt）
build/                    临时目录（LonghuRadar.spec、pyinstaller 等；验证后可清理）
```

---

## 4. 后端架构

### 4.1 数据同步

- `sync.run_sync(conn, ...)`：按区间抓取东财龙虎榜 → `canonical_daily_rows` / `canonical_seat_events` 去重（同股同日多榜取买卖合计最大主披露；席位明细按 `TRADE_ID` 匹配，重复只留一条）→ 入库 `lhb_stock_daily` / `seat_events` → 补 `prices`（腾讯前复权日K）→ 生成 `cost_snapshots`（固定 30 日窗口）。
- 回溯起点 `DEFAULT_TRACKING_START = "2026-12-16"`，回看 `DEFAULT_LOOKBACK_DAYS = 30`，默认窗口 `DEFAULT_WINDOW_DAYS = 30`。
- 后台管理器在 `web.py` 的 `AppContext.manager`，`/api/sync` 触发；`/api/status` 读状态。
- 内置调度：工作日 17:35 / 19:40 / 21:20（`config.SCHEDULE_SLOTS`），`scheduler.py`。
- 启动时若未到数据日/无数据，会做初始回补。

### 4.2 数据库（`lhb/db.py` SCHEMA）

| 表 | 主键 | 说明 |
| --- | --- | --- |
| `meta` | key | 设置（tracking_start、lookback_days 等） |
| `stocks` | code | 股票基础信息 |
| `lhb_stock_daily` | (trade_date, code) | 每日龙虎榜主披露：close/change_rate/turnover_rate/buy_amt/sell_amt/net_amt/deal_amt/reason |
| `seat_events` | (trade_date, code, seat_key) | 每日每席位买卖金额 |
| `prices` | (code, trade_date) | 日K：open/high/low/close/volume/source |
| `sync_log` | id | 同步日志 |
| `cost_snapshots` | (snapshot_date, code, seat_key) | 每日成本快照 |

### 4.3 后端模块要点

- `analytics.py`：`load_window` 把窗口数据装成 `WindowData`；`build_stock_rows` / `build_seat_rows`；`get_overview`（首页）；`get_stock_detail`（个股）；`get_seat_detail`；`get_records`；`get_meta`；`export_positions_csv`。**`get_stock_lhb_daily(conn, code, limit=120, include_seats=True)`** 按日聚合 `lhb_stock_daily`，并附当天 `seat_events` 的席位明细（`seats: [{seat_key, dept_name, alias, buy_amt, sell_amt, net_amt}]`）→ `/api/stocks/{code}/extra` 的 `lhb_daily`。
- `technical.py`：`fetch_technical(code)` 返回 `moving_averages`、`nearest`、`ma_alignment`、`above_periods`、`below_periods`、`macd`、`chart`、`disclaimer`。`chart = {bars:[{date,open,high,low,close,volume}], ma:{"5":[…], "10":[…], "20":[…], "30":[…], "60":[…]}, periods:[5,10,20,30,60], start, end}`，最多 90 根，**前复权**，日期为字符串 `YYYY-MM-DD`；`ma` 数组与 `bars` 等长、前段可为 `null`。若实时价属于新的一天，会补一根当日 bar（OHLC 用实时行情）。数据源优先 `local_kline.load_bars(code, require_fresh=True)`（worker 写出的缓存），失败再走东财/腾讯日K，最后 stale 缓存。
- `local_kline.py`：从 `research/probability/live_state/klines_live.csv.gz` 等读日K；`load_bars(code, require_fresh=...)`。
- `fundflow.py`：`fetch_fund_flow(code, days=60)` 返回 `days:[{date, categories:{super_large,large,medium,small: {inflow,outflow,net}}, main_net, total_inflow, total_outflow, total_net, intraday, session}]`；`fetch_intraday_fund_flow(code, quote=None)` 给盘中用。上限从 30 调到 60（本次）。
- `quotes.py`：`market_prefix(code)`：`5`/`6`/`9` 开头 → `sh`，其他 `sz`（**5 开头 ETF 曾误判 sz，已修**）；`fetch_quote(s)` 腾讯为主东财备用。
- `intraday.py`：`fetch_intraday(code)` 返回分时 series + 异动（5 分钟急拉/跳水、涨跌停触碰/打开）；`intraday_market.py`：`build_anomalies(codes, names)` 全市场盘口异动。
- `trade_signals.py`：`build_signals(codes, names)` 返回 `buy` / `sell` 两个窗口；`evaluate_position(quote, main_net)` 被 `portfolio.py` 复用。
- `portfolio.py`：`list_holdings` / `upsert_holding` / `delete_holding` / `upsert_many(items, replace)` / `analyze_holdings()`；数据在 `config.HOLDINGS_PATH`（`data/holdings.json`）。`analyze_holdings()` 返回 `{summary:{count, market_value, pnl, today_pnl, ...}, items:[{code,name,quantity,cost,price,pnl,pnl_pct,weight_pct,quote_available,...}], analysis:{observations:[...]}, ...}`。**当前开发机 data/holdings.json 里有用户真实持仓，勿随意清空/提交**。
- `holdings_ocr.py`：`recognize_image(image_bytes)` → 临时目录 + 写图 + 写 ASCII ps1 → `subprocess.run(powershell ...)` 调 Windows.Media.Ocr → 读 result.json → `parse_ocr_payload()` → 解析 + 名称反查代码 + `quotes.fetch_quotes` 补名称/现价。**只能用 .NET 流 `[System.IO.File]::OpenRead` + `WindowsRuntimeStreamExtensions.AsRandomAccessStream` 读图**（`StorageFile.GetFileFromPathAsync` 在冻结包里会 Wait 超时）。解析支持两种布局：
  - 有 6 位代码的行（常规券商）；
  - **无代码、只有中文名称的同花顺布局**：表头「市值 / 持仓/可用 / 成本/现价 / 个股仓位」，每只股票 3 个视觉行（名称+持仓+成本 / 仓位% / 市值+可用+现价）。`_parse_name_layout` 用表头列区间取数量、成本、现价；`_resolve_candidate_names` 反查代码（腾讯 smartbox `smartbox.gtimg.cn/s3/?v=2&q=<name>&t=all&c=1`，兜底东财基金搜索 `fundsuggest.eastmoney.com/FundSearch/api/FundSearchAPI.ashx?m=1&key=<name>`，再用截图现价 ±3% + 名称相似度择优）。`_normalize` 把 `·•‧∙⋅` 换回 `.`；`_numeric_tokens` 处理 `4,135.00` 逗号小数、`1丿45·00` 之类 OCR 噪声。
- `duizi.py`：`analyze_quote(code, quote)` 对子顶提示（最高价特殊数字 + 近 20 日高点）。
- `web.py`：`make_handler(ctx)`；`AppContext` 持有 `db_path`、`lan_mode`、`access_token`、`manager`。路由见 §4.4。鉴权：LAN 模式非本机请求需配对码（`X-Access-Token` 头 / `lhb_token` Cookie / `?token=`）；`LHB_TRUST_LOOPBACK=0` 时本机也要配对。
- `lhb/app.py`：`main(argv)` 解析 `--host --lan --local --port --no-browser --no-sync --no-probability-worker --quiet --db --sync-once --mode --trigger --skip-if-current --log-file` 等；`--sync-once` 执行一次同步后退出（计划任务用）。会自动尝试启动 `research/probability/live_worker.py`（找不到 py3.14 时跳过）。
- `config.py` 环境变量：`LHB_RADAR_DATA_DIR`、`LHB_RADAR_DB`、`LHB_RADAR_ROSTER`、`LHB_ACCESS_TOKEN_FILE`、`LHB_ACCESS_TOKEN`、`LHB_HOLDINGS_FILE`、`LHB_LIVE_PROBABILITY_FILE`、`LHB_RADAR_HOST`、`LHB_RADAR_PORT` / `PORT`、`LHB_COOKIE_SECURE`、`LHB_TRUST_LOOPBACK`、`LHB_TRACKING_START`、`LHB_PROBABILITY_PYTHON`、`LHB_DISABLE_PROBABILITY_WORKER`。

### 4.4 HTTP API（`lhb/web.py`）

GET：

| 路径 | 说明 |
| --- | --- |
| `/api/health` | 存活、版本、是否 LAN、是否需配对 |
| `/api/lan-info` | 仅本机可读：手机地址、二维码链接、配对码 |
| `/api/meta` | 标签、覆盖、方法摘要 |
| `/api/overview?window=30` | 首页汇总、热门股、游资榜、今日动向 |
| `/api/stocks?window=30&q=&sort=hot&limit=` | 热门股列表（`famous_only` 默认 true） |
| `/api/stocks/{code}` | 个股详情：`stock`、`positions`（含 `events`、`curve`）、`lhb_records`、`all_seats`、`price_history` |
| `/api/stocks/{code}/extra` | **个股扩展包**：`fund_flow`（只留最近 10 天 `days`）、`fund_flow_daily`（60 天）、`technical`（含 `chart`）、`intraday`、`lhb_daily`（含 seats） |
| `/api/stocks/{code}/probability` | 实时涨跌概率（读 `data/live_probability.json`） |
| `/api/quote/{code}` | 实时行情（+`duizi`） |
| `/api/seats?window=30&q=` | 游资席位列表 |
| `/api/seats/{alias}` | 游资详情 |
| `/api/records` | 每日记录 / 同步日志 |
| `/api/status` | 后台同步状态 |
| `/api/intraday-anomalies` | 全市场盘口异动（热门股范围） |
| `/api/trade-signals` | 盘中买卖提示（buy/sell 双窗口） |
| `/api/holdings` | 我的持仓分析 |
| `/api/export/positions.csv` | 导出成本估算 CSV |

POST：

| 路径 | body | 说明 |
| --- | --- | --- |
| `/api/sync` | `{mode:"incremental"\|"backfill", start_date?, end_date?}` | 触发同步 |
| `/api/lan/rotate-token` | — | 仅本机、非 env 固定时更换配对码 |
| `/api/holdings` | `{code, quantity, cost}` | 新增/更新一条持仓 |
| `/api/holdings/import` | `{items:[{code,quantity,cost}], replace:bool}` | 批量导入（OCR 核对表同步） |
| `/api/holdings/ocr` | `{image:"data:image/...;base64,..."}` | 截图识别 → 候选 |
| `/api/holdings/delete` | `{code}` | 删除持仓 |

错误统一 JSON `{error: "..."}`；401 + `{code:"pairing_required"}` 触发前端配对页。

---

## 5. 前端架构（`web/app.js`）

- 单文件 IIFE，`"use strict"`。所有元素用 `byId` / `$` / `$$`；`esc()` / `attr()` 转义；`icon(name,size)` 内联 SVG。
- `state` 对象（约 290 行）集中保存：`view`、`windowDays`、`meta`、`overview`、`drawer`、`filters:{stocksQ,stocksSort,seatsQ,seatsSort}`、各轮询 timer/token、`stockExtra`、`stockKline`、`holdingImport`、`holdingEditor`、`accessToken` 等。
- 路由：`getRoute()` 解析 hash；`handleRouteChange()`；`navigateDrawer(type,id)`；`openDrawerByRoute`。`NAV_ITEMS` = stocks / holdings / seats / records / method。
- 视图渲染：`renderView()` 分派 `renderDashboard()`（首页）、`renderHoldingsView()`、`renderSeatsView()`、`renderRecordsView()`、`renderMethodView()`。首页 `renderDashboard()` 组装：hero、统计卡片、`stock-filter-bar`（顶部快速搜索）、`renderTradeSignalPanelHtml()`、`renderIntradayMarketPanelHtml()`、`renderTechnicalSuggestionsPanel()`、`stockPanel`（`#stock-list-body`）、右侧 `todayCard`/`seatsCard`。
- 事件委托：`data-action="..."` 在 `handleClick(event)`（约 5750 行）里 `if (action === "...")` 分派。`data-filter` / `data-sort` 在 `handleInput` / `handleChange` 里。`attachEventHandlers()` 在末尾。
- 轮询：盘中异动 30s（`anomalyTimer`）、盘中买卖提示 60s（`signalTimer`）、个股行情 8s（`quoteTimer`）、个股扩展 30s（`extraTimer`）、实时概率 15s（`liveProbTimer`）、持仓 30s（`holdingsTimer`）。视图切换时 `stop...Polling()`。
- 通知：`Notification` API；`showSystemNotification(alert)`、`requestNotificationPermission()`、`notificationControlHtml()`（顶栏"开启后台通知"）。
- 抽屉：`renderStockDrawerHtml(drawer)` / `renderSeatDrawerHtml(drawer)`；`state.drawer = {type,id,loading,data,activeSeat,costMode,...}`。
- **个股详情页当前结构**（本次会话最终版，见 §6 第 13 条）：
  1. `stock-summary`（名称、价格、热度、4 个摘要事实）
  2. `.section-block.stock-costs` —— **"知名游资席位成本"区块，包含**：
     - 席位卡片（`positionCardHtml`）——每张卡含 FIFO/净额加权/买入加权/数据日收盘 4 个指标、状态、flag、**始终展开的 `div.position-events` 席位明细表**（不再是 `<details>` 折叠）
     - 多席位时 `position-carousel`（箭头、圆点、滑动）
     - `<div class="stock-kline-slot" id="stock-kline-slot"></div>` —— **日K线图插槽**（`renderKlineSlots()` 填充）
  3. `#stock-technical-root` —— 均线与 MACD 参考（**已不含 K 线**）
  4. `#stock-intraday-root`、`#stock-probability-root`、`#stock-extra-root`（资金流）、`龙虎榜记录`、`全部上榜席位` 折叠面板
- **K 线渲染**：
  - `buildKlineChartHtml(chart, currentPrice, asOf, extras)` 生成 `.kline-block`：蜡烛（红涨绿跌）、MA5/10/20/30/60、成交量柱、资金流入/流出柱（近 60 日）、龙虎榜净买入/净卖出三角（`kline-lhb-marker`）、当日成本线（`kline-cost-line`）、席位买卖三角（`kline-seat-marker`）、悬停 tooltip、`kline-hit` 热区（整列）。
  - `extras` 由 `stockExtraPayload()` 生成：`{lhbDaily, fundDaily, costMode, costSeries, seatEvents, hasPositions}`。
    - `lhbDaily`: `/api/stocks/{code}/extra` 的 `lhb_daily`；`fundDaily`: `fund_flow_daily`；
    - `costMode`: `"price" | "fifo" | "net"`（来自 `state.drawer.costMode`）；
    - `costSeries`: `[{date, value}]`（选中席位的 `curve[].fifo_cost` 或 `net_weighted_cost`）；
    - `seatEvents`: `[{date, buy, sell}]`（选中席位 `events[].trade_date / buy_amt / sell_amt`）。
  - `renderKlineSlots()` 把 `buildKlineChartHtml` 结果写入 `#stock-kline-slot`。在 `updateStockChart()` 和 `renderStockExtraHtml()` 中调用。
  - `updateStockChart()`：切换席位 / 成本口径时重渲染 `#stock-technical-root`（`renderTechnicalSection`）并 `renderKlineSlots()`；更新按钮 active、卡片状态、`position-counter`。
  - 悬停：`handleKlineHover(event)`（`document.pointermove`）→ `renderKlineTipHtml(hit)` 填充 `.kline-tip`（当日涨跌幅、开高低收、振幅、成交量、昨收、龙虎榜席位买卖净额、当日资金、MA 值），十字线 `.kline-cross`。
  - **龙虎榜点击浮窗**：`buildKlineChartHtml` 顶部把 `lhbDaily` 中带 `seats` 的日期存进模块级 `klineLhbSeats`（Map date → {summary, seats}）；有席位的 `kline-hit` 加 `data-lhb-date` 和 `is-lhb` class。`handleKlineLhbClick`（document click capture）→ `showKlineSeatPop(hit)` 在 `document.body` 追加 `.kline-seat-pop`（该日全部席位：alias、dept_name、buy/sell/net、合计）；`hideKlineSeatPop()`。`handleKlineHover` 的 tooltip 里也会显示"点击查看席位明细"提示（`.kline-tip-click-hint`）。
  - 成本口径按钮：`data-action="kline-cost-mode" data-mode="price|fifo|net"`（`handleClick` 里和旧的 `chart-mode` 一起处理，设置 `drawer.costMode` 并 `updateStockChart()`）。
- **顶部快速搜索**：`stock-filter-bar`（在 `renderDashboard()` 中、`stats` 之后插入，`position: sticky; top:78px`），包含独立输入框 `[data-filter="stocks"][data-quick-search]` 和 `#stock-filter-count`。输入时 `handleFilterInput` → `state.filters.stocksQ` → `renderStockListBody()` → `renderStockSearchPop(rows)` 在输入框下方弹出 `.stock-search-pop`（`[data-stock-pop]`）显示最多 8 条匹配（股票名/代码/游资别名/价格/涨跌/净买），点击走 `data-action="open-stock"`。`syncStockSearchInputs()` 让顶部和面板内两个 `[data-filter="stocks"]` 输入框双向同步。`hideStockSearchPop()` 在 mousedown 外部 / Escape / 打开股票时调用；`firstQuickSearchCode()` 用于回车打开第一条。面板内原来的搜索/排序/导出（`.stock-panel .panel-tools`）保持原样。
- **我的持仓**：`renderHoldingsView()`、`renderHoldingRow()`、`renderHoldingEditor()`、`renderHoldingImportModal()` / `renderHoldingImportRow()`、`openHoldingImport()`、`syncHoldingImport()`（POST `/api/holdings/import`）。截图 OCR 通过 `POST /api/holdings/ocr`（base64）。
- **盘中异动 / 买卖提示**：`renderIntradayMarketPanel*`、`fetchIntradayMarket`、`processIntradayAlerts`（右下角弹窗 `#intraday-alert-root`）；`renderTradeSignalPanel*`、`fetchTradeSignals`。
- `web/index.html` 只放骨架（`#app`、`#toast-root`、`#intraday-alert-root` 等）与 `<script src="app.js">`。

---

## 6. 本轮会话新增/改动（2026-12-17 ~ 12-18，按时间）

> 之前的会话（12-16）完成了基础项目：龙虎榜同步、成本模型、热门股/席位/记录/方法页、LAN 配对、Docker、Windows 打包等（见 README）。以下是此后本会话加的功能。

1. **首页「单日盘中异动」栏**：`lhb/intraday_market.py`，`/api/intraday-anomalies`，30 秒刷新，只显示当前窗口热门股。
2. **个股详情页分时图**：`lhb/intraday.py` 的 `series`（价格/均价/分钟量/异动标记），并入「盘中异动」区域。
3. **右下角盘中异动弹窗 + 浏览器后台系统通知**：顶栏「开启后台通知」（`Notification` API，`showSystemNotification`）。
4. **首页「盘中买卖提示」双窗口**（买入/卖出）：`lhb/trade_signals.py`、`/api/trade-signals`，60 秒刷新。
5. **「我的持仓」页面**：`lhb/portfolio.py`、`/api/holdings`，增删改、浮动盈亏、今日盈亏、仓位、集中度、形态/资金流提示。
6. **「截图同步」持仓**：`lhb/holdings_ocr.py`、`/api/holdings/ocr`、`/api/holdings/import`（Windows OCR）。
7. **OCR 支持同花顺深色无代码布局**：`_parse_name_layout` + `_resolve_candidate_names`（名称→代码，腾讯 smartbox / 东财基金搜索 + 现价校验）；`_normalize` 的 `·`→`.`；`_numeric_tokens` 的逗号小数；`quotes.market_prefix` 5/6/9 → sh。实测 9 只（含 588710 科创半导体设备ETF华泰柏瑞 5000 股 @0.837）识别 7 只（另 2 只持仓为 0 的张家界、万向钱潮按清仓跳过）。
8. **个股详情页日K线蜡烛图**：90 根前复权日K、MA5/10/20/30/60、成交量柱；鼠标悬停显示当日涨跌幅、涨跌额、开高低收、振幅、成交量、昨收、各均线值（`handleKlineHover` / `renderKlineTipHtml`）。
9. **K 线上叠加资金流**：每根蜡烛龙虎榜净买入/净卖出三角标记（`kline-lhb-marker`），下方近 60 日资金流入/流出柱（`kline-fund-in/out`），悬停 tooltip 增加龙虎榜席位买卖净额与当日资金/主力净额。后端：`fundflow.fetch_fund_flow(days=60)` 上限 30→60；`/api/stocks/{code}/extra` 新增 `fund_flow_daily`（60 天）和 `lhb_daily`。
10. **顶部快速搜索条**：在统计卡片下方新增常驻 `stock-filter-bar`（sticky），与面板内搜索框双向同步；输入后在搜索栏下方弹出匹配列表（`.stock-search-pop`），点击直接打开个股抽屉。
11. **个股详情页重构**：旧「股价与席位成本轨迹」折线图移除，换成日K（在「均线与 MACD 参考」面板里）；游资席位成本卡片移到 K 线上方；选中席位的 FIFO/净额加权成本线与买卖三角标记叠加到 K 线（`extras.costMode/costSeries/seatEvents`）；成本口径按钮改为 K 线内的 `kline-cost-mode`（仅K线 / FIFO 成本 / 对话口径）。
12. **K 线点击龙虎榜浮窗**：有龙虎榜记录的蜡烛 `data-lhb-date`，点击弹 `.kline-seat-pop` 展示当天全部席位（alias/dept_name/买入/卖出/净额）与合计。后端 `analytics.get_stock_lhb_daily` 增加 `seats` 明细（查询 `seat_events`，用 `roster.match(dept_name)` 补 alias）。
13. **合并成本卡片 + K 线 + 明细直接可见**（最新）：`.section-block.stock-costs` 区块内先卡片（含始终展开的 `div.position-events` 席位明细表，替换了 `<details class="events">`），接着 `#stock-kline-slot` 日K图；`#stock-technical-root` 只剩均线/MACD。`renderKlineSlots()`、`stockExtraPayload()` 重构；`drawerKlineExtras()` 已删除（并入 `stockExtraPayload`）。
14. 其他：`technical.py` 的 K 线 parser 现在保留 `high/low/volume`（东财/腾讯两条路径）；`local_kline.py` 的 bars 也带 `low/volume`；`config` 无改动。
15. **启动时遇到已运行的实例**：`lhb/app.py` 在端口冲突时检查本机 `/api/health`；若确认是同版本雷达，复用现有服务并打开页面（`--no-browser` 时只提示地址），不再误报启动失败或尝试结束占用端口的进程。新增 `tests/test_app_startup.py` 覆盖该行为。

> ⚠️ 遗留：`web/app.js` 里还留着旧版绘图函数 `buildChartSvg` / `buildKlineChartSvg` / `chartLegendHtml` / `chartCaptionText` / `klineForDrawer`（已无人调用，属于死代码；如需清理可删，但要先 grep 确认无引用）。

---

## 7. 数据 / 运行时文件

- `data/lhb_radar.db` — SQLite（WAL 模式），8-9 MB，**包含历史数据**；在仓库里可选择提交（种子数据）或不提交（见 §9）。
- `data/famous_seats.json` — 游资标签（可从 `lhb/roster_default.json` 重新生成）；修改后无需重启（`roster.load_roster` 按 mtime 缓存）。
- `data/access_token.txt` — 手机配对码（**秘密，不要提交**）。
- `data/holdings.json` — 用户持仓（**个人数据，不要提交**；开发机上有 7 条真实持仓）。
- `data/live_probability.json` — 实时概率 worker 输出；`data/probability_worker.log`、`data/sync_task.log` — 日志（不提交）。
- `research/probability/live_state/klines_live.csv.gz` — worker 写出的实时K线缓存（技术指标优先读它）；`research/probability/data/*.csv.gz` — 研究数据。
- `release/` — 构建产物（zip ~20MB + 解压目录 40MB）；**一般不进 git**，发布用 GitHub Releases。
- `build/` — 临时打包目录（`LonghuRadar.spec`、pyinstaller 中间产物），**不提交**。
- `docs/*.png` — README 截图（可提交）；`docs/deepseek_conversation.*` — 早期对话素材（可留可删）。
- 根目录 `build_prob_test.json` / `build_prob_live_test.json` 是早期测试残留（可删）。

---

## 8. 测试与验证

### 8.1 自动化

```powershell
python -m unittest discover -s tests -q   # 70 tests，当前全 OK
node --check web\app.js
```

测试文件：`test_cost_models.py`（成本模型）、`test_duizi.py`、`test_fundflow.py`、`test_holdings_ocr.py`、`test_intraday.py`、`test_intraday_market.py`、`test_lan_auth.py`、`test_live_probability.py`、`test_local_kline.py`、`test_portfolio.py`、`test_quotes.py`、`test_stock_lhb_daily.py`、`test_sync_selection.py`、`test_technical.py`、`test_trade_signals.py`。
本次新增：`test_stock_lhb_daily.py`（按日聚合 + 席位明细）、`test_technical.py` 的 chart 两个用例（OHLC/均线、缺 OHLC 合成）。

### 8.2 浏览器冒烟（无测试框架时）

之前会话用 **headless Edge + Chrome DevTools Protocol（CDP）** 通过 Node 脚本验证前端：

- 启动 Edge：`--headless=new --disable-gpu --no-first-run --remote-debugging-port=<port> --user-data-dir=<temp> about:blank`。
- `fetch('http://127.0.0.1:<port>/json/list')` 拿 `webSocketDebuggerUrl`，WebSocket 发 `Runtime.evaluate` / `Page.navigate` / `Page.captureScreenshot`。
- 常见断言：`document.querySelector(...)` 存在性、数量、`innerText`、模拟 `click`/`pointermove`/`input` 事件后的状态。
- 验证后记得删掉临时 `.mjs` 和截图（`build/test_*.mjs`、`docs/*review*.png`），并用 `taskkill /PID <pid> /T /F` 结束 Edge。
- 模板参考（放到 `build/test_xxx.mjs`，用完删除）：

```js
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, rmSync } from "node:fs";
const edge = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const profile = "C:\\...\\build\\edge-tmp";
const port = 9350;
mkdirSync(profile, { recursive: true });
const child = spawn(edge, ["--headless=new","--disable-gpu","--no-first-run","--remote-debugging-port="+port,"--user-data-dir="+profile,"about:blank"], { stdio: "ignore", windowsHide: true });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
// … /json/list 拿 ws → 发 {id,method,params} → 等同 id 结果
// 结束时 spawnSync("taskkill", ["/PID", String(child.pid), "/T", "/F"]); rmSync(profile, {recursive:true,force:true});
```

### 8.3 打包后验证

1. `py -3.14 packaging\build_windows.py` 成功（输出 `[OK] ... release\LonghuRadar-Windows-Portable.zip`）。
2. 运行 `release\LonghuRadar-Windows\LonghuRadar.exe --local --no-browser --quiet --port 8793`（后台），等 ~15-20 秒。
3. 请求 `http://127.0.0.1:8793/api/stocks/600719/extra` 看 `technical.chart` / `lhb_daily` / `fund_flow_daily`；或跑上面的 CDP 脚本（把 URL 换 8793）。
4. 检查 zip 内 `web/app.js` 含新代码（`zipfile` 读）。
5. 清理：删除临时解压目录（`build\finaltest` 等）、临时脚本、截图；`data/holdings.json` 别被测试数据污染（**不要**用测试持仓覆盖真实持仓；如需测试导入，测试完恢复/清空）。
6. 更新 `release\README.txt`（从 `release\LonghuRadar-Windows\使用说明.txt` 复制）与 `release\SHA256SUMS.txt`（sha256 小写 + 两空格 + 文件名）。

---

## 9. 上传 GitHub 的建议

仓库根目录已有 `.gitignore`（本次新增），已忽略：`__pycache__/`、`*.pyc`、`.venv/`、`build/`、`release/`、`*.spec`、`data/access_token.txt`、`data/holdings.json`、`data/live_probability.json`、`data/*.log`、`*.sqlite-shm`/`*.sqlite-wal`/`*.sqlite`、`research/probability/live_state/`、`research/probability/data/*.csv.gz`、`docs/*review*.png`、`build_prob_*_test.json` 等。

- **不要提交** `data/access_token.txt`（配对码）、`data/holdings.json`（用户持仓）、`data/live_probability.json`、日志。
- `data/lhb_radar.db`（历史数据 8-9MB）是否提交自行决定：提交可让别人开箱即用，但仓库会变大；不提交首次启动会回补近 30 天（需要东财/腾讯接口可用）。`data/famous_seats.json` 是标签配置，可提交。
- `release/` 和 `build/` 不进 git；成品放 GitHub Releases。
- `research/probability/data/*.csv.gz` 与 `live_state/klines_live.csv.gz` 很大（几 MB 到 6MB），可考虑不进 git（worker 会重新生成）或放 release。
- `research/probability/artifacts/` 的模型文件（model.json、lgbm_stock.txt）要保留（worker 需要）。

> 上传前先 `git init`、写 `.gitignore`，再 `git add .` 检查 `git status` 没有 secrets。如果已有 `.gitignore` 请合并而不是覆盖。

---

## 10. 已知限制 / 待办

- OCR 只支持 Windows 10/11（Windows.Media.Ocr + 中文语言包）；其他平台上传截图会报错。
- OCR 名称识别依赖腾讯 smartbox / 东财基金搜索，接口变更会失效；无代码行若反查不到，`code` 为空，需手动在核对表填代码。
- K 线图均线是**前复权**；`technical.chart` 最多 90 根。
- `web/app.js` 有旧绘图死代码（见 §6 末尾），可清理。
- `docs/deepseek_conversation.*`、根目录 `build_prob_*_test.json` 是历史残留，可删。
- README 的 API 摘要未包含本次新增的 `/api/stocks/{code}/extra`、`/api/quote/{code}`、`/api/intraday-anomalies`、`/api/trade-signals`、`/api/holdings*`、`/api/stocks/{code}/probability` —— 以本文件 §4.4 为准，可顺手补 README。
- README 有些过时描述：提到的 `start_lan.bat`、`start-local.sh`、`启动-仅本机.bat` 并不存在（实际只有 `start.bat`、`start.sh`、`start.command`、`启动龙虎雷达.bat`、`启动概率实时服务.bat`）；且 `start.bat` / `启动龙虎雷达.bat` 执行 `python app.py`，默认绑定 127.0.0.1（仅本机），要手机访问需 `--lan`。以 `lhb/app.py` 的 `_bind_host()` 为准。
- 其他已知限制（成本口径、区间前老仓、公开数据源变更等）见 README「已知限制」。

---

## 11. 与其他 AI 工具配合

- `CLAUDE.md`（Claude Code 自动读）→ 引用本文件；`.github/copilot-instructions.md`（GitHub Copilot）、`GEMINI.md`（Gemini CLI）、`.cursorrules`（Cursor）都指向本文件，内容以本文件为准。
- 改代码后请更新本文件 §6「本轮会话新增/改动」或新增一节，保持上下文对下一个 AI 可用。
- 提问方式：项目用户主要用中文；涉及"改了哪个文件/函数"时以函数名为准（行号会漂移）。

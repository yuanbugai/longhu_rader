# 功能定位索引

> 先按关键词找到一行，再用函数名 `rg` 定位。这里不记录行号，避免代码移动后失真。

## 快速定位

| 任务 | 后端/数据 | 前端 | 主要测试 |
| --- | --- | --- | --- |
| 龙虎榜同步、回补、去重 | `lhb/eastmoney.py`；`sync.py`：`run_sync`、`canonical_daily_rows`、`canonical_seat_events`、`SyncManager` | `web/app.js`：`/api/sync` 调用与记录页 | `test_sync_selection.py`、`test_app_startup.py` |
| FIFO/净额加权成本模型 | `analytics.py`：`load_window`、`compute_position_metrics`、`_build_cost_curve` | `positionCardHtml`、`updateStockChart` | `test_cost_models.py` |
| 首页热门股与统计 | `analytics.py`：`get_overview`、`get_stocks`、`build_stock_rows` | `renderDashboard`、`renderView` | 模型测试；前端用浏览器冒烟 |
| 顶部快速搜索 | `/api/stocks?q=` → `analytics.filter_stocks` | `renderStockSearchPop`、`syncStockSearchInputs`、`firstQuickSearchCode` | 浏览器冒烟 |
| 个股详情与成本卡片、异动追踪提醒 | `analytics.py`：`get_stock_detail`、`get_stock_lhb_daily`；`web.py`：`current_fund_flow.signal`、`stock_unusual.fetch_stock_unusual` | `renderStockDrawerHtml`、`positionCardHtml`、`renderStockExtraHtml`、`renderStockFlowSignal`、`renderStockUnusual` | `test_stock_lhb_daily.py`、`test_cost_models.py`、`test_fundflow.py`、`test_stock_flow_signal.py`、`test_stock_unusual.py` |
| 日K、均线、MACD | `technical.py`：`fetch_technical`；`local_kline.py`：`load_bars`；`fundflow.py`：`fetch_fund_flow` | `stockExtraPayload`、`buildKlineChartHtml`、`renderKlineSlots`、`renderTechnicalSection` | `test_technical.py`、`test_local_kline.py`、`test_fundflow.py` |
| K 线悬停与席位浮窗 | `/api/stocks/{code}/extra` 的 `lhb_daily` | `handleKlineHover`、`renderKlineTipHtml`、`handleKlineLhbClick`、`showKlineSeatPop`、`hideKlineSeatPop` | 浏览器冒烟 |
| 分时图与个股异动 | `intraday.py`：`fetch_intraday` | `renderIntradaySection`、`fetchStockExtra` | `test_intraday.py` |
| 大盘状态与指数异动弹窗 | `index_market.py`：`get_market_status`；`/api/market-status` | `renderTopbar`、`processMarketStatus`、`renderMarketStatusModal` | `test_index_market.py`；浏览器冒烟 |
| 全市场盘口异动与通知（排除 ST 与创业板） | `intraday_market.py`：`build_anomalies` | `/api/intraday-anomalies` 排除 ST、*ST、S*ST/SST 及创业板 300/301 代码；`renderIntradayMarketPanelHtml`、`fetchIntradayMarket`、`processIntradayAlerts` | `test_intraday_market.py` |
| 持仓重点异动通知 | `holdings_alerts.py`：`build_holding_alerts`；`/api/holdings/intraday-alerts` | `renderHoldingAlertsPanel`、`processHoldingAlerts`、`showHoldingAlert` | `test_holdings_alerts.py` |
| 概念与官方公告（持仓/详情） | `stock_intelligence.py`：`build_holdings_intelligence`、`build_stock_intelligence`；`/api/holdings/intelligence`、`/api/stocks/{code}/intelligence` | `renderHoldingIntelligenceRow`、`renderStockDetailIntelligenceSlot`、`startStockDetailIntelligence`、`openStockIntelligence`、`renderStockIntelligenceModal` | `test_stock_intelligence.py` |
| 盘中买卖提示（含前一日对比） | `trade_signals.py`：`build_signals`、`build_previous_signals`、`evaluate_position`；`web.py`：`_price_bars_for_codes` | `renderTradeSignalPanelHtml`、`renderTradeSignalWindow`、`renderTradeSignalPrevious`、`fetchTradeSignals` | `test_trade_signals.py` |
| 游资席位列表与详情 | `analytics.py`：`get_seats`、`get_seat_detail`（`latest_event`、`change_pct`）；`web.py`：`/api/seats/{alias}` 附加实时行情 | `renderSeatsView`、`renderSeatDrawerHtml`、`sortSeatPositions`、`renderDrawer`（全屏 `drawer-seat`） | `test_seat_detail.py`；浏览器冒烟 |
| 我的持仓 CRUD 与分析（名称/拼音/代码搜索、点击股票打开详情、MA5/MA10 上穿下破提醒、仅记录股票、持有判断） | `portfolio.py`：`analyze_holdings`、`upsert_holding`、`upsert_many`、`search_stocks` | `renderHoldingsView`、`renderHoldingRow`、`processHoldingMaAlerts`、`showHoldingAlert`、`renderHoldingEditor`；点击名称/代码复用 `open-stock` | `test_portfolio.py`、`test_holdings_review.py`；浏览器冒烟 |
| 打板观察页（竞价、涨停板、冲刺涨停、连板、炸板、强势） | `limit_up.py`：`build_limit_up_board`；`/api/limit-up`、`/api/stock-search` | `renderLimitUpView`、`renderLimitUpItem`、`startLimitUpPolling` | `test_limit_up.py`；浏览器冒烟 |
| 持仓截图 OCR 与批量导入 | `holdings_ocr.py`：`recognize_image`、`parse_ocr_payload`、`_parse_name_layout`、`_parse_market_value_layout`、`_estimate_quantity`、`_resolve_candidate_names` | `openHoldingImport`、`startHoldingImport`、`syncHoldingImport`、`renderHoldingImportModal` | `test_holdings_ocr.py` |
| 实时行情、代码市场判断 | `quotes.py`：`market_prefix`、`fetch_quote`、`fetch_quotes` | `fetchStockQuote`、个股摘要与轮询 | `test_quotes.py` |
| 实时涨跌概率 | `research/probability/live_worker.py`；`web.py`：`_live_probability_payload` | `startLiveProbabilityPolling`、`fetchLiveProbability`、`renderLiveProbability` | `test_live_probability.py` |
| LAN 配对与鉴权 | `lan.py`；`web.py`：`make_handler`、`AppContext` | 配对页与 `api()` 的 token 处理 | `test_lan_auth.py` |
| 服务启动与端口复用 | `app.py`：`main`、`_existing_service_url`、`_bind_host` | 无 | `test_app_startup.py` |
| Agent 任务完成通知 | `.codex/notifications/notify-turn-complete.ps1`：`Get-ThreadLaunchUri`、`Show-WindowsToast`；`scripts/install_agent_notifier.py`：`install`、`update_config_text` | Windows Toast / NotifyIcon；点击复用 VS Code 并打开原任务会话 | `test_agent_notifier.py` |
| Windows 便携包 | `packaging/build_windows.py` | 打包后的 `web/app.js` | 必须运行包内 exe 冒烟 |
| 跨平台源码包 | `packaging/build_cross_platform.py` | 无 | 检查包内容与启动 |

## 常用搜索

```powershell
rg -n "函数名或接口路径" lhb web tests
rg -n "data-action=\"动作名\"" web\app.js
rg -n "api/stocks|api/holdings|api/trade-signals" web\app.js
```

前端事件通常先从模板里的 `data-action` 找到动作名，再到 `handleClick` 中查分支。后端路由先从 `/api/...` 在 `lhb/web.py` 中定位，再追到模块函数。

## 修改后的文档更新

- 新增或改名功能、函数、API、测试：更新本文件对应行。
- 改变跨模块数据流、表结构、稳定约束：更新 `ARCHITECTURE.md`。
- 改变当前已知问题、验证结果或下一步：更新 `STATE.md`。
- 完成用户可感知改动：在 `CHANGELOG.md` 增加简短条目。

# 当前工作交接

> 这是跨电脑、跨 Agent 的实时工作记忆。开始任务前先读，结束任务前替换过期内容，不要追加聊天流水账。

<!-- HANDOFF_META_START -->
- 更新时间: 2026-12-21T06:30:44Z
- 分支: `main`
- 基线提交: `dc7127a64eed`
- 快照包含变更: `CHANGELOG.md`, `data/lhb_radar.db`, `docs/ai/ARCHITECTURE.md`, `docs/ai/FEATURE_INDEX.md`, `docs/ai/HANDOFF.md`, `lhb/analytics.py`, `lhb/holdings_ocr.py`, `lhb/trade_signals.py`, `lhb/web.py`, `tests/test_holdings_ocr.py`, `tests/test_seat_detail.py`, `tests/test_stock_detail_events.py`, `tests/test_trade_signals.py`, `web/app.js`, `web/styles.css`
<!-- HANDOFF_META_END -->

## 当前目标

在游资席位详情的“成本观察”中加入按成本、最新动向排序，并在每张股票卡片显示最新动向和当前股票涨跌幅。

## 当前状态

已完成。`get_seat_detail` 为每条持仓组合补充 `latest_event`（最近一次上榜的日期、方向、净额、买卖额）与 `change_pct`（日线最新涨跌幅）；`/api/seats/{alias}` 再批量拉取实时行情写入 `live_price` / `live_change_pct` / `live_timestamp` / `live_is_stale`。前端成本观察右上角新增排序下拉（默认、成本从低到高、成本从高到低、最新动向最近上榜优先），卡片新增红买绿卖的最新动向条，最新价后显示实时涨跌幅，FIFO 浮动盈亏按实时价重算。本机 8765 服务已重启。

## 用户意图与约束

- 中文 UI 与回复；净买入用红色、净卖出用绿色。
- 主程序仅标准库；前端原生单文件 JS，动态文本用 `esc()`/`attr()`。
- 不提交真实持仓、数据库运行变化、日志或构建产物。

## 已完成

- `lhb/analytics.py`：`get_seat_detail` 为每个 position 增加 `latest_event` 和 `change_pct`。
- `lhb/web.py`：`/api/seats/{alias}` 调用 `quotes.fetch_quotes` 批量为持仓组合附加实时行情，失败时静默回退日线数据。
- `web/app.js`：新增 `seatSortOptions`、`sortSeatPositions`；`renderSeatDrawerHtml` 支持排序下拉、最新动向条和实时涨跌幅/重算浮动盈亏；`handleChange` 处理 `seat-sort` 并保持滚动位置。
- `web/styles.css`：新增 `.seat-position-move`（`is-buy`/`is-sell`/`is-flat`）、`.seat-price-change`、`.seat-sort-tools`、`.seat-sort-select` 样式。
- `tests/test_seat_detail.py`：验证席位详情返回 `latest_event` 与 `change_pct`。
- 此前已完成：游资席位全屏与导航顺序调整、持仓截图 OCR、席位卡片改动、盘中买卖提示前一日对比及今日涨跌幅对照。

## 关键决策

- 排序在前端完成，后端默认仍保持“有估算持仓优先 + 活跃度降序”，避免影响其他调用方。
- 实时行情由后端在席位详情接口内批量获取（每 50 只一批），无行情或接口失败时回退到日线 `change_pct`，不额外新增接口或前端轮询。
- FIFO 浮动盈亏在存在实时价时按 `live_price / fifo_cost - 1` 前端重算，保证与显示的实时价一致。

## 工作区变更

本轮修改 `lhb/analytics.py`、`lhb/web.py`、`web/app.js`、`web/styles.css`、`tests/test_seat_detail.py`、`CHANGELOG.md`、`docs/ai/FEATURE_INDEX.md`、`docs/ai/ARCHITECTURE.md`、`docs/ai/HANDOFF.md`；工作区还包含此前未提交的 OCR、席位卡片、前一日对比、全屏席位等改动以及 `data/lhb_radar.db` 运行变化。未提交、未推送。

## 验证结果

- `python -m unittest tests.test_seat_detail tests.test_stock_detail_events -v`：2 项通过。
- `python -m unittest discover -s tests -q`：100 项中 93 项通过，7 项 `test_agent_notifier` 因本机 PowerShell 输出编码错误失败，与本次改动无关；`git diff --check`：通过。
- `node --check web/app.js`：通过。
- 8765 服务 `/api/seats/章盟主?window=30`：105 条组合均带 `live_price` / `live_change_pct`（如 000678 实时 18.81 / +0.70%）、`change_pct`、`latest_event`，接口耗时约 0.9 秒。
- headless Edge + CDP 冒烟（1600×1100）：成本观察排序下拉 4 个选项正常；默认首卡“襄阳轴承”显示“最新动向 12-17 净买入 +8042万 买 8254万 / 卖 212万”和“最新价（实时）18.81 +0.70%”（红色 `rgb(180,44,33)`）；成本升序首项 2.47、降序首项 114.60、最新动向排序前几项日期为 12-18 / 12-17；截图目视布局正常。

## 下一步

用户刷新页面并打开游资席位详情即可使用排序与卡片新增信息。

## 风险与待确认

- 席位详情接口现在会请求实时行情，首次打开约增加 0.5–1 秒；行情不可用时自动回退日线数据。
- 工作区存在多轮未提交改动与 `data/lhb_radar.db` 运行变化，未运行 `checkpoint --push`；跨设备同步前需按任务拆分暂存并排除数据库运行变化。

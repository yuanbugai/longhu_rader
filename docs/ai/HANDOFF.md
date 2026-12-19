# 当前工作交接

> 这是跨电脑、跨 Agent 的实时工作记忆。开始任务前先读，结束任务前替换过期内容，不要追加聊天流水账。

<!-- HANDOFF_META_START -->
- 更新时间: 2026-12-19T08:54:00Z
- 分支: `main`
- 基线提交: `ea29e8c`
- 快照包含变更: `.codex/notifications/notify-turn-complete.ps1`, `README.md`, `CHANGELOG.md`, `docs/ai/ARCHITECTURE.md`, `docs/ai/FEATURE_INDEX.md`, `docs/ai/HANDOFF.md`, `docs/ai/STATE.md`, `docs/ai/VERIFY.md`, `lhb/holdings_alerts.py`, `lhb/intraday_market.py`, `lhb/stock_intelligence.py`, `lhb/web.py`, `scripts/install_agent_notifier.py`, `tests/test_agent_notifier.py`, `tests/test_holdings_alerts.py`, `tests/test_intraday_market.py`, `tests/test_stock_intelligence.py`, `web/app.js`, `web/index.html`, `web/styles.css`
<!-- HANDOFF_META_END -->

## 当前目标

修复峨眉山 A 等股票详情页错误显示“概念不可用 / 接口不存在”的问题，确认概念、F10 业务说明和巨潮官方公告均由当前服务正常返回。

## 当前状态

问题根因已确认并处理：8765 端口原先运行的是新增单股 intelligence 路由之前的旧服务进程，因此浏览器收到 404“接口不存在”。已结束该旧进程并启动当前代码服务；`000888` 现在返回 12 个有效概念、6 条 F10 业务说明、6 条巨潮官方公告，`errors=[]`。概念中包含“旅游概念、旅游酒店、文娱消费、自然景区、冰雪经济”，不是东方财富或同花顺抓取失败。概念黑名单同时补充了“昨日高振幅”“昨日涨停_含一字”“昨日连板_含一字”“昨日触板_含一字”等行情状态标签，404 文案也改为提示重启服务版本。

## 用户意图与约束

- 概念要覆盖“华为昇腾”“DeepSeek概念”等市场常用题材，并优先显示在持仓行。
- 消息面只展示官方公告标题、披露时间和 PDF 原文，不接自媒体聚合，不让模型生成摘要，也不把 F10 说明标成实时新闻。
- 概念和公告异步加载，不阻塞持仓行情、盈亏和原有重点异动提醒。
- 中文 UI 与文档；主程序保持纯标准库；前端保持原生单文件 JS。
- 不提交真实持仓、数据库运行变化、日志或构建产物。

## 已完成

- 新增 `lhb/stock_intelligence.py`：聚合东方财富 F10 概念分类、主营业务/核心竞争力说明和巨潮资讯网公告。
- 新增 `GET /api/holdings/intelligence` 与 `GET /api/stocks/{code}/intelligence`，按股票并行请求并隔离单股票、单数据源失败。
- 持仓行和股票详情页新增概念标签，优先展示 DeepSeek、华为昇腾、鸿蒙、算力、人工智能等常见题材；点击标签或“全部 N”打开详情弹窗。
- 股票详情页使用独立 `stockDetailIntelligence` 状态和摘要槽位异步刷新，不触发 `renderDrawer()` 整页重绘。
- 详情弹窗包含“所属概念”“主营业务与竞争力”“最新公司公告”；公告只接受巨潮官方 `static.cninfo.com.cn/finalpage/...PDF` 链接。
- 概念/公告缓存 5 分钟，F10 与巨潮 `orgId` 缓存 6 小时；离开持仓页会取消请求和计时器并清理弹窗状态。
- 新增 `tests/test_stock_intelligence.py`，覆盖概念过滤、F10 解析、公告去重、官方链接、市场参数、缓存和失败降级。
- 单股概念接口增加行情状态标签过滤；前端请求遇到 404 时提示“服务版本尚未更新，请重启龙虎雷达后重试”，不再把接口不存在误报成概念源不可用。

## 关键决策

- 概念源采用东方财富 F10 分类接口，因为本机访问 `push2.eastmoney.com` 持续断连。
- 公司公告直接取巨潮资讯网官方披露，标题、日期和 PDF 链接不经过模型改写，确保消息面是一手来源。
- 概念、F10 说明和公告互不阻塞；F10 不标注为实时新闻，页面明确区分分类资料和公司公告。
- 浏览器显示“概念不可用”时先核对运行中的服务版本；本次是旧进程没有加载新增路由，并非数据源缺失。更新代码后必须重启服务，不能只刷新页面。
- 当前工作区混有上一项持仓重点异动、通知器改动及 `data/lhb_radar.db` 运行变化，未整体暂存、未提交、未推送。

## 工作区变更

本次在原有概念功能上补充状态标签过滤、404 版本提示和回归测试，并已重启本机 8765 服务。此前持仓重点异动、通知器改动和概念功能改动继续保留；`data/lhb_radar.db` 运行变化未回退、未提交。

## 验证结果

- `python -m unittest tests.test_stock_intelligence -v`：9 项通过。
- `python -m unittest discover -s tests -q`：93 项通过。
- `node --check web\app.js`：通过。
- `git diff --check`：通过。
- 当前 8765 服务实时检查：`GET /api/stocks/000888/intelligence` 返回峨眉山 A、12 个概念、6 条 F10 说明、6 条巨潮官方公告、`errors=[]`；健康检查返回 `ok=true`。
- 隔离临时服务接口检查：`/api/holdings/intelligence` 返回 2 只持仓、无部分错误；`/api/stocks/002261/intelligence` 返回“拓维信息”、19 个筛选后概念、6 条 F10 说明和 6 条公告，链接全部为巨潮官方 PDF。
- headless Edge + CDP 冒烟：股票详情页摘要显示“DeepSeek概念”“华为昇腾”“华为鲲鹏”及“全部 19 / 公告 6”；弹窗显示完整概念、6 条 F10 业务说明和 6 条仅指向 `static.cninfo.com.cn` 的官方 PDF；打开、关闭弹窗后详情抽屉与 K 线容器保持，桌面与 390px 手机视口均无横向溢出。

## 下一步

本次修复已完成。用户刷新浏览器即可查看峨眉山 A 的概念与公告；其他设备拉取更新后需重启龙虎雷达服务，确保新路由被加载。跨设备同步前仍需按任务拆分暂存和提交，保留并排除无关改动与 `data/lhb_radar.db`。

## 风险与待确认

- 概念和公告来自东方财富/巨潮公开接口，数据源不可用时会显示已有内容或“暂时不可用”，不会伪造实时消息。
- 概念分类可能随数据源调整；当前通过黑名单排除指数、估值、资金风格和状态标签。
- 旧服务进程没有新增路由时会返回 404；现在前端会明确提示重启服务，但部署流程仍需保证代码更新后重启进程。
- 当前 `python` 别名不可用，本机验证使用 Python 3.15；其他设备需使用 Python 3.10+。
- 工作区存在无关未提交改动，因此本轮没有运行 `checkpoint --push`。

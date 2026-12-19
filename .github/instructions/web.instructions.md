---
applyTo: "web/**"
---

- `web/app.js` 是原生 JS 单文件，没有构建步骤、npm 或外部库。
- 先按函数名或 `data-action` 用 `rg` 定位，不要整文件读取。
- 动态文本用 `esc()`，属性值用 `attr()`。
- 修改后运行 `node --check web\app.js`；涉及 DOM、事件、轮询或 K 线时按 `docs/ai/VERIFY.md` 做浏览器冒烟。
- 功能与符号映射见 `docs/ai/FEATURE_INDEX.md`。

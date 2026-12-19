# GitHub Copilot 项目说明

先读仓库根目录的 `AGENTS.md`。它是精简常驻入口；架构、功能定位、验证和当前状态按其中文档表按需读取。

不要整文件读取 `web/app.js` 或大型 Python 模块；先用 `rg` 按函数名定位。修改后至少运行主程序单元测试与 `node --check web\app.js`。

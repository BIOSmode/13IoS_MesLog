# 功能更新记录

## 2026-04-27

- 初始化 13IoS MesLog 项目结构。
- 增加理财记录 Markdown 解析和渲染逻辑。
- 增加 PySide6 第一版 GUI。
- 增加 Obsidian 同步预览策略。
- 支持按日期展示多个独立组合表格，例如 `明月 - 老仓`、`明月 - 新仓`、`个人`。
- 增加组合饼状图，直观看持仓和子弹占比。
- 优化复制新日期逻辑，将上一最新记录的 `后` 初始化为新日期的 `前` 和 `后`。
- 生成同步预览前自动重算 `后`、`变动`、`持有` 和 `子弹`。
- 生成同步预览后直接弹窗展示 Markdown 内容。
- 增加应用图标资源，并接入 Windows 任务栏 AppUserModelID。
- 优化表格选中态颜色，避免系统深色高亮导致文字不可读。
- 增加本地 Codex skills：`create-feature-plan` 和 `auto-git-commit`。
- 验证：`python test/test_finance_markdown_parser.py` 通过，源码编译检查通过。

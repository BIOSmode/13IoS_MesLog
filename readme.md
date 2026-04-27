# 13IoS MesLog

13IoS 个人追踪理财工具。第一版使用 PySide6 构建桌面 GUI，本地结构化数据为主，Obsidian Markdown 作为可同步文档。当前日期下的每个账户-仓位组合会独立展示为一个表格，并配套饼状图。

## 运行

```bash
pip install -r requirements.txt
python main.py
```

## 测试

```bash
python test/test_finance_markdown_parser.py
```

## 数据同步

- 本地结构化数据：`resource/finance_records.json`
- Obsidian 源文档：配置在 `resource/user.json`
- 同步预览：`temp/obsidian_sync_preview.md`

程序不会直接覆盖 Obsidian 文档。需要先生成同步预览，再点击确认同步；同步前会检查 Obsidian 是否在导入后被修改，覆盖前会自动备份原文件。

生成同步预览时会自动处理数据：根据 `前` 和 `操作` 计算 `后`，并重算每个组合的 `变动`、`持有` 和 `子弹`。

复制新日期时，如果目标日期已存在，程序会要求选择取消、覆盖或合并。导入 Obsidian 前会检查本地是否有未同步修改；同步前会检查 Obsidian 是否在导入后发生变化，并显示冲突摘要。

日期列表支持右键删除某一天记录。删除先作用于本地结构化数据，之后仍需生成同步预览并确认同步，Obsidian 文档才会真正删除该日期。

当前 GUI 已完成第一阶段黑金主题优化，主页面、表格、饼图和弹窗使用统一的深色黑金视觉风格。

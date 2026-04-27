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

### 1.2 增加更完整的冲突检测与合并
**创建日期**: 2026-04-27

**来源文件**: `plans/1.feature_development_plan.md`

**新增文件**:
- `plans/plan_entries/1.2-conflict-detection-merge.md` - 实现计划

**概述**:
规划复制新日期、导入 Obsidian、同步 Obsidian 三个流程中的冲突检测与合并策略，目标是避免静默覆盖已有日期和本地未同步修改。

**实现进度**:
- 已完成第一阶段实现：
- 复制新日期时支持取消、覆盖、合并三种冲突处理。
- 导入 Obsidian 前增加本地未同步修改保护。
- 同步前增加 Obsidian 外部修改检测和冲突摘要弹窗。
- 增加 `test/test_finance_conflict_merge.py` 覆盖核心业务逻辑。

### 1.6 同步删除某日期
**创建日期**: 2026-04-27

**来源文件**: `plans/1.feature_development_plan.md`

**新增文件**:
- `plans/plan_entries/1.6-delete-date-sync.md` - 实现计划

**概述**:
规划在日期列表增加右键删除入口，先删除本地指定日期记录，再通过同步预览和确认同步将删除结果写回 Obsidian，同时复用现有未同步保护和冲突检测机制。

**实现进度**:
- 已完成第一阶段实现：
- 日期列表支持右键删除某日期。
- 删除前增加确认弹窗，明确仅先删除本地记录。
- 删除后标记本地未同步修改，继续走预览优先同步流程。
- 增加删除日期相关业务测试。

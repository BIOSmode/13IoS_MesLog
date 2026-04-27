---
name: create-feature-plan
description: 为 13IoS MesLog 的新功能、功能改善或已记录需求创建详细实现计划，或按已规划 plan 小步实现功能。当用户要求开发新功能、制定计划、创建 plan、实现 plans 中某项需求、继续某个功能迭代时触发此 skill。
---

# 创建功能实现 Plan Skill

使用此 skill 为当前仓库 `13IoS_MesLog` 创建或执行功能开发计划。项目是 PySide6 桌面应用，必须遵守 GUI/DRV 分离、`AppLogger` 日志、`ConfigMgr` 配置读写和小步迭代。

## 目录约定

- 需求目录：`plans/requirement/`
- 具体实现计划目录：`plans/plan_entries/`
- 总开发计划：`plans/2.feature_development_plan.md`
- 更新记录：`plans/feature_update_log.md`

plan_entries 文件命名格式：

```text
<主计划编号>.<子项编号>-<short-english-slug>.md
```

示例：

```text
2.1-portfolio-section-view.md
2.2-obsidian-sync-conflict-check.md
```

## 工作流程

### Step 1: 明确需求

先读取相关文件：

- `AGENTS.md`
- `readme.md`
- `plans/requirement/`
- `plans/2.feature_development_plan.md`
- 用户指定的代码文件或功能模块

如果需求涉及交互、同步策略、数据结构或覆盖写文件，且存在关键不确定点，先向用户提出少量具体问题。否则按项目现有约定做保守实现。

### Step 2: 创建实现计划

在 `plans/plan_entries/` 下创建中文 plan，内容包含：

1. 问题描述
2. 目标行为
3. 涉及文件
4. 数据结构或接口变化
5. GUI 修改方案
6. DRV 业务逻辑修改方案
7. 测试计划
8. 风险和回滚方式

计划要具体到文件和函数级别，避免只写抽象目标。

### Step 3: 更新计划索引

如果是新功能或改善项，更新 `plans/2.feature_development_plan.md`，补充：

- 功能标题
- 简短说明
- 状态：`已规划待实现`
- 对应 plan_entries 文件路径

### Step 4: 执行实现

实现时遵守：

- `*_gui.py` 只写界面和信号连接
- `*_drv.py` 写业务逻辑、数据处理和同步逻辑
- 日志使用 `AppLogger`
- 配置使用 `ConfigMgr`
- 不直接读写 Obsidian 源文档，除非通过同步流程并有预览/备份/冲突检查
- 新功能优先补单元测试，测试放到 `test/`

### Step 5: 验证

至少运行：

```bash
python test/test_finance_markdown_parser.py
python -c "from pathlib import Path; files=['main.py','modules/finance_drv.py','modules/finance_gui.py','modules/gui_drv.py','utils/config_mgr.py','utils/logger_drv.py']; [compile(Path(f).read_text(encoding='utf-8'), f, 'exec') for f in files]; print('compile ok')"
```

如果已安装 PySide6，再运行：

```bash
python main.py
```

GUI 程序启动后进入事件循环是正常现象；检查无导入错误或启动错误即可。

### Step 6: 记录进度

在 `plans/feature_update_log.md` 追加本次变更：

- 日期
- 需求或 plan 文件
- 修改文件
- 验证命令和结果
- 遗留问题

## 注意事项

- Plan 和过程记录使用中文。
- Git commit message 必须使用英文。
- 临时文件只能放在 `temp/`。
- 不要提交 `logs/`、`temp/`、`__pycache__/`、`.pyc`。
- 如果当前目录不是 git 仓库，完成实现后说明无法提交即可。

---
name: auto-git-commit
description: 为 13IoS MesLog 自动执行安全 git 提交流程，包括检查变更、运行测试、更新必要文档、生成英文 commit message 并提交。当用户要求提交代码、commit、git commit、保存本次修改或类似操作时触发此 skill。
---

# 自动 Git Commit Skill

使用此 skill 在当前仓库完成一次谨慎的 git commit。提交前必须确认修改内容、运行验证命令，并只添加明确相关的文件。

## 前置检查

1. 确认当前目录是 git 仓库：

```bash
git status --short
```

如果不是 git 仓库，停止 commit 流程并说明原因。

2. 查看变更：

```bash
git status --short
git diff -- <specific-files>
```

不要还原用户已有修改。若发现无关改动，保留但不要加入本次提交。

## 验证流程

优先运行：

```bash
python test/test_finance_markdown_parser.py
python -c "from pathlib import Path; files=['main.py','modules/finance_drv.py','modules/finance_gui.py','modules/gui_drv.py','utils/config_mgr.py','utils/logger_drv.py']; [compile(Path(f).read_text(encoding='utf-8'), f, 'exec') for f in files]; print('compile ok')"
```

如果已安装 PySide6，并且用户需要确认 GUI 可启动，再运行：

```bash
python main.py
```

GUI 进入事件循环不代表失败；如果需要关闭运行中的 GUI，再结束进程。

如果测试失败，停止提交并先修复，除非用户明确要求提交失败状态。

## 文档检查

根据实际改动更新必要文档：

- `readme.md`
- `plans/feature_update_log.md`
- `plans/requirement/*.md`
- `plans/plan_entries/*.md`

不要运行不存在的文档生成脚本。

## 添加文件

使用明确路径添加文件，禁止使用 `git add -A` 或 `git add .`。

示例：

```bash
git add modules/finance_drv.py modules/finance_gui.py test/test_finance_markdown_parser.py readme.md
```

不要添加：

- `logs/`
- `temp/`
- `__pycache__/`
- `*.pyc`
- 任何备份文件或敏感文件

## Commit Message

commit message 必须使用英文，格式：

```text
<type>(<scope>): <subject>

<body>
```

常用 type：

- `feat`: 新功能
- `fix`: 修复问题
- `docs`: 文档
- `test`: 测试
- `refactor`: 重构
- `chore`: 工具或配置

要求：

- subject 简短、祈使或描述式均可，但必须清晰。
- body 说明关键行为变化和验证结果。
- 禁止添加 `Co-authored-by`。

## 提交流程

1. 运行验证命令。
2. 查看 `git diff`，确认提交范围。
3. `git add <specific-files>`。
4. `git diff --cached` 复核暂存内容。
5. 执行：

```bash
git commit -m "<subject>" -m "<body>"
```

6. 最终反馈：

- commit hash
- commit message
- 验证命令结果
- 未提交的无关修改（如果存在）

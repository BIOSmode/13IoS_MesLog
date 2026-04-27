# AGENTS.md
本文件为 Codex (Codex.ai/code) 在本仓库工作时提供指导。

## 项目信息
- 项目名称：13IoS 的个人追踪理财的工具
- 技术栈：Python

## 整体架构
本项目是基于 PySide6 开发的桌面工具箱应用，采用严格的模块化架构，将 GUI 组件与业务逻辑分离。

### 核心结构
- **入口文件**：`main.py` 初始化日志系统并启动主窗口
- **主窗口**：`modules/gui_drv.py` 提供主窗口框架、导航栏和页面切换逻辑（基于 QStackedWidget 实现）
- **工具层**：
  - `utils/logger_drv.py`：全局 `AppLogger` 单例，统一将日志输出到控制台和 `logs/` 目录下按日期命名的文件
  - `utils/config_mgr.py`：配置管理器单例，负责加载和保存 `resource/user.json` 中的用户配置以及 `resource/shortcut_commands.json` 中的快捷命令配置
- **计划目录**: `plans/` 提供后续的开发计划和当前的进度记录
  - `1.feature_migration_from_old.md` - 从 WaitToRefactor 文件夹移植旧功能的详细计划
  - `2.feature_development_plan.md` - 新功能开发计划和灵感记录
  - `feature_update_log.md` - 功能移植/开发的进度跟踪记录
  - `plan_entries\` - 用来存放 plan mode 自动生成的具体的 plan
  - `requirement\` - 用来存放具体的需求

### 功能模块
所有模块均遵循 `*_gui.py`（UI 组件）/ `*_drv.py`（业务逻辑）的分离模式：


### 核心约定
- 所有日志必须使用全局 `AppLogger`，禁止使用 print 语句或本地日志实例
- 所有配置读写必须通过 `ConfigMgr` 单例，禁止直接读写 JSON 文件
- 新增功能模块时必须遵循 GUI/DRV 分离模式，并在 `modules/gui_drv.py` 中注册新页面
- 开发新功能时应根据需求首先确认 unit test 的输入输出，unit test 可放在 `test` 文件夹中
- 尽可能的以小步迭代的方式开发，修改后需要运行应用以确定修改可通过 unit test 测试且不影响主程序的正常运行
- 中间文件应该只在 project 文件夹内部，避免产生对外部的路径依赖，临时产生的文件 (包括项目或者某个任务) 都放在 temp 这个临时文件夹里，如果是功能需要而产生的临时脚本，应该在使用后清理

## 代码风格规范
### 命名规则
- 文件全部使用英文命名，全小写+下划线命名法
- 类名使用大驼峰命名法：例如 `MainWindow`、`DbgOnlinePage`
- 函数/方法名采用大驼峰命名法，在不造成歧义的情况下尽可能缩写：例如 `SaveWinPos`
- 变量名使用小驼峰命名法，即第一个单次/前缀首字母小写，后续每个单次首字母大写，非专有名词缩写不要出现连续大写字母：例如 `ddrAddr`,`bIsAworBoot`
  - 按需增加前缀：g:全局变量 b: bool 类型变量 p: 指针类型变量 c: class 类型
- 常量使用全大写下划线命名法：例如 `MAX_WIDTH`、`DEFAULT_CONFIG`

### 注释规则
- 所有类、公共方法必须添加中文 docstring 注释说明功能
- 复杂逻辑块需要添加单行中文注释说明思路
- 禁止添加无意义注释，代码本身应尽可能做到自解释

### 架构规则
- 严格遵守 GUI 与业务逻辑分离原则：`*_gui.py` 仅编写界面相关代码，业务逻辑全部放到 `*_drv.py` 中
- 所有配置读写必须通过 ConfigManager 单例，禁止直接操作 JSON 文件
- 所有日志必须使用全局 AppLogger，禁止使用 print 语句输出信息
- 新增功能模块必须遵循现有目录结构和命名规范

### 编码规则
- 函数应尽可能功能明确。避免太长和嵌套过深
- 重复代码应考虑提炼或重构
- 废弃代码应及时清理
- **Git Commit Message**: 所有 git commit message 必须使用英文

## 常用命令
### 安装依赖
安装所需依赖包：
```bash
pip install pyside6 jira paramiko
```
### 运行应用
启动主程序：
```bash
python main.py
```
### 运行测试
运行单个测试文件：
```bash
python test/test_jira_gui.py
```
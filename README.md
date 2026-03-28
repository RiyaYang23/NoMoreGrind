# NoMoreGrind

NoMoreGrind 是一个基于 PySide6 的桌面健康提醒工具，用来识别用户是否处于持续工作状态，并在合适的时候给出休息、喝水、站立和强提醒。

这个 `up_load` 文件夹是整理后可上传到 GitHub 的版本：
- 保留了主要运行代码
- 去掉了缓存文件和运行日志
- 清空了用户自己的工作区记录，方便其他用户首次使用时自行配置

## 功能简介

- 前台窗口识别
  - 识别当前活动窗口的进程名和标题
  - 支持软件类工作区和网页类工作区匹配
- 工作 / 休息状态切换
  - 根据当前窗口是否属于工作区，自动进入 `Working` 或 `Resting`
- 时间累计
  - 统计连续工作时间和休息时间
- 提醒系统
  - 白天模式与夜间模式使用不同提醒规则
  - 支持普通提醒和全屏强提醒
- 调试模式
  - 支持独立的加速测试入口

## 环境要求

- Python 3.10 及以上
- Windows 系统

依赖见 [requirements.txt](/C:/Users/yangz/Desktop/BME3200%20HW2/part2/health-tracker/up_load/requirements.txt)：

```txt
psutil>=5.0.0
PySide6>=6.0.0
```

## 安装方法

在项目根目录打开终端后执行：

```bash
pip install -r requirements.txt
```

## 运行方式

### 正常模式

```bash
python main.py
```

特点：
- 正常时间流速
- 适合日常使用

### 调试模式

```bash
python debug_run.py
```

特点：
- 独立入口，不影响正常模式
- 启动后默认从 `08:00` 开始模拟
- 使用加速时间流，便于快速测试提醒逻辑

## 使用指南

### 1. 启动程序

运行 `python main.py` 后，会打开主窗口。

### 2. 添加工作区

点击主界面的 `Workspace Settings` 按钮：

- 在输入框中输入工作区关键词
  - 例如：`vscode`、`pycharm`、`overleaf`、`scholar`
- 点击 `Add Workspace`
- 工作区会自动保存到 `user_workspace.json`

下次重新打开程序时，这些工作区会自动恢复，不需要重新输入。

### 3. 开始监控

点击 `Start Monitoring` 后，程序会：

- 持续检测前台窗口
- 判断当前是否处于工作状态
- 累计工作时间和休息时间
- 在达到提醒阈值后弹出提示

### 4. 查看日志

运行过程中会生成匹配日志文件：

`data/runtime_match.log`

这个文件会在每次启动时覆盖重写，只保留当前运行的日志内容。

## 工作区说明

本上传版本已经清空了用户自己的工作区记录：

- [user_workspace.json](/C:/Users/yangz/Desktop/BME3200%20HW2/part2/health-tracker/up_load/user_workspace.json) 为默认空配置
- `data` 目录不包含你的个人数据库和日志

这样其他用户下载后可以直接录入自己的工作区。

## 项目结构

```txt
up_load/
├─ core/                  核心逻辑
├─ ui/                    界面代码
├─ data/                  运行时数据目录
├─ app_bootstrap.py       启动封装
├─ main.py                正常模式入口
├─ debug_run.py           调试模式入口
├─ config.py              配置文件
├─ requirements.txt       依赖列表
├─ user_workspace.json    用户工作区配置
└─ README.md              中文说明文档
```



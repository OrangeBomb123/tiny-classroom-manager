# 学校机房管理软件 - 实施计划

## 项目概述

本项目旨在开发一个类似极域课堂管理软件的学校机房管理系统，采用纯C/S架构。教师端既是服务器也是桌面应用，学生端为独立客户端，部署在学校局域网内。系统使用现代Python架构，基于uv包管理器，具备完备的单元测试。

### 核心功能

| 功能模块 | 描述 | 优先级 |
| :--- | :--- | :--- |
| **屏幕广播** | 教师屏幕实时广播给所有学生 | 高 |
| **屏幕监控** | 教师实时查看学生屏幕 | 高 |
| **远程控制** | 教师远程控制学生电脑 | 高 |
| **屏幕锁定** | 锁定学生屏幕，强制学生专注 | 高 |
| **文件分发** | 教师向学生分发文件 | 中 |
| **分组教学** | 将学生分成小组进行教学 | 中 |
| **课堂点名** | 查看学生在线状态 | 中 |

---

## 技术架构

### 技术栈

| 层次 | 技术 | 版本 | 说明 |
| :--- | :--- | :--- | :--- |
| **包管理器** | uv | 0.4+ | 现代Python包管理器 |
| **教师端** | Python + PyQt6 | 6.5+ | 桌面应用，集成服务器功能 |
| **学生端** | Python + PyQt6 | 6.5+ | 桌面客户端 |
| **实时通信** | WebSocket | - | 屏幕广播、监控、指令传输 |
| **远程控制** | VNC协议 | - | 通过rfb协议实现远程桌面 |
| **数据库** | SQLite | 3.40+ | 教师端本地存储配置和日志 |
| **测试框架** | pytest | 8.0+ | 单元测试和集成测试 |
| **代码质量** | ruff | 0.5+ | 代码检查工具 |
| **类型检查** | mypy | 1.8+ | 静态类型检查 |

### 系统架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                    教师端 (Teacher Server)                       │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    PyQt6 桌面应用                          │  │
│  │  [屏幕广播] [屏幕监控] [远程控制] [屏幕锁定] [文件分发]    │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    WebSocket 服务器                        │  │
│  │  [连接管理] [消息路由] [屏幕转发] [指令分发]                │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    SQLite 数据库                           │  │
│  │  [学生信息] [设备配置] [课堂日志]                          │  │
│  └───────────────────────────────────────────────────────────┘  │
└────────────────────────────┬─────────────────────────────────────┘
                             │ 局域网 (WebSocket)
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│    学生端 1     │ │    学生端 2     │ │    学生端 N     │
│  PyQt6 客户端   │ │  PyQt6 客户端   │ │  PyQt6 客户端   │
│ [接收广播]      │ │ [接收广播]      │ │ [接收广播]      │
│ [发送屏幕]      │ │ [发送屏幕]      │ │ [发送屏幕]      │
│ [远程控制]      │ │ [远程控制]      │ │ [远程控制]      │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

---

## 项目结构（现代Python架构）

```
classroom_manager/
├── .github/
│   └── workflows/
│       └── ci.yml                        # CI/CD配置
├── teacher/                              # 教师端包
│   ├── pyproject.toml                    # 项目配置
│   ├── src/
│   │   └── classroom_teacher/
│   │       ├── __init__.py
│   │       ├── __main__.py               # 入口点
│   │       ├── app.py                    # 应用启动
│   │       ├── config.py                 # 配置管理
│   │       ├── ui/                       # UI组件
│   │       │   ├── __init__.py
│   │       │   ├── main_window.py        # 主窗口
│   │       │   ├── student_list.py       # 学生列表
│   │       │   ├── broadcast_panel.py    # 屏幕广播面板
│   │       │   ├── monitor_panel.py      # 屏幕监控面板
│   │       │   ├── remote_control.py     # 远程控制
│   │       │   └── file_distribution.py  # 文件分发
│   │       ├── server/                   # 服务器模块
│   │       │   ├── __init__.py
│   │       │   ├── websocket_server.py   # WebSocket服务器
│   │       │   ├── connection_manager.py # 连接管理
│   │       │   └── message_handler.py    # 消息处理
│   │       ├── core/                     # 核心模块
│   │       │   ├── __init__.py
│   │       │   ├── database.py           # 数据库操作
│   │       │   ├── screen_capture.py     # 屏幕捕获
│   │       │   ├── vnc_client.py         # VNC客户端
│   │       │   └── file_transfer.py      # 文件传输
│   │       └── models/                   # 数据模型
│   │           ├── __init__.py
│   │           ├── student.py            # 学生模型
│   │           ├── class_model.py        # 班级模型
│   │           └── log.py                # 日志模型
│   ├── tests/                            # 单元测试
│   │   ├── __init__.py
│   │   ├── conftest.py                   # pytest配置
│   │   ├── test_server/
│   │   │   ├── test_connection_manager.py
│   │   │   ├── test_message_handler.py
│   │   │   └── test_websocket_server.py
│   │   ├── test_core/
│   │   │   ├── test_database.py
│   │   │   └── test_file_transfer.py
│   │   └── test_models/
│   │       ├── test_student.py
│   │       └── test_class_model.py
│   └── .ruff.toml                        # ruff配置
│
└── student/                              # 学生端包
    ├── pyproject.toml                    # 项目配置
    ├── src/
    │   └── classroom_student/
    │       ├── __init__.py
    │       ├── __main__.py               # 入口点
    │       ├── app.py                    # 应用启动
    │       ├── config.py                 # 配置管理
    │       ├── ui/                       # UI组件
    │       │   ├── __init__.py
    │       │   ├── main_window.py        # 主窗口
    │       │   ├── broadcast_viewer.py   # 广播接收显示
    │       │   └── lock_screen.py        # 屏幕锁定界面
    │       ├── network/                  # 网络模块
    │       │   ├── __init__.py
    │       │   ├── websocket_client.py   # WebSocket客户端
    │       │   └── vnc_server.py         # 本地VNC服务
    │       └── core/                     # 核心模块
    │           ├── __init__.py
    │           ├── screen_capture.py     # 屏幕捕获
    │           └── file_receiver.py      # 文件接收
    ├── tests/                            # 单元测试
    │   ├── __init__.py
    │   ├── conftest.py                   # pytest配置
    │   ├── test_network/
    │   │   ├── test_websocket_client.py
    │   │   └── test_vnc_server.py
    │   └── test_core/
    │       └── test_file_receiver.py
    └── .ruff.toml                        # ruff配置
```

---

## 核心功能实现方案

### 1. 屏幕广播

**流程**:
1. 教师端捕获屏幕，压缩为JPEG格式
2. 通过WebSocket发送到所有连接的学生客户端
3. 学生客户端接收并实时显示教师屏幕

**技术实现**:
- 教师端：使用 `mss` 库进行屏幕捕获
- 压缩：使用 `PIL` 进行JPEG压缩（质量60-70%）
- WebSocket：异步广播模式，帧率约5-10 FPS

### 2. 屏幕监控

**流程**:
1. 教师端选择要监控的学生
2. 服务器向该学生发送监控请求
3. 学生端开始捕获屏幕并发送到服务器
4. 教师端实时显示学生屏幕

**技术实现**:
- 学生端：使用 `mss` 库进行屏幕捕获
- WebSocket：一对一通信，可同时监控多个学生
- 帧率控制：约5 FPS

### 3. 远程控制

**流程**:
1. 教师端请求远程控制学生电脑
2. 学生端启动VNC服务器
3. 教师端建立VNC连接
4. 教师端发送鼠标/键盘事件，接收屏幕更新

**技术实现**:
- 使用 `vncdotool` 作为VNC客户端
- 学生端使用 `tightvncserver`
- 协议：RFB协议通过TCP直接连接

### 4. 屏幕锁定

**流程**:
1. 教师端发送锁定指令（可选择单个或全部学生）
2. 服务器广播指令到目标学生客户端
3. 学生客户端显示全屏锁定界面
4. 教师端发送解锁指令解除锁定

**技术实现**:
- 学生端：使用 PyQt6 全屏无边框窗口覆盖所有内容
- 锁定界面显示教师消息，禁止关闭

### 5. 文件分发

**流程**:
1. 教师端选择要分发的文件和目标学生
2. 服务器通过WebSocket发送文件数据
3. 学生客户端接收文件并保存到指定目录

**技术实现**:
- 文件分片传输：每片1024字节
- 进度反馈：实时显示传输进度
- 断点续传：支持失败重试

---

## 实施步骤

### 阶段一：项目初始化与基础框架（第1-2天）

| 任务 | 描述 | 状态 |
| :--- | :--- | :--- |
| 1.1 | 使用uv初始化教师端和学生端项目 | 已执行 |
| 1.2 | 配置pyproject.toml（依赖、脚本、入口点） | 已执行 |
| 1.3 | 安装基础依赖（PyQt6、websockets、mss、Pillow） | 已执行 |
| 1.4 | 配置ruff和mypy | 已执行 |
| 1.5 | 教师端：实现WebSocket服务器 | 已执行 |
| 1.6 | 学生端：实现WebSocket客户端 | 已执行 |
| 1.7 | 实现基础消息通信协议 | 已执行 |
| 1.8 | 编写核心模块单元测试 | 已执行 |

### 阶段二：核心功能开发（第3-6天）

| 任务 | 描述 | 状态 |
| :--- | :--- | :--- |
| 2.1 | 教师端：实现屏幕广播功能 | 待执行 |
| 2.2 | 学生端：实现广播接收和显示 | 待执行 |
| 2.3 | 教师端：实现屏幕监控功能 | 待执行 |
| 2.4 | 学生端：实现屏幕发送 | 待执行 |
| 2.5 | 教师端：实现远程控制功能 | 待执行 |
| 2.6 | 学生端：实现VNC服务集成 | 待执行 |
| 2.7 | 教师端：实现屏幕锁定控制 | 待执行 |
| 2.8 | 学生端：实现屏幕锁定界面 | 待执行 |
| 2.9 | 编写功能模块单元测试 | 待执行 |

### 阶段三：辅助功能开发（第7-8天）

| 任务 | 描述 | 状态 |
| :--- | :--- | :--- |
| 3.1 | 教师端：实现文件分发功能 | 待执行 |
| 3.2 | 学生端：实现文件接收功能 | 待执行 |
| 3.3 | 教师端：实现分组教学功能 | 待执行 |
| 3.4 | 教师端：实现课堂点名功能 | 待执行 |
| 3.5 | 教师端：实现数据库和配置管理 | 待执行 |
| 3.6 | 编写辅助功能单元测试 | 待执行 |

### 阶段四：测试、优化与打包（第9-10天）

| 任务 | 描述 | 状态 |
| :--- | :--- | :--- |
| 4.1 | 运行全部单元测试 | 待执行 |
| 4.2 | 运行ruff代码检查 | 待执行 |
| 4.3 | 运行mypy类型检查 | 待执行 |
| 4.4 | 局域网多客户端集成测试 | 待执行 |
| 4.5 | 性能优化（屏幕捕获、带宽控制） | 待执行 |
| 4.6 | Bug修复和稳定性改进 | 待执行 |
| 4.7 | 使用uv打包成可执行文件 | 待执行 |

---

## 依赖管理（uv）

### 教师端 pyproject.toml 配置

```toml
[build-system]
requires = ["uv>=0.4"]
build-backend = "uv.build"

[project]
name = "classroom-teacher"
version = "0.1.0"
description = "学校机房管理软件 - 教师端"
requires-python = ">=3.11"
dependencies = [
    "PyQt6==6.5.0",
    "PyQt6-sip==13.5.0",
    "websockets==11.0.3",
    "mss==11.0.0",
    "Pillow==10.0.0",
    "pywin32==306",
    "vncdotool==1.2.0",
    "pydantic==2.5.0",
]

[project.scripts]
classroom-teacher = "classroom_teacher.app:main"

[tool.uv.scripts]
start = "classroom_teacher.app:main"
test = "pytest"
lint = "ruff check"
typecheck = "mypy"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]

[tool.ruff]
line-length = 88
select = ["E", "W", "F", "I", "B", "C"]

[tool.mypy]
python_version = "3.11"
strict = true
```

### 学生端 pyproject.toml 配置

```toml
[build-system]
requires = ["uv>=0.4"]
build-backend = "uv.build"

[project]
name = "classroom-student"
version = "0.1.0"
description = "学校机房管理软件 - 学生端"
requires-python = ">=3.11"
dependencies = [
    "PyQt6==6.5.0",
    "PyQt6-sip==13.5.0",
    "websockets==11.0.3",
    "mss==11.0.0",
    "Pillow==10.0.0",
    "pywin32==306",
    "pydantic==2.5.0",
]

[project.scripts]
classroom-student = "classroom_student.app:main"

[tool.uv.scripts]
start = "classroom_student.app:main"
test = "pytest"
lint = "ruff check"
typecheck = "mypy"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]

[tool.ruff]
line-length = 88
select = ["E", "W", "F", "I", "B", "C"]

[tool.mypy]
python_version = "3.11"
strict = true
```

### 开发依赖

```toml
[dev-dependencies]
pytest = "^8.0"
pytest-asyncio = "^0.23"
pytest-mock = "^3.12"
ruff = "^0.5"
mypy = "^1.8"
types-pillow = "^10.0"
types-websockets = "^11.0"
```

---

## 测试策略

### 单元测试覆盖范围

| 模块 | 测试内容 | 优先级 |
| :--- | :--- | :--- |
| **server/connection_manager** | 连接管理、客户端注册/注销、广播消息 | 高 |
| **server/message_handler** | 消息解析、路由分发、指令处理 | 高 |
| **core/database** | CRUD操作、数据持久化、查询优化 | 高 |
| **core/screen_capture** | 屏幕捕获、图像压缩、帧率控制 | 中 |
| **core/file_transfer** | 文件分片、进度跟踪、断点续传 | 中 |
| **network/websocket_client** | 连接建立、消息发送、异常处理 | 高 |
| **models/** | 数据模型验证、业务规则检查 | 中 |

### 测试命令

```bash
# 运行全部测试
uv run pytest

# 运行指定模块测试
uv run pytest tests/test_server/

# 运行测试并生成覆盖率报告
uv run pytest --cov=src

# 运行ruff代码检查
uv run ruff check

# 运行mypy类型检查
uv run mypy
```

---

## 消息通信协议

### 消息格式

所有消息采用JSON格式，通过WebSocket传输：

```json
{
  "type": "message_type",
  "data": { ... },
  "timestamp": 1699999999.999
}
```

### 消息类型

| 类型 | 方向 | 描述 |
| :--- | :--- | :--- |
| `client_connect` | 学生→教师 | 学生客户端连接 |
| `client_disconnect` | 学生→教师 | 学生客户端断开 |
| `broadcast_start` | 教师→学生 | 开始屏幕广播 |
| `broadcast_stop` | 教师→学生 | 停止屏幕广播 |
| `broadcast_frame` | 教师→学生 | 广播屏幕帧 |
| `monitor_start` | 教师→学生 | 开始监控指定学生 |
| `monitor_stop` | 教师→学生 | 停止监控 |
| `monitor_frame` | 学生→教师 | 监控屏幕帧 |
| `remote_control_start` | 教师→学生 | 请求远程控制 |
| `remote_control_stop` | 教师→学生 | 停止远程控制 |
| `lock_screen` | 教师→学生 | 锁定屏幕 |
| `unlock_screen` | 教师→学生 | 解锁屏幕 |
| `file_distribute` | 教师→学生 | 文件分发 |
| `file_data` | 教师→学生 | 文件数据 |
| `file_complete` | 学生→教师 | 文件接收完成 |

---

## 风险与应对

| 风险 | 描述 | 应对措施 |
| :--- | :--- | :--- |
| **网络带宽** | 屏幕广播占用大量带宽 | 降低帧率（5-10 FPS）、压缩图像质量（JPEG 60-70%） |
| **防火墙限制** | 学校防火墙可能阻止连接 | 使用标准端口（8765）、提供端口配置选项 |
| **性能问题** | 学生端屏幕捕获影响性能 | 使用高效的 `mss` 库、可配置捕获区域 |
| **兼容性** | 不同操作系统兼容性问题 | 优先支持Windows（学校机房主流） |
| **安全性** | 远程控制可能被滥用 | 实施连接验证、操作日志记录 |

---

## 后续扩展

完成基础版本后，可考虑以下扩展功能：
1. **电子白板**：教师端电子白板功能
2. **作业提交**：学生通过客户端提交作业
3. **考试模式**：限制学生访问特定网站和应用
4. **多教师支持**：支持多个教师同时管理
5. **统计报表**：上课时长、设备使用情况统计
6. **移动端查看**：支持手机查看学生状态

---

## 开发规范

### 代码风格
- Python：遵循 PEP 8 规范
- 使用ruff进行代码检查
- 使用mypy进行类型检查
- 统一缩进：4 个空格

### 命名规范
- 文件：小写字母 + 下划线（snake_case）
- 类：大驼峰风格（PascalCase）
- 函数/变量：下划线风格（snake_case）
- 常量：全大写 + 下划线（UPPER_SNAKE_CASE）

### Git 规范
- 分支管理：main（主分支）、develop（开发分支）、feature/*（功能分支）
- Commit 信息：`feat: 添加屏幕广播功能`、`fix: 修复远程控制连接问题`、`test: 添加单元测试`

### 测试规范
- 所有核心模块必须有单元测试
- 测试覆盖率目标：≥80%
- 测试文件与源码文件一一对应

---

**文档版本**: v3.0（现代Python架构 + uv + 单元测试）  
**创建日期**: 2026-06-26  
**适用项目**: 学校机房管理软件
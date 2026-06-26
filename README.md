> [!WARNING]
>
> This project is under development. Do not use in production.

> [!IMPORTANT]
>
> This project includes code written by AI. Don't trust code quality.

# Tiny Classroom Manager

A C/S architecture school computer lab management system. The teacher app acts as both server and desktop application, while the student app runs as an independent client, deployed within the school LAN.

## Features

| Feature | Description |
| :--- | :--- |
| Screen Broadcast | Teacher's screen is broadcast to all students in real time |
| Screen Monitor | Teacher views student screens in real time |
| Remote Control | Teacher remotely controls student computers (VNC) |
| Screen Lock | Lock student screens to keep them focused |
| File Distribution | Teacher distributes files to students |

## Tech Stack

- **Language**: Python >=3.11
- **GUI**: PyQt6
- **Communication**: WebSocket (websockets)
- **Remote Control**: VNC protocol (vncdotool)
- **Screen Capture**: mss + Pillow
- **Database**: SQLite (pywin32)
- **Package Manager**: uv
- **Data Validation**: pydantic

## Project Structure

```
classroom_manager/
├── teacher/                    # Teacher app
│   ├── src/classroom_teacher/
│   │   ├── app.py              # Application entry
│   │   ├── config.py           # Configuration
│   │   ├── protocol.py         # Communication protocol
│   │   ├── ui/                 # UI components
│   │   ├── server/             # WebSocket server
│   │   ├── core/               # Core modules (database, screen capture, file transfer)
│   │   └── models/             # Data models
│   ├── tests/
│   └── pyproject.toml
├── student/                    # Student app
│   ├── src/classroom_student/
│   │   ├── app.py              # Application entry
│   │   ├── config.py           # Configuration
│   │   ├── protocol.py         # Communication protocol
│   │   ├── ui/                 # UI components
│   │   ├── network/            # Network modules (WebSocket client, VNC service)
│   │   └── core/               # Core modules (screen capture, file receiver)
│   ├── tests/
│   └── pyproject.toml
└── classroom_manager_plan.md   # Detailed implementation plan
```

## Getting Started

### Prerequisites

- Python >=3.11, <3.14
- [uv](https://docs.astral.sh/uv/) package manager

### Installation

```bash
# Teacher app
cd teacher
uv sync

# Student app
cd student
uv sync
```

### Running

```bash
# Teacher app
cd teacher
uv run classroom-teacher

# Student app
cd student
uv run classroom-student
```

### Testing

```bash
# Run tests
uv run pytest

# Lint
uv run ruff check

# Type check
uv run mypy
```

## Building Executables

Compile to standalone executables using Nuitka:

```bash
# Teacher app
cd teacher
uv run python -m nuitka --standalone \
    --windows-console-mode=attach \
    --enable-plugin=pyqt6 \
    --python-flag=-m \
    --include-package=websockets \
    --output-dir=dist \
    src/classroom_teacher

# Student app
cd student
uv run python -m nuitka --standalone \
    --windows-console-mode=attach \
    --enable-plugin=pyqt6 \
    --python-flag=-m \
    --include-package=websockets \
    --output-dir=dist \
    src/classroom_student
```

Build artifacts are located in `dist/<package_name>.dist/`.

## Communication Protocol

All messages use JSON format, transmitted via WebSocket:

```json
{
  "type": "message_type",
  "data": {},
  "timestamp": 1699999999.999
}
```

Main message types:

| Type | Direction | Description |
| :--- | :--- | :--- |
| `client_connect` | Student→Teacher | Student connection |
| `broadcast_start/stop` | Teacher→Student | Broadcast control |
| `broadcast_frame` | Teacher→Student | Broadcast screen frame |
| `monitor_start/stop` | Teacher→Student | Monitor control |
| `monitor_frame` | Student→Teacher | Monitor screen frame |
| `remote_control_start/stop` | Teacher→Student | Remote control |
| `lock_screen` / `unlock_screen` | Teacher→Student | Screen lock/unlock |
| `file_distribute` / `file_data` | Teacher→Student | File distribution |

## License

MIT

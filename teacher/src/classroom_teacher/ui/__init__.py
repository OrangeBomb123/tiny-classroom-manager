"""教师端UI组件"""
from __future__ import annotations

from .main_window import MainWindow
from .student_list import StudentListWidget
from .broadcast_panel import BroadcastPanel
from .monitor_panel import MonitorPanel
from .remote_control import RemoteControlOverlay, RemoteControlPanel

__all__ = [
    "MainWindow",
    "StudentListWidget",
    "BroadcastPanel",
    "MonitorPanel",
    "RemoteControlOverlay",
    "RemoteControlPanel",
]

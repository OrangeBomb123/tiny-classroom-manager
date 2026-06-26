"""日志数据模型"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


class LogAction(str, Enum):
    """操作类型"""
    CONNECT = "connect"
    DISCONNECT = "disconnect"
    BROADCAST_START = "broadcast_start"
    BROADCAST_STOP = "broadcast_stop"
    LOCK = "lock"
    UNLOCK = "unlock"
    REMOTE_CONTROL = "remote_control"
    FILE_DISTRIBUTE = "file_distribute"


class LogEntry(BaseModel):
    """日志条目"""
    student_id: str
    action: LogAction
    timestamp: float
    detail: str = ""

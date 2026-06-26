"""消息通信协议定义"""
from __future__ import annotations

import time
from enum import Enum
from typing import Any

from pydantic import BaseModel


class MessageType(str, Enum):
    """消息类型枚举"""
    # 连接管理
    CLIENT_CONNECT = "client_connect"
    CLIENT_DISCONNECT = "client_disconnect"
    # 屏幕广播
    BROADCAST_START = "broadcast_start"
    BROADCAST_STOP = "broadcast_stop"
    BROADCAST_FRAME = "broadcast_frame"
    # 屏幕监控
    MONITOR_START = "monitor_start"
    MONITOR_STOP = "monitor_stop"
    MONITOR_FRAME = "monitor_frame"
    # 远程控制
    REMOTE_CONTROL_START = "remote_control_start"
    REMOTE_CONTROL_STOP = "remote_control_stop"
    REMOTE_CONTROL_EVENT = "remote_control_event"
    # 屏幕锁定
    LOCK_SCREEN = "lock_screen"
    UNLOCK_SCREEN = "unlock_screen"
    # 文件分发
    FILE_DISTRIBUTE = "file_distribute"
    FILE_DATA = "file_data"
    FILE_COMPLETE = "file_complete"
    # 心跳
    HEARTBEAT = "heartbeat"
    HEARTBEAT_ACK = "heartbeat_ack"


class Message(BaseModel):
    """消息模型"""
    type: MessageType
    data: dict[str, Any] = {}
    timestamp: float = 0.0

    def model_post_init(self, __context: Any) -> None:
        if self.timestamp == 0.0:
            self.timestamp = time.time()

    def to_json(self) -> str:
        return self.model_dump_json()

    @classmethod
    def from_json(cls, json_str: str) -> Message:
        return cls.model_validate_json(json_str)

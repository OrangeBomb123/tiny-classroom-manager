"""学生端配置管理"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ClientConfig:
    """客户端配置"""
    server_host: str = "127.0.0.1"
    server_port: int = 8765
    student_id: str = ""
    student_name: str = ""
    heartbeat_interval: float = 30.0
    reconnect_interval: float = 5.0
    max_reconnect_attempts: int = 10
    screen_quality: int = 70
    monitor_fps: int = 5
    file_save_dir: str = "received_files"


@dataclass
class Config:
    """应用配置"""
    client: ClientConfig = field(default_factory=ClientConfig)


DEFAULT_CONFIG = Config()

"""教师端配置管理"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ServerConfig:
    """服务器配置"""
    host: str = "0.0.0.0"
    port: int = 8765
    heartbeat_interval: float = 30.0
    max_connections: int = 100
    screen_quality: int = 70
    broadcast_fps: int = 10
    monitor_fps: int = 5


@dataclass
class Config:
    """应用配置"""
    server: ServerConfig = field(default_factory=ServerConfig)
    db_path: str = "classroom_teacher.db"


DEFAULT_CONFIG = Config()

"""pytest配置和共享fixtures"""
from __future__ import annotations

import pytest

from classroom_teacher.config import Config, ServerConfig
from classroom_teacher.server.connection_manager import ConnectionManager
from classroom_teacher.server.message_handler import MessageHandler
from classroom_teacher.server.websocket_server import WebSocketServer
from classroom_teacher.protocol import Message, MessageType


@pytest.fixture
def server_config() -> ServerConfig:
    """测试用服务器配置"""
    return ServerConfig(host="127.0.0.1", port=18765)


@pytest.fixture
def connection_manager() -> ConnectionManager:
    """连接管理器fixture"""
    return ConnectionManager()


@pytest.fixture
def message_handler() -> MessageHandler:
    """消息处理器fixture"""
    return MessageHandler()


@pytest.fixture
def websocket_server(server_config: ServerConfig) -> WebSocketServer:
    """WebSocket服务器fixture"""
    return WebSocketServer(server_config)

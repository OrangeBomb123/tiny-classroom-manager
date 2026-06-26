"""pytest配置和共享fixtures"""
from __future__ import annotations

import pytest

from classroom_student.config import ClientConfig, Config
from classroom_student.network.websocket_client import WebSocketClient
from classroom_student.protocol import Message, MessageType


@pytest.fixture
def client_config() -> ClientConfig:
    """测试用客户端配置"""
    return ClientConfig(
        server_host="127.0.0.1",
        server_port=18765,
        student_id="test_student",
        student_name="测试学生",
        max_reconnect_attempts=2,
        reconnect_interval=0.1,
        heartbeat_interval=1.0,
    )


@pytest.fixture
def websocket_client(client_config: ClientConfig) -> WebSocketClient:
    """WebSocket客户端fixture"""
    return WebSocketClient(client_config)

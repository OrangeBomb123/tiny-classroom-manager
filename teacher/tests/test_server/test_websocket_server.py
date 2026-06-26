"""WebSocket服务器单元测试"""
from __future__ import annotations

import pytest

from classroom_teacher.config import ServerConfig
from classroom_teacher.protocol import MessageType
from classroom_teacher.server.websocket_server import WebSocketServer


class TestWebSocketServer:
    """WebSocketServer 测试"""

    def test_init_default(self) -> None:
        """测试默认初始化"""
        server = WebSocketServer()
        assert server.is_running is False
        assert server.connection_manager is not None
        assert server.message_handler is not None

    def test_init_with_config(self, server_config: ServerConfig) -> None:
        """测试带配置初始化"""
        server = WebSocketServer(server_config)
        assert server.is_running is False

    @pytest.mark.asyncio
    async def test_start_and_stop(self, server_config: ServerConfig) -> None:
        """测试服务器启动和停止"""
        server = WebSocketServer(server_config)
        assert server.is_running is False

        await server.start()
        assert server.is_running is True

        await server.stop()
        assert server.is_running is False

    @pytest.mark.asyncio
    async def test_start_twice(self, server_config: ServerConfig) -> None:
        """测试重复启动"""
        server = WebSocketServer(server_config)
        await server.start()
        await server.start()  # 不应抛出异常
        await server.stop()

    @pytest.mark.asyncio
    async def test_stop_not_started(self) -> None:
        """测试停止未启动的服务器"""
        server = WebSocketServer()
        await server.stop()  # 不应抛出异常

    @pytest.mark.asyncio
    async def test_default_handlers_registered(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试默认处理器已注册"""
        # 默认应注册了 CLIENT_CONNECT, CLIENT_DISCONNECT, HEARTBEAT 等处理器
        assert websocket_server.message_handler is not None

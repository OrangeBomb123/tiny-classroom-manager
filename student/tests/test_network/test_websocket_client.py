"""WebSocket客户端单元测试"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from classroom_student.config import ClientConfig
from classroom_student.network.websocket_client import WebSocketClient
from classroom_student.protocol import Message, MessageType


class TestWebSocketClient:
    """WebSocketClient 测试"""

    def test_init(self, websocket_client: WebSocketClient) -> None:
        """测试初始化"""
        assert websocket_client.is_connected is False

    def test_register_callback(self, websocket_client: WebSocketClient) -> None:
        """测试注册消息回调"""
        async def dummy_callback(msg: Message) -> None:
            pass

        websocket_client.on(MessageType.LOCK_SCREEN, dummy_callback)
        # 不应抛出异常

    def test_set_default_callback(self, websocket_client: WebSocketClient) -> None:
        """测试设置默认回调"""
        async def default_callback(msg: Message) -> None:
            pass

        websocket_client.set_default_callback(default_callback)
        # 不应抛出异常

    @pytest.mark.asyncio
    async def test_send_when_not_connected(
        self, websocket_client: WebSocketClient
    ) -> None:
        """测试未连接时发送消息"""
        message = Message(type=MessageType.HEARTBEAT)
        result = await websocket_client.send(message)
        assert result is False

    @pytest.mark.asyncio
    async def test_disconnect_when_not_connected(
        self, websocket_client: WebSocketClient
    ) -> None:
        """测试未连接时断开"""
        await websocket_client.disconnect()
        assert websocket_client.is_connected is False

    @pytest.mark.asyncio
    async def test_dispatch_message(self, client_config: ClientConfig) -> None:
        """测试消息分发"""
        client = WebSocketClient(client_config)
        received: list[Message] = []

        async def callback(msg: Message) -> None:
            received.append(msg)

        client.on(MessageType.LOCK_SCREEN, callback)

        msg = Message(type=MessageType.LOCK_SCREEN, data={"message": "注意听讲"})
        await client._dispatch(msg)

        assert len(received) == 1
        assert received[0].data["message"] == "注意听讲"

    @pytest.mark.asyncio
    async def test_dispatch_with_default_callback(
        self, client_config: ClientConfig
    ) -> None:
        """测试默认回调分发"""
        client = WebSocketClient(client_config)
        received: list[Message] = []

        async def default_callback(msg: Message) -> None:
            received.append(msg)

        client.set_default_callback(default_callback)

        msg = Message(type=MessageType.UNLOCK_SCREEN)
        await client._dispatch(msg)

        assert len(received) == 1

    @pytest.mark.asyncio
    async def test_dispatch_no_handler(
        self, client_config: ClientConfig
    ) -> None:
        """测试无处理器时不抛异常"""
        client = WebSocketClient(client_config)
        msg = Message(type=MessageType.BROADCAST_FRAME)
        await client._dispatch(msg)  # 不应抛出异常

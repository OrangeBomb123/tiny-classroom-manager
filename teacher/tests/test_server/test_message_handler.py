"""消息处理器单元测试"""
from __future__ import annotations

import pytest

from classroom_teacher.protocol import Message, MessageType
from classroom_teacher.server.message_handler import MessageHandler


class TestMessageHandler:
    """MessageHandler 测试"""

    def test_register_handler(self, message_handler: MessageHandler) -> None:
        """测试注册消息处理器"""
        async def dummy_handler(student_id: str, message: Message) -> None:
            pass

        message_handler.register_handler(MessageType.CLIENT_CONNECT, dummy_handler)
        # 不应抛出异常

    def test_register_multiple_handlers(
        self, message_handler: MessageHandler
    ) -> None:
        """测试注册多个处理器"""
        calls: list[str] = []

        async def handler1(student_id: str, message: Message) -> None:
            calls.append("handler1")

        async def handler2(student_id: str, message: Message) -> None:
            calls.append("handler2")

        message_handler.register_handler(MessageType.HEARTBEAT, handler1)
        message_handler.register_handler(MessageType.HEARTBEAT, handler2)

    @pytest.mark.asyncio
    async def test_handle_registered_message(
        self, message_handler: MessageHandler
    ) -> None:
        """测试处理已注册的消息"""
        received: list[tuple[str, Message]] = []

        async def handler(student_id: str, message: Message) -> None:
            received.append((student_id, message))

        message_handler.register_handler(MessageType.HEARTBEAT, handler)

        msg = Message(type=MessageType.HEARTBEAT)
        await message_handler.handle("student_001", msg)

        assert len(received) == 1
        assert received[0][0] == "student_001"
        assert received[0][1].type == MessageType.HEARTBEAT

    @pytest.mark.asyncio
    async def test_handle_multiple_handlers(
        self, message_handler: MessageHandler
    ) -> None:
        """测试同一消息类型的多个处理器"""
        calls: list[str] = []

        async def handler1(student_id: str, message: Message) -> None:
            calls.append("h1")

        async def handler2(student_id: str, message: Message) -> None:
            calls.append("h2")

        message_handler.register_handler(MessageType.HEARTBEAT, handler1)
        message_handler.register_handler(MessageType.HEARTBEAT, handler2)

        msg = Message(type=MessageType.HEARTBEAT)
        await message_handler.handle("student_001", msg)

        assert calls == ["h1", "h2"]

    @pytest.mark.asyncio
    async def test_handle_unregistered_with_default(
        self, message_handler: MessageHandler
    ) -> None:
        """测试未注册消息类型使用默认处理器"""
        received: list[tuple[str, Message]] = []

        async def default_handler(student_id: str, message: Message) -> None:
            received.append((student_id, message))

        message_handler.set_default_handler(default_handler)

        msg = Message(type=MessageType.MONITOR_FRAME)
        await message_handler.handle("student_001", msg)

        assert len(received) == 1
        assert received[0][1].type == MessageType.MONITOR_FRAME

    @pytest.mark.asyncio
    async def test_handle_unregistered_without_default(
        self, message_handler: MessageHandler
    ) -> None:
        """测试未注册消息类型且无默认处理器"""
        msg = Message(type=MessageType.MONITOR_FRAME)
        await message_handler.handle("student_001", msg)  # 不应抛出异常

    @pytest.mark.asyncio
    async def test_handler_exception_doesnt_propagate(
        self, message_handler: MessageHandler
    ) -> None:
        """测试处理器异常不会传播"""

        async def bad_handler(student_id: str, message: Message) -> None:
            raise RuntimeError("handler error")

        message_handler.register_handler(MessageType.HEARTBEAT, bad_handler)

        msg = Message(type=MessageType.HEARTBEAT)
        await message_handler.handle("student_001", msg)  # 不应抛出异常

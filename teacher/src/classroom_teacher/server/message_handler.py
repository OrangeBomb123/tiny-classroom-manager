"""消息处理器 - 处理来自学生客户端的消息"""
from __future__ import annotations

import logging
from typing import Any, Callable, Coroutine

from ..protocol import Message, MessageType

logger = logging.getLogger(__name__)

HandlerType = Callable[[str, Message], Coroutine[Any, Any, None]]


class MessageHandler:
    """处理来自学生客户端的消息"""

    def __init__(self) -> None:
        self._handlers: dict[MessageType, list[HandlerType]] = {}
        self._default_handler: HandlerType | None = None

    def register_handler(self, message_type: MessageType, handler: HandlerType) -> None:
        """注册消息处理器"""
        if message_type not in self._handlers:
            self._handlers[message_type] = []
        self._handlers[message_type].append(handler)

    def set_default_handler(self, handler: HandlerType) -> None:
        """设置默认消息处理器"""
        self._default_handler = handler

    async def handle(self, student_id: str, message: Message) -> None:
        """处理收到的消息"""
        handlers = self._handlers.get(message.type)
        if handlers:
            for handler in handlers:
                try:
                    await handler(student_id, message)
                except Exception:
                    logger.exception("处理消息 %s 时出错", message.type)
        elif self._default_handler:
            try:
                await self._default_handler(student_id, message)
            except Exception:
                logger.exception("默认处理器处理消息 %s 时出错", message.type)
        else:
            logger.warning("未注册的消息类型: %s", message.type)

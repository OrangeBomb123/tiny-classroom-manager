"""WebSocket客户端 - 连接教师端服务器"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Coroutine

import websockets

from ..config import ClientConfig
from ..protocol import Message, MessageType

logger = logging.getLogger(__name__)

CallbackType = Callable[[Message], Coroutine[Any, Any, None]]
SyncCallbackType = Callable[[Message], None]
StatusCallbackType = Callable[[bool], None]


class WebSocketClient:
    """学生端WebSocket客户端"""

    def __init__(self, config: ClientConfig) -> None:
        self._config = config
        self._ws: websockets.client.WebSocketClientProtocol | None = None
        self._connected = False
        self._callbacks: dict[MessageType, list[CallbackType]] = {}
        self._default_callback: CallbackType | None = None
        self._sync_callbacks: dict[MessageType, list[SyncCallbackType]] = {}
        self._status_callback: StatusCallbackType | None = None
        self._reconnect_attempts = 0
        self._running = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    def on(self, message_type: MessageType, callback: CallbackType) -> None:
        """注册消息回调"""
        if message_type not in self._callbacks:
            self._callbacks[message_type] = []
        self._callbacks[message_type].append(callback)

    def set_default_callback(self, callback: CallbackType) -> None:
        """设置默认回调"""
        self._default_callback = callback

    def add_callback(self, message_type: MessageType, callback: SyncCallbackType) -> None:
        """添加同步回调（用于UI信号桥接等场景，线程安全）"""
        if message_type not in self._sync_callbacks:
            self._sync_callbacks[message_type] = []
        self._sync_callbacks[message_type].append(callback)

    def set_status_callback(self, callback: StatusCallbackType) -> None:
        """设置连接状态变更回调"""
        self._status_callback = callback

    async def connect(self) -> bool:
        """连接教师端服务器"""
        uri = f"ws://{self._config.server_host}:{self._config.server_port}"
        try:
            self._ws = await websockets.connect(uri, max_size=10 * 1024 * 1024)
            self._connected = True
            self._reconnect_attempts = 0
            logger.info("已连接教师端: %s", uri)
            self._notify_status(True)

            # 发送连接消息
            connect_msg = Message(
                type=MessageType.CLIENT_CONNECT,
                data={
                    "student_id": self._config.student_id,
                    "name": self._config.student_name,
                },
            )
            await self.send(connect_msg)
            return True
        except Exception:
            logger.exception("连接教师端失败: %s", uri)
            self._connected = False
            self._notify_status(False)
            return False

    async def disconnect(self) -> None:
        """断开连接"""
        self._running = False
        if self._ws:
            try:
                disconnect_msg = Message(
                    type=MessageType.CLIENT_DISCONNECT,
                    data={"student_id": self._config.student_id},
                )
                await self.send(disconnect_msg)
            except Exception:
                pass
            await self._ws.close()
            self._ws = None
        self._connected = False
        self._notify_status(False)
        logger.info("已断开与教师端的连接")

    async def send(self, message: Message) -> bool:
        """发送消息"""
        if not self._ws or not self._connected:
            logger.warning("未连接，无法发送消息")
            return False
        try:
            await self._ws.send(message.to_json())
            return True
        except websockets.exceptions.ConnectionClosed:
            logger.warning("发送消息失败：连接已关闭")
            self._connected = False
            return False

    async def listen(self) -> None:
        """监听服务器消息"""
        self._running = True
        while self._running:
            if not self._connected:
                if not await self._reconnect():
                    continue
                await asyncio.sleep(0.1)
                continue

            try:
                assert self._ws is not None
                async for raw_message in self._ws:
                    try:
                        message = Message.from_json(raw_message)
                        await self._dispatch(message)
                    except Exception:
                        logger.warning("处理消息失败: %s", str(raw_message)[:100])
            except websockets.exceptions.ConnectionClosed:
                logger.info("与服务器的连接已断开")
                self._connected = False
                self._notify_status(False)
            except Exception:
                logger.exception("监听消息时发生错误")
                self._connected = False
                self._notify_status(False)

            if self._running:
                await asyncio.sleep(self._config.reconnect_interval)

    async def _dispatch(self, message: Message) -> None:
        """分发消息到注册的回调"""
        # 调用同步回调（用于UI信号桥接，在当前asyncio线程中执行）
        sync_callbacks = self._sync_callbacks.get(message.type, [])
        for callback in sync_callbacks:
            try:
                callback(message)
            except Exception:
                logger.exception("同步回调处理消息 %s 时出错", message.type)

        # 调用异步回调
        callbacks = self._callbacks.get(message.type)
        if callbacks:
            for callback in callbacks:
                try:
                    await callback(message)
                except Exception:
                    logger.exception("回调处理消息 %s 时出错", message.type)
        elif self._default_callback:
            try:
                await self._default_callback(message)
            except Exception:
                logger.exception("默认回调处理消息 %s 时出错", message.type)
        else:
            logger.debug("未处理的消息类型: %s", message.type)

    def _notify_status(self, connected: bool) -> None:
        """通知连接状态变更"""
        if self._status_callback:
            try:
                self._status_callback(connected)
            except Exception:
                logger.exception("状态回调执行出错")

    async def _reconnect(self) -> bool:
        """尝试重新连接"""
        if self._reconnect_attempts >= self._config.max_reconnect_attempts:
            logger.error("超过最大重连次数，停止重连")
            self._running = False
            return False

        self._reconnect_attempts += 1
        logger.info(
            "尝试重连 (%d/%d)...",
            self._reconnect_attempts,
            self._config.max_reconnect_attempts,
        )
        return await self.connect()

    async def start_heartbeat(self) -> None:
        """启动心跳"""
        while self._running and self._connected:
            heartbeat = Message(type=MessageType.HEARTBEAT)
            await self.send(heartbeat)
            await asyncio.sleep(self._config.heartbeat_interval)

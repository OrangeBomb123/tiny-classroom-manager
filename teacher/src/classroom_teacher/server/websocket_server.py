"""WebSocket服务器 - 教师端核心服务器"""
from __future__ import annotations

import asyncio
import base64
import logging
from typing import Callable

import websockets
import websockets.server

from ..config import ServerConfig
from ..protocol import Message, MessageType
from .connection_manager import ConnectionManager
from .message_handler import MessageHandler

logger = logging.getLogger(__name__)


class WebSocketServer:
    """教师端WebSocket服务器"""

    def __init__(self, config: ServerConfig | None = None) -> None:
        self._config = config or ServerConfig()
        self._connection_manager = ConnectionManager()
        self._message_handler = MessageHandler()
        self._server: websockets.server.WebSocketServer | None = None
        self._running = False

        # UI回调：当服务器事件发生时通知UI线程
        self.on_student_connect: Callable[[str, dict], None] | None = None
        self.on_student_disconnect: Callable[[str], None] | None = None
        self.on_monitor_frame: Callable[[str, bytes], None] | None = None
        self.on_file_complete: Callable[[str], None] | None = None

        self._setup_default_handlers()

    def _setup_default_handlers(self) -> None:
        """设置默认消息处理器"""
        self._message_handler.register_handler(
            MessageType.CLIENT_CONNECT, self._handle_connect
        )
        self._message_handler.register_handler(
            MessageType.CLIENT_DISCONNECT, self._handle_disconnect
        )
        self._message_handler.register_handler(
            MessageType.HEARTBEAT, self._handle_heartbeat
        )
        self._message_handler.register_handler(
            MessageType.MONITOR_FRAME, self._handle_monitor_frame
        )
        self._message_handler.register_handler(
            MessageType.FILE_COMPLETE, self._handle_file_complete
        )

    @property
    def connection_manager(self) -> ConnectionManager:
        return self._connection_manager

    @property
    def message_handler(self) -> MessageHandler:
        return self._message_handler

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self) -> None:
        """启动WebSocket服务器"""
        if self._running:
            logger.warning("服务器已在运行中")
            return

        self._server = await websockets.serve(
            self._handler,
            self._config.host,
            self._config.port,
            max_size=10 * 1024 * 1024,  # 10MB, 用于屏幕帧传输
        )
        self._running = True
        logger.info(
            "WebSocket服务器已启动: %s:%d", self._config.host, self._config.port
        )

    async def stop(self) -> None:
        """停止WebSocket服务器"""
        if not self._running:
            return

        self._running = False
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            self._server = None
        logger.info("WebSocket服务器已停止")

    async def _handler(
        self, websocket: websockets.server.WebSocketServerProtocol
    ) -> None:
        """处理客户端连接"""
        student_id: str | None = None
        try:
            async for raw_message in websocket:
                try:
                    message = Message.from_json(raw_message)
                except Exception:
                    logger.warning("收到无效消息: %s", raw_message[:100])
                    continue

                if message.type == MessageType.CLIENT_CONNECT:
                    student_id = message.data.get("student_id", "")
                    if not student_id:
                        logger.warning("收到无效的连接请求")
                        await websocket.close(code=4000, reason="缺少student_id")
                        return
                    self._connection_manager.register(student_id, websocket)
                    logger.info("学生 %s 已连接", student_id)
                    # 通知UI新学生连接
                    if self.on_student_connect:
                        try:
                            self.on_student_connect(student_id, message.data)
                        except Exception:
                            logger.exception("调用on_student_connect回调时出错")

                await self._message_handler.handle(student_id or "", message)
        except websockets.exceptions.ConnectionClosed:
            logger.info("学生 %s 连接已关闭", student_id)
        except Exception:
            logger.exception("处理学生 %s 连接时发生错误", student_id)
        finally:
            if student_id:
                self._connection_manager.unregister(student_id)
                # 通知UI学生断开
                if self.on_student_disconnect:
                    try:
                        self.on_student_disconnect(student_id)
                    except Exception:
                        logger.exception("调用on_student_disconnect回调时出错")

    async def _handle_connect(self, student_id: str, message: Message) -> None:
        """处理学生连接"""
        logger.info("学生 %s 已连接", student_id)

    async def _handle_disconnect(self, student_id: str, message: Message) -> None:
        """处理学生断开连接"""
        self._connection_manager.unregister(student_id)
        logger.info("学生 %s 已断开连接", student_id)

    async def _handle_heartbeat(self, student_id: str, message: Message) -> None:
        """处理心跳消息"""
        ack = Message(type=MessageType.HEARTBEAT_ACK, data={"student_id": student_id})
        await self._connection_manager.send_to(student_id, ack)

    async def _handle_monitor_frame(self, student_id: str, message: Message) -> None:
        """处理监控帧"""
        logger.debug("收到学生 %s 的监控帧", student_id)
        # 解码base64帧数据并通过回调通知UI
        if self.on_monitor_frame:
            try:
                frame_b64 = message.data.get("frame", "")
                if frame_b64:
                    frame_bytes = base64.b64decode(frame_b64)
                    self.on_monitor_frame(student_id, frame_bytes)
            except Exception:
                logger.exception("处理监控帧回调时出错")

    async def _handle_file_complete(self, student_id: str, message: Message) -> None:
        """处理文件传输完成"""
        logger.info("学生 %s 文件接收完成", student_id)
        # 通知UI文件传输完成
        if self.on_file_complete:
            try:
                self.on_file_complete(student_id)
            except Exception:
                logger.exception("调用on_file_complete回调时出错")

    # --- 公共API：发送指令给学生 ---

    async def start_broadcast(self, frame_data: bytes) -> int:
        """开始屏幕广播"""
        msg = Message(
            type=MessageType.BROADCAST_START,
            data={"frame": base64.b64encode(frame_data).decode()},
        )
        return await self._connection_manager.broadcast(msg)

    async def stop_broadcast(self) -> int:
        """停止屏幕广播"""
        msg = Message(type=MessageType.BROADCAST_STOP)
        return await self._connection_manager.broadcast(msg)

    async def send_broadcast_frame(self, frame_data: bytes) -> int:
        """发送广播帧"""
        msg = Message(
            type=MessageType.BROADCAST_FRAME,
            data={"frame": base64.b64encode(frame_data).decode()},
        )
        return await self._connection_manager.broadcast(msg)

    async def start_monitor(self, student_id: str) -> bool:
        """开始监控指定学生"""
        msg = Message(type=MessageType.MONITOR_START, data={"student_id": student_id})
        return await self._connection_manager.send_to(student_id, msg)

    async def stop_monitor(self, student_id: str) -> bool:
        """停止监控指定学生"""
        msg = Message(type=MessageType.MONITOR_STOP, data={"student_id": student_id})
        return await self._connection_manager.send_to(student_id, msg)

    async def start_remote_control(self, student_id: str) -> bool:
        """请求远程控制"""
        msg = Message(
            type=MessageType.REMOTE_CONTROL_START, data={"student_id": student_id}
        )
        return await self._connection_manager.send_to(student_id, msg)

    async def stop_remote_control(self, student_id: str) -> bool:
        """停止远程控制"""
        msg = Message(
            type=MessageType.REMOTE_CONTROL_STOP, data={"student_id": student_id}
        )
        return await self._connection_manager.send_to(student_id, msg)

    async def send_remote_control_event(self, student_id: str, event_data: dict) -> bool:
        """发送远程控制事件给学生端"""
        msg = Message(type=MessageType.REMOTE_CONTROL_EVENT, data=event_data)
        return await self._connection_manager.send_to(student_id, msg)

    async def lock_screen(self, student_ids: list[str] | None = None) -> int:
        """锁定学生屏幕"""
        msg = Message(type=MessageType.LOCK_SCREEN)
        if student_ids:
            count = 0
            for sid in student_ids:
                if await self._connection_manager.send_to(sid, msg):
                    count += 1
            return count
        return await self._connection_manager.broadcast(msg)

    async def unlock_screen(self, student_ids: list[str] | None = None) -> int:
        """解锁学生屏幕"""
        msg = Message(type=MessageType.UNLOCK_SCREEN)
        if student_ids:
            count = 0
            for sid in student_ids:
                if await self._connection_manager.send_to(sid, msg):
                    count += 1
            return count
        return await self._connection_manager.broadcast(msg)

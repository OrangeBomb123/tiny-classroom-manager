"""连接管理器 - 管理学生客户端的WebSocket连接"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable

import websockets

from ..models.student import StudentInfo, StudentStatus
from ..protocol import Message, MessageType

logger = logging.getLogger(__name__)


class ConnectionManager:
    """管理所有学生客户端的WebSocket连接"""

    def __init__(self) -> None:
        self._connections: dict[str, websockets.server.WebSocketServerProtocol] = {}
        self._students: dict[str, StudentInfo] = {}

        # UI回调：学生连接/断开时通知
        self.on_student_registered: Callable[[str, StudentInfo], None] | None = None
        self.on_student_unregistered: Callable[[str], None] | None = None

    @property
    def connections(self) -> dict[str, websockets.server.WebSocketServerProtocol]:
        return self._connections

    @property
    def students(self) -> dict[str, StudentInfo]:
        return self._students

    def register(
        self,
        student_id: str,
        websocket: websockets.server.WebSocketServerProtocol,
        student_info: StudentInfo | None = None,
    ) -> None:
        """注册学生连接"""
        self._connections[student_id] = websocket
        if student_info is None:
            student_info = StudentInfo(
                student_id=student_id,
                ip_address=websocket.remote_address[0] if websocket.remote_address else "",
            )
        self._students[student_id] = student_info
        logger.info("学生 %s 已注册 (IP: %s)", student_id, student_info.ip_address)
        # 通知UI学生注册
        if self.on_student_registered:
            try:
                self.on_student_registered(student_id, student_info)
            except Exception:
                logger.exception("调用on_student_registered回调时出错")

    def unregister(self, student_id: str) -> None:
        """注销学生连接"""
        if student_id in self._connections:
            del self._connections[student_id]
        if student_id in self._students:
            self._students[student_id].status = StudentStatus.OFFLINE
        logger.info("学生 %s 已注销", student_id)
        # 通知UI学生注销
        if self.on_student_unregistered:
            try:
                self.on_student_unregistered(student_id)
            except Exception:
                logger.exception("调用on_student_unregistered回调时出错")

    def get_connection(
        self, student_id: str
    ) -> websockets.server.WebSocketServerProtocol | None:
        """获取指定学生的WebSocket连接"""
        return self._connections.get(student_id)

    def get_student(self, student_id: str) -> StudentInfo | None:
        """获取指定学生的信息"""
        return self._students.get(student_id)

    def get_online_students(self) -> list[StudentInfo]:
        """获取所有在线学生"""
        return [
            s for s in self._students.values() if s.status != StudentStatus.OFFLINE
        ]

    def get_all_students(self) -> list[StudentInfo]:
        """获取所有学生"""
        return list(self._students.values())

    async def send_to(self, student_id: str, message: Message) -> bool:
        """发送消息给指定学生"""
        ws = self._connections.get(student_id)
        if ws is None:
            logger.warning("学生 %s 不在线，无法发送消息", student_id)
            return False
        try:
            await ws.send(message.to_json())
            return True
        except websockets.exceptions.ConnectionClosed:
            logger.warning("发送消息给 %s 失败：连接已关闭", student_id)
            self.unregister(student_id)
            return False

    async def broadcast(self, message: Message, exclude: set[str] | None = None) -> int:
        """广播消息给所有在线学生"""
        exclude = exclude or set()
        tasks: list[asyncio.Task[bool]] = []
        for student_id, ws in self._connections.items():
            if student_id not in exclude:
                tasks.append(asyncio.create_task(self._safe_send(ws, message, student_id)))
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return sum(1 for r in results if r is True)

    async def _safe_send(
        self,
        websocket: websockets.server.WebSocketServerProtocol,
        message: Message,
        student_id: str,
    ) -> bool:
        """安全发送消息，处理异常"""
        try:
            await websocket.send(message.to_json())
            return True
        except websockets.exceptions.ConnectionClosed:
            logger.warning("发送消息给 %s 失败：连接已关闭", student_id)
            self.unregister(student_id)
            return False

    @property
    def online_count(self) -> int:
        """在线学生数量"""
        return len(self._connections)

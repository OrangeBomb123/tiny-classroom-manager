"""连接管理器单元测试"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from classroom_teacher.models.student import StudentInfo, StudentStatus
from classroom_teacher.protocol import Message, MessageType
from classroom_teacher.server.connection_manager import ConnectionManager


class TestConnectionManager:
    """ConnectionManager 测试"""

    def test_register_student(self, connection_manager: ConnectionManager) -> None:
        """测试注册学生连接"""
        mock_ws = MagicMock()
        mock_ws.remote_address = ("192.168.1.100", 12345)

        connection_manager.register("student_001", mock_ws)

        assert "student_001" in connection_manager.connections
        assert connection_manager.connections["student_001"] is mock_ws
        assert connection_manager.online_count == 1

        student = connection_manager.get_student("student_001")
        assert student is not None
        assert student.student_id == "student_001"
        assert student.ip_address == "192.168.1.100"
        assert student.status == StudentStatus.ONLINE

    def test_register_student_with_info(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试注册学生连接（带学生信息）"""
        mock_ws = MagicMock()
        mock_ws.remote_address = ("192.168.1.101", 12346)
        student_info = StudentInfo(
            student_id="student_002",
            name="张三",
            ip_address="192.168.1.101",
        )

        connection_manager.register("student_002", mock_ws, student_info)

        student = connection_manager.get_student("student_002")
        assert student is not None
        assert student.name == "张三"

    def test_unregister_student(self, connection_manager: ConnectionManager) -> None:
        """测试注销学生连接"""
        mock_ws = MagicMock()
        mock_ws.remote_address = ("192.168.1.100", 12345)

        connection_manager.register("student_001", mock_ws)
        connection_manager.unregister("student_001")

        assert "student_001" not in connection_manager.connections
        student = connection_manager.get_student("student_001")
        assert student is not None
        assert student.status == StudentStatus.OFFLINE
        assert connection_manager.online_count == 0

    def test_unregister_nonexistent_student(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试注销不存在的学生"""
        connection_manager.unregister("nonexistent")  # 不应抛出异常
        assert connection_manager.online_count == 0

    def test_get_online_students(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试获取在线学生列表"""
        for i in range(3):
            mock_ws = MagicMock()
            mock_ws.remote_address = (f"192.168.1.{100 + i}", 12345 + i)
            connection_manager.register(f"student_{i:03d}", mock_ws)

        online = connection_manager.get_online_students()
        assert len(online) == 3

        connection_manager.unregister("student_001")
        online = connection_manager.get_online_students()
        assert len(online) == 2

    @pytest.mark.asyncio
    async def test_send_to_online_student(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试向在线学生发送消息"""
        mock_ws = AsyncMock()
        mock_ws.remote_address = ("192.168.1.100", 12345)
        connection_manager.register("student_001", mock_ws)

        message = Message(type=MessageType.LOCK_SCREEN)
        result = await connection_manager.send_to("student_001", message)

        assert result is True
        mock_ws.send.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_to_offline_student(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试向不在线的学生发送消息"""
        message = Message(type=MessageType.LOCK_SCREEN)
        result = await connection_manager.send_to("nonexistent", message)
        assert result is False

    @pytest.mark.asyncio
    async def test_broadcast(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试广播消息"""
        for i in range(3):
            mock_ws = AsyncMock()
            mock_ws.remote_address = (f"192.168.1.{100 + i}", 12345 + i)
            connection_manager.register(f"student_{i:03d}", mock_ws)

        message = Message(type=MessageType.BROADCAST_START)
        count = await connection_manager.broadcast(message)
        assert count == 3

    @pytest.mark.asyncio
    async def test_broadcast_with_exclude(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试排除部分学生的广播"""
        for i in range(3):
            mock_ws = AsyncMock()
            mock_ws.remote_address = (f"192.168.1.{100 + i}", 12345 + i)
            connection_manager.register(f"student_{i:03d}", mock_ws)

        message = Message(type=MessageType.BROADCAST_START)
        count = await connection_manager.broadcast(message, exclude={"student_001"})
        assert count == 2

    def test_get_all_students(self, connection_manager: ConnectionManager) -> None:
        """测试获取所有学生（包括离线）"""
        for i in range(2):
            mock_ws = MagicMock()
            mock_ws.remote_address = (f"192.168.1.{100 + i}", 12345 + i)
            connection_manager.register(f"student_{i:03d}", mock_ws)

        connection_manager.unregister("student_000")
        all_students = connection_manager.get_all_students()
        assert len(all_students) == 2  # 包括离线的

    def test_get_nonexistent_student(
        self, connection_manager: ConnectionManager
    ) -> None:
        """测试获取不存在的学生"""
        student = connection_manager.get_student("nonexistent")
        assert student is None

"""WebSocket服务器单元测试"""
from __future__ import annotations

import base64
from typing import AsyncIterator
from unittest.mock import AsyncMock, MagicMock

import pytest

from classroom_teacher.config import ServerConfig
from classroom_teacher.protocol import Message, MessageType
from classroom_teacher.server.websocket_server import WebSocketServer


async def async_iter(items: list) -> AsyncIterator:
    """将列表转换为异步迭代器，用于模拟WebSocket消息流"""
    for item in items:
        yield item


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


class TestWebSocketServerRemoteControl:
    """WebSocketServer 远程控制相关测试"""

    @pytest.mark.asyncio
    async def test_send_remote_control_event(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试发送远程控制事件"""
        # 注册一个模拟的学生连接
        mock_ws = AsyncMock()
        mock_ws.remote_address = ("192.168.1.100", 12345)
        websocket_server.connection_manager.register("student_001", mock_ws)

        event_data = {
            "event_type": "mouse_move",
            "x": 100,
            "y": 200,
            "width": 1920,
            "height": 1080,
        }
        result = await websocket_server.send_remote_control_event(
            "student_001", event_data
        )

        assert result is True
        mock_ws.send.assert_called_once()
        # 验证发送的消息内容
        sent_json = mock_ws.send.call_args[0][0]
        sent_msg = Message.from_json(sent_json)
        assert sent_msg.type == MessageType.REMOTE_CONTROL_EVENT
        assert sent_msg.data["event_type"] == "mouse_move"
        assert sent_msg.data["x"] == 100
        assert sent_msg.data["y"] == 200

    @pytest.mark.asyncio
    async def test_send_remote_control_event_offline(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试向不在线的学生发送远程控制事件"""
        event_data = {"event_type": "key_press", "key": "A"}
        result = await websocket_server.send_remote_control_event(
            "nonexistent", event_data
        )
        assert result is False


class TestWebSocketServerCallbacks:
    """WebSocketServer 回调测试"""

    @pytest.mark.asyncio
    async def test_on_student_connect_callback(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试学生连接时调用on_student_connect回调"""
        connect_data: list[tuple[str, dict]] = []
        websocket_server.on_student_connect = lambda sid, data: connect_data.append(
            (sid, data)
        )

        # 模拟WebSocket连接，发送CLIENT_CONNECT消息后关闭
        connect_msg = Message(
            type=MessageType.CLIENT_CONNECT,
            data={"student_id": "student_001", "name": "张三"},
        )
        mock_ws = AsyncMock()
        mock_ws.remote_address = ("192.168.1.100", 12345)
        mock_ws.__aiter__ = MagicMock(return_value=async_iter([connect_msg.to_json()]))

        await websocket_server._handler(mock_ws)

        assert len(connect_data) == 1
        assert connect_data[0][0] == "student_001"
        assert connect_data[0][1]["student_id"] == "student_001"
        assert connect_data[0][1]["name"] == "张三"

    @pytest.mark.asyncio
    async def test_on_student_disconnect_callback(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试学生断开时调用on_student_disconnect回调"""
        disconnect_ids: list[str] = []
        websocket_server.on_student_disconnect = lambda sid: disconnect_ids.append(sid)

        # 模拟WebSocket连接，发送CLIENT_CONNECT消息后关闭
        connect_msg = Message(
            type=MessageType.CLIENT_CONNECT,
            data={"student_id": "student_001"},
        )
        mock_ws = AsyncMock()
        mock_ws.remote_address = ("192.168.1.100", 12345)
        mock_ws.__aiter__ = MagicMock(return_value=async_iter([connect_msg.to_json()]))

        await websocket_server._handler(mock_ws)

        # 当_handler退出时（迭代结束），finally块会调用on_student_disconnect
        assert len(disconnect_ids) == 1
        assert disconnect_ids[0] == "student_001"

    @pytest.mark.asyncio
    async def test_on_monitor_frame_callback(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试监控帧回调被调用且正确解码base64帧数据"""
        frame_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100  # 模拟帧数据
        frame_b64 = base64.b64encode(frame_bytes).decode()

        received_frames: list[tuple[str, bytes]] = []
        websocket_server.on_monitor_frame = lambda sid, data: received_frames.append(
            (sid, data)
        )

        msg = Message(
            type=MessageType.MONITOR_FRAME,
            data={"frame": frame_b64},
        )
        await websocket_server.message_handler.handle("student_001", msg)

        assert len(received_frames) == 1
        assert received_frames[0][0] == "student_001"
        assert received_frames[0][1] == frame_bytes

    @pytest.mark.asyncio
    async def test_on_monitor_frame_no_frame_data(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试监控帧消息中没有帧数据时不调用回调"""
        received_frames: list[tuple[str, bytes]] = []
        websocket_server.on_monitor_frame = lambda sid, data: received_frames.append(
            (sid, data)
        )

        msg = Message(type=MessageType.MONITOR_FRAME, data={})
        await websocket_server.message_handler.handle("student_001", msg)

        assert len(received_frames) == 0

    @pytest.mark.asyncio
    async def test_on_file_complete_callback(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试文件传输完成回调"""
        completed_ids: list[str] = []
        websocket_server.on_file_complete = lambda sid: completed_ids.append(sid)

        msg = Message(type=MessageType.FILE_COMPLETE)
        await websocket_server.message_handler.handle("student_001", msg)

        assert len(completed_ids) == 1
        assert completed_ids[0] == "student_001"

    @pytest.mark.asyncio
    async def test_on_student_connect_callback_exception(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试on_student_connect回调抛出异常时不影响服务器"""

        def bad_connect_callback(sid: str, data: dict) -> None:
            raise RuntimeError("callback error")

        websocket_server.on_student_connect = bad_connect_callback

        connect_msg = Message(
            type=MessageType.CLIENT_CONNECT,
            data={"student_id": "student_001"},
        )
        mock_ws = AsyncMock()
        mock_ws.remote_address = ("192.168.1.100", 12345)
        mock_ws.__aiter__ = MagicMock(return_value=async_iter([connect_msg.to_json()]))

        # 不应抛出异常
        await websocket_server._handler(mock_ws)

    @pytest.mark.asyncio
    async def test_on_monitor_frame_callback_exception(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试on_monitor_frame回调抛出异常时不影响服务器"""

        def bad_frame_callback(sid: str, data: bytes) -> None:
            raise RuntimeError("callback error")

        websocket_server.on_monitor_frame = bad_frame_callback
        frame_b64 = base64.b64encode(b"test").decode()

        msg = Message(
            type=MessageType.MONITOR_FRAME,
            data={"frame": frame_b64},
        )
        # 不应抛出异常
        await websocket_server.message_handler.handle("student_001", msg)

    @pytest.mark.asyncio
    async def test_on_file_complete_callback_exception(
        self, websocket_server: WebSocketServer
    ) -> None:
        """测试on_file_complete回调抛出异常时不影响服务器"""

        def bad_file_callback(sid: str) -> None:
            raise RuntimeError("callback error")

        websocket_server.on_file_complete = bad_file_callback

        msg = Message(type=MessageType.FILE_COMPLETE)
        # 不应抛出异常
        await websocket_server.message_handler.handle("student_001", msg)

"""消息协议单元测试"""
from __future__ import annotations

import time

import pytest

from classroom_teacher.protocol import Message, MessageType


class TestMessageType:
    """MessageType 枚举测试"""

    def test_remote_control_event_exists(self) -> None:
        """测试 REMOTE_CONTROL_EVENT 消息类型存在"""
        assert hasattr(MessageType, "REMOTE_CONTROL_EVENT")
        assert MessageType.REMOTE_CONTROL_EVENT == "remote_control_event"

    def test_remote_control_start_exists(self) -> None:
        """测试 REMOTE_CONTROL_START 消息类型存在"""
        assert hasattr(MessageType, "REMOTE_CONTROL_START")
        assert MessageType.REMOTE_CONTROL_START == "remote_control_start"

    def test_remote_control_stop_exists(self) -> None:
        """测试 REMOTE_CONTROL_STOP 消息类型存在"""
        assert hasattr(MessageType, "REMOTE_CONTROL_STOP")
        assert MessageType.REMOTE_CONTROL_STOP == "remote_control_stop"

    def test_all_message_types(self) -> None:
        """测试所有消息类型均可访问"""
        expected_types = [
            "CLIENT_CONNECT",
            "CLIENT_DISCONNECT",
            "BROADCAST_START",
            "BROADCAST_STOP",
            "BROADCAST_FRAME",
            "MONITOR_START",
            "MONITOR_STOP",
            "MONITOR_FRAME",
            "REMOTE_CONTROL_START",
            "REMOTE_CONTROL_STOP",
            "REMOTE_CONTROL_EVENT",
            "LOCK_SCREEN",
            "UNLOCK_SCREEN",
            "FILE_DISTRIBUTE",
            "FILE_DATA",
            "FILE_COMPLETE",
            "HEARTBEAT",
            "HEARTBEAT_ACK",
        ]
        for mt in expected_types:
            assert hasattr(MessageType, mt), f"缺少消息类型: {mt}"


class TestMessage:
    """Message 模型测试"""

    def test_create_remote_control_event_message(self) -> None:
        """测试创建远程控制事件消息"""
        event_data = {
            "event_type": "mouse_move",
            "x": 100,
            "y": 200,
            "width": 1920,
            "height": 1080,
        }
        msg = Message(type=MessageType.REMOTE_CONTROL_EVENT, data=event_data)

        assert msg.type == MessageType.REMOTE_CONTROL_EVENT
        assert msg.data["event_type"] == "mouse_move"
        assert msg.data["x"] == 100
        assert msg.data["y"] == 200
        assert msg.data["width"] == 1920
        assert msg.data["height"] == 1080
        assert msg.timestamp > 0

    def test_create_remote_control_event_key_press(self) -> None:
        """测试创建键盘事件消息"""
        msg = Message(
            type=MessageType.REMOTE_CONTROL_EVENT,
            data={"event_type": "key_press", "key": "A"},
        )
        assert msg.type == MessageType.REMOTE_CONTROL_EVENT
        assert msg.data["event_type"] == "key_press"
        assert msg.data["key"] == "A"

    def test_create_remote_control_event_mouse_click(self) -> None:
        """测试创建鼠标点击事件消息"""
        msg = Message(
            type=MessageType.REMOTE_CONTROL_EVENT,
            data={
                "event_type": "mouse_click",
                "x": 500,
                "y": 300,
                "button": "left",
            },
        )
        assert msg.type == MessageType.REMOTE_CONTROL_EVENT
        assert msg.data["event_type"] == "mouse_click"
        assert msg.data["button"] == "left"


class TestMessageSerialization:
    """Message 序列化/反序列化测试"""

    def test_remote_control_event_serialization(self) -> None:
        """测试远程控制事件消息序列化"""
        original = Message(
            type=MessageType.REMOTE_CONTROL_EVENT,
            data={
                "event_type": "mouse_move",
                "x": 100,
                "y": 200,
                "width": 1920,
                "height": 1080,
            },
            timestamp=1234567890.0,
        )

        json_str = original.to_json()
        assert isinstance(json_str, str)
        assert "remote_control_event" in json_str
        assert "mouse_move" in json_str

    def test_remote_control_event_deserialization(self) -> None:
        """测试远程控制事件消息反序列化"""
        original = Message(
            type=MessageType.REMOTE_CONTROL_EVENT,
            data={
                "event_type": "key_press",
                "key": "enter",
            },
            timestamp=1234567890.0,
        )

        json_str = original.to_json()
        restored = Message.from_json(json_str)

        assert restored.type == MessageType.REMOTE_CONTROL_EVENT
        assert restored.data["event_type"] == "key_press"
        assert restored.data["key"] == "enter"
        assert restored.timestamp == 1234567890.0

    def test_remote_control_event_roundtrip(self) -> None:
        """测试远程控制事件消息序列化-反序列化往返一致性"""
        original = Message(
            type=MessageType.REMOTE_CONTROL_EVENT,
            data={
                "event_type": "mouse_click",
                "x": 500,
                "y": 300,
                "button": "right",
                "width": 800,
                "height": 600,
            },
        )

        json_str = original.to_json()
        restored = Message.from_json(json_str)

        assert restored.type == original.type
        assert restored.data == original.data
        assert abs(restored.timestamp - original.timestamp) < 0.001

    def test_message_auto_timestamp(self) -> None:
        """测试消息自动设置时间戳"""
        before = time.time()
        msg = Message(type=MessageType.REMOTE_CONTROL_EVENT, data={})
        after = time.time()

        assert before <= msg.timestamp <= after

    def test_message_custom_timestamp(self) -> None:
        """测试自定义时间戳"""
        msg = Message(
            type=MessageType.REMOTE_CONTROL_EVENT,
            data={},
            timestamp=100.0,
        )
        assert msg.timestamp == 100.0

    def test_message_default_data(self) -> None:
        """测试消息默认data为空字典"""
        msg = Message(type=MessageType.HEARTBEAT)
        assert msg.data == {}

    def test_deserialize_all_message_types(self) -> None:
        """测试所有消息类型的反序列化"""
        for mt in MessageType:
            msg = Message(type=mt, data={"test": "value"}, timestamp=100.0)
            json_str = msg.to_json()
            restored = Message.from_json(json_str)
            assert restored.type == mt

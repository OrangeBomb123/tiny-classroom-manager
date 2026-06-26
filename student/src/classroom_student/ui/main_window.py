"""学生端主窗口 - 管理WebSocket连接与UI组件"""
from __future__ import annotations

import asyncio
import base64
import logging
import threading

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from ..config import DEFAULT_CONFIG
from ..core.screen_capture import ScreenCapture
from ..network.vnc_server import VNCServer
from ..network.websocket_client import WebSocketClient
from ..protocol import Message, MessageType
from .broadcast_viewer import BroadcastViewer
from .lock_screen import LockScreen

logger = logging.getLogger(__name__)


class MessageBridge(QObject):
    """消息桥接：将WebSocket线程的消息通过Qt信号转发到UI线程"""

    broadcast_start = pyqtSignal()
    broadcast_frame = pyqtSignal(bytes)
    broadcast_stop = pyqtSignal()
    monitor_start = pyqtSignal()
    monitor_stop = pyqtSignal()
    lock_screen = pyqtSignal()
    unlock_screen = pyqtSignal()
    remote_control_start = pyqtSignal()
    remote_control_stop = pyqtSignal()
    remote_control_event = pyqtSignal(dict)
    connection_status_changed = pyqtSignal(bool)


class MainWindow(QMainWindow):
    """学生端主窗口"""

    def __init__(self) -> None:
        super().__init__()
        self._config = DEFAULT_CONFIG.client
        self._client: WebSocketClient | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._client_thread: threading.Thread | None = None

        # 广播查看器
        self._broadcast_viewer: BroadcastViewer | None = None
        self._original_central: QWidget | None = None

        # 锁屏组件
        self._lock_screen = LockScreen()

        # 屏幕监控
        self._screen_capture: ScreenCapture | None = None
        self._monitor_timer = QTimer(self)
        self._monitor_timer.timeout.connect(self._capture_and_send_frame)

        # 远程控制服务
        self._vnc_server = VNCServer()
        self._remote_control_timer = QTimer(self)
        self._remote_control_timer.timeout.connect(self._capture_and_send_frame)

        # 消息桥接
        self._bridge = MessageBridge()

        self._setup_ui()
        self._connect_signals()
        self._setup_client()

    # ---- UI初始化 ----

    def _setup_ui(self) -> None:
        """初始化界面"""
        self.setWindowTitle("课堂管理 - 学生端")
        self.setMinimumSize(400, 300)
        self.resize(600, 400)

        # 中央部件 - 显示学生信息
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)

        # 学生ID
        self._id_label = QLabel(f"学生ID: {self._config.student_id}")
        self._id_label.setFont(QFont("", 12))
        self._id_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._id_label)

        # 学生姓名
        name = self._config.student_name or "未设置"
        self._name_label = QLabel(f"姓名: {name}")
        self._name_label.setFont(QFont("", 12))
        self._name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._name_label)

        # 状态提示
        self._status_label = QLabel("正在连接教师端...")
        self._status_label.setFont(QFont("", 10))
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_label.setStyleSheet("color: gray;")
        layout.addWidget(self._status_label)

        self.setCentralWidget(central)
        self._original_central = central

        # 状态栏
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)

        # 连接状态指示器
        self._conn_indicator = QLabel("\u25CF")  # ●
        self._conn_indicator.setFont(QFont("", 14))
        self._conn_indicator.setStyleSheet("color: red;")
        self._conn_indicator.setFixedWidth(20)

        self._conn_label = QLabel("未连接")

        status_widget = QWidget()
        status_layout = QHBoxLayout(status_widget)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.addWidget(self._conn_indicator)
        status_layout.addWidget(self._conn_label)

        self._status_bar.addPermanentWidget(status_widget)

    def _connect_signals(self) -> None:
        """连接桥接信号到槽函数"""
        self._bridge.broadcast_start.connect(self._on_broadcast_start)
        self._bridge.broadcast_frame.connect(self._on_broadcast_frame)
        self._bridge.broadcast_stop.connect(self._on_broadcast_stop)
        self._bridge.monitor_start.connect(self._on_monitor_start)
        self._bridge.monitor_stop.connect(self._on_monitor_stop)
        self._bridge.lock_screen.connect(self._on_lock_screen)
        self._bridge.unlock_screen.connect(self._on_unlock_screen)
        self._bridge.remote_control_start.connect(self._on_remote_control_start)
        self._bridge.remote_control_stop.connect(self._on_remote_control_stop)
        self._bridge.remote_control_event.connect(self._on_remote_control_event)
        self._bridge.connection_status_changed.connect(
            self._on_connection_status_changed
        )

    # ---- WebSocket客户端 ----

    def _setup_client(self) -> None:
        """初始化WebSocket客户端并启动连接线程"""
        self._client = WebSocketClient(self._config)

        # 注册同步回调，通过桥接信号转发到UI线程
        self._client.add_callback(
            MessageType.BROADCAST_START,
            lambda msg: self._bridge.broadcast_start.emit(),
        )
        self._client.add_callback(
            MessageType.BROADCAST_FRAME,
            self._on_broadcast_frame_callback,
        )
        self._client.add_callback(
            MessageType.BROADCAST_STOP,
            lambda msg: self._bridge.broadcast_stop.emit(),
        )
        self._client.add_callback(
            MessageType.MONITOR_START,
            lambda msg: self._bridge.monitor_start.emit(),
        )
        self._client.add_callback(
            MessageType.MONITOR_STOP,
            lambda msg: self._bridge.monitor_stop.emit(),
        )
        self._client.add_callback(
            MessageType.LOCK_SCREEN,
            lambda msg: self._bridge.lock_screen.emit(),
        )
        self._client.add_callback(
            MessageType.UNLOCK_SCREEN,
            lambda msg: self._bridge.unlock_screen.emit(),
        )
        self._client.add_callback(
            MessageType.REMOTE_CONTROL_START,
            lambda msg: self._bridge.remote_control_start.emit(),
        )
        self._client.add_callback(
            MessageType.REMOTE_CONTROL_STOP,
            lambda msg: self._bridge.remote_control_stop.emit(),
        )
        self._client.add_callback(
            MessageType.REMOTE_CONTROL_EVENT,
            self._on_remote_control_event_callback,
        )

        # 设置连接状态回调
        self._client.set_status_callback(self._on_client_status_changed)

        # 启动客户端线程
        self._loop = asyncio.new_event_loop()
        self._client_thread = threading.Thread(
            target=self._run_client_loop, daemon=True
        )
        self._client_thread.start()

    def _run_client_loop(self) -> None:
        """在独立线程中运行asyncio事件循环"""
        assert self._loop is not None
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._client_loop())
        except Exception:
            logger.exception("客户端事件循环异常退出")

    async def _client_loop(self) -> None:
        """客户端主循环"""
        assert self._client is not None
        if not await self._client.connect():
            self._bridge.connection_status_changed.emit(False)
            return
        self._bridge.connection_status_changed.emit(True)
        await asyncio.gather(
            self._client.start_heartbeat(),
            self._client.listen(),
        )

    def _on_client_status_changed(self, connected: bool) -> None:
        """客户端连接状态变更回调（在WebSocket线程中执行）"""
        self._bridge.connection_status_changed.emit(connected)

    def _on_broadcast_frame_callback(self, msg: Message) -> None:
        """广播帧回调 - 解码base64后发射信号（在WebSocket线程中执行）"""
        frame_b64 = msg.data.get("frame", "")
        if frame_b64:
            frame_bytes = base64.b64decode(frame_b64)
            self._bridge.broadcast_frame.emit(frame_bytes)

    def _on_remote_control_event_callback(self, msg: Message) -> None:
        """远程控制事件回调（在WebSocket线程中执行）"""
        self._bridge.remote_control_event.emit(msg.data)

    def _send_message(self, message: Message) -> None:
        """从UI线程安全地发送消息到WebSocket"""
        if self._loop is not None and self._client is not None and self._client.is_connected:
            asyncio.run_coroutine_threadsafe(self._client.send(message), self._loop)

    # ---- 消息处理槽函数 ----

    def _on_broadcast_start(self) -> None:
        """开始接收屏幕广播"""
        logger.info("开始接收屏幕广播")
        self._status_label.setText("正在接收屏幕广播")
        self._status_label.setStyleSheet("color: green;")

        if self._broadcast_viewer is None:
            self._broadcast_viewer = BroadcastViewer()
        self.setCentralWidget(self._broadcast_viewer)
        self._broadcast_viewer.show()

    def _on_broadcast_frame(self, frame_data: bytes) -> None:
        """显示广播帧"""
        if self._broadcast_viewer:
            self._broadcast_viewer.display_frame(frame_data)

    def _on_broadcast_stop(self) -> None:
        """停止接收屏幕广播"""
        logger.info("停止接收屏幕广播")
        self._status_label.setText("屏幕广播已结束")
        self._status_label.setStyleSheet("color: gray;")

        # 退出全屏
        if self.isFullScreen():
            self.showNormal()

        if self._broadcast_viewer:
            self._broadcast_viewer.setParent(None)
            self._broadcast_viewer = None
        if self._original_central:
            self.setCentralWidget(self._original_central)

    def _on_monitor_start(self) -> None:
        """开始屏幕监控"""
        logger.info("开始屏幕监控")
        self._status_label.setText("正在被教师监控")
        self._status_label.setStyleSheet("color: orange;")

        self._screen_capture = ScreenCapture(quality=self._config.screen_quality)
        interval_ms = 1000 // self._config.monitor_fps
        self._monitor_timer.start(interval_ms)

    def _on_monitor_stop(self) -> None:
        """停止屏幕监控"""
        logger.info("停止屏幕监控")
        self._status_label.setText("屏幕监控已停止")
        self._status_label.setStyleSheet("color: gray;")

        self._monitor_timer.stop()
        if self._screen_capture:
            self._screen_capture.close()
            self._screen_capture = None

    def _on_lock_screen(self) -> None:
        """锁定屏幕"""
        logger.info("屏幕已被锁定")
        self._status_label.setText("屏幕已锁定")
        self._status_label.setStyleSheet("color: red;")
        self._lock_screen.show_lock()

    def _on_unlock_screen(self) -> None:
        """解锁屏幕"""
        logger.info("屏幕已解锁")
        self._status_label.setText("屏幕已解锁")
        self._status_label.setStyleSheet("color: gray;")
        self._lock_screen.hide_lock()

    def _on_remote_control_start(self) -> None:
        """开始远程控制"""
        logger.info("远程控制已启动")
        self._status_label.setText("正在被教师远程控制")
        self._status_label.setStyleSheet("color: orange;")

        # 如果监控未在运行，需要启动屏幕捕获用于发送帧
        if self._screen_capture is None:
            self._screen_capture = ScreenCapture(quality=self._config.screen_quality)

        self._vnc_server.screen_capture = self._screen_capture
        self._vnc_server.start()

        # 启动远程控制帧发送定时器（如果监控定时器未运行）
        if not self._monitor_timer.isActive():
            interval_ms = 1000 // self._config.monitor_fps
            self._remote_control_timer.start(interval_ms)

    def _on_remote_control_stop(self) -> None:
        """停止远程控制"""
        logger.info("远程控制已停止")
        self._status_label.setText("远程控制已停止")
        self._status_label.setStyleSheet("color: gray;")

        self._vnc_server.stop()

        # 停止远程控制帧发送定时器（仅在监控未运行时）
        self._remote_control_timer.stop()

        # 如果监控也不在运行，释放屏幕捕获
        if not self._monitor_timer.isActive() and self._screen_capture:
            self._screen_capture.close()
            self._screen_capture = None

    def _on_remote_control_event(self, event_data: dict) -> None:
        """处理远程控制事件"""
        self._vnc_server.handle_event(event_data)

    def _on_connection_status_changed(self, connected: bool) -> None:
        """连接状态变更"""
        if connected:
            self._conn_indicator.setStyleSheet("color: green;")
            self._conn_label.setText("已连接")
            self._status_label.setText("已连接教师端")
            self._status_label.setStyleSheet("color: green;")
        else:
            self._conn_indicator.setStyleSheet("color: red;")
            self._conn_label.setText("未连接")
            self._status_label.setText("未连接教师端")
            self._status_label.setStyleSheet("color: red;")

    # ---- 屏幕监控 ----

    def _capture_and_send_frame(self) -> None:
        """捕获并发送屏幕帧给教师端"""
        if self._screen_capture is None or self._client is None:
            return
        try:
            frame_data = self._screen_capture.capture_frame()
            frame_b64 = base64.b64encode(frame_data).decode("ascii")
            msg = Message(
                type=MessageType.MONITOR_FRAME,
                data={"frame": frame_b64},
            )
            self._send_message(msg)
        except Exception:
            logger.exception("捕获屏幕帧失败")

    # ---- 窗口事件 ----

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """关闭窗口时清理资源"""
        self._monitor_timer.stop()
        self._remote_control_timer.stop()
        self._vnc_server.stop()
        if self._screen_capture:
            self._screen_capture.close()
            self._screen_capture = None

        self._lock_screen.hide_lock()

        # 停止客户端
        if self._loop is not None and not self._loop.is_closed():
            if self._client is not None:
                asyncio.run_coroutine_threadsafe(self._client.disconnect(), self._loop)
            self._loop.call_soon_threadsafe(self._loop.stop)

        event.accept()

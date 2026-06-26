"""主窗口 - 教师端应用主界面"""
from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ..config import DEFAULT_CONFIG, ServerConfig
from ..models.student import StudentInfo, StudentStatus
from ..server.websocket_server import WebSocketServer
from .broadcast_panel import BroadcastPanel
from .monitor_panel import MonitorPanel
from .remote_control import RemoteControlPanel
from .student_list import StudentListWidget

logger = logging.getLogger(__name__)


class _SignalBridge(QObject):
    """异步桥接器：将服务器事件转发为Qt信号，用于线程间通信"""

    # 学生连接/断开信号
    student_connected = pyqtSignal(str, str, str)  # student_id, name, ip
    student_disconnected = pyqtSignal(str)  # student_id

    # 监控帧信号
    monitor_frame_received = pyqtSignal(str, bytes)  # student_id, frame_data

    # 服务器状态信号
    server_started = pyqtSignal()
    server_stopped = pyqtSignal()
    server_error = pyqtSignal(str)  # error_message


class MainWindow(QMainWindow):
    """教师端主窗口"""

    def __init__(self, config: ServerConfig | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config or DEFAULT_CONFIG.server
        self._server = WebSocketServer(self._config)
        self._server_loop: asyncio.AbstractEventLoop | None = None
        self._server_thread: threading.Thread | None = None

        # 信号桥接器
        self._bridge = _SignalBridge()

        # 当前面板索引
        self._PANEL_BROADCAST = 0
        self._PANEL_MONITOR = 1
        self._PANEL_REMOTE = 2

        self._setup_ui()
        self._setup_server_callbacks()
        self._connect_signals()
        self._start_server()

    def _setup_ui(self) -> None:
        """初始化UI"""
        self.setWindowTitle("课堂管理系统 - 教师端")
        self.setMinimumSize(1200, 800)

        # 工具栏
        self._setup_toolbar()

        # 中央区域：左侧学生列表 + 右侧面板
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # 左侧边栏 - 学生列表
        self._student_list = StudentListWidget()
        self._student_list.setMinimumWidth(260)
        self._student_list.setMaximumWidth(360)
        self._student_list.setStyleSheet(
            "QWidget { border-right: 1px solid #ddd; }"
        )

        # 右侧面板区
        self._stacked = QStackedWidget()

        # 广播面板
        self._broadcast_panel = BroadcastPanel(self._config)

        # 监控面板
        self._monitor_panel = MonitorPanel()

        # 远程控制面板
        self._remote_panel = RemoteControlPanel()

        self._stacked.addWidget(self._broadcast_panel)
        self._stacked.addWidget(self._monitor_panel)
        self._stacked.addWidget(self._remote_panel)

        # 默认显示广播面板
        self._stacked.setCurrentIndex(self._PANEL_BROADCAST)

        main_layout.addWidget(self._student_list)
        main_layout.addWidget(self._stacked, 1)

        # 状态栏
        self._status_label = self.statusBar().addWidget(
            self._create_status_widget()
        )

    def _setup_toolbar(self) -> None:
        """设置工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        toolbar.setStyleSheet(
            "QToolBar { background: #2c3e50; border: none; padding: 4px; spacing: 6px; }"
            "QToolBar QToolButton { color: white; padding: 6px 12px; "
            "font-size: 13px; border-radius: 4px; }"
            "QToolBar QToolButton:hover { background: #34495e; }"
            "QToolBar QToolButton:checked { background: #1abc9c; }"
        )
        self.addToolBar(toolbar)

        # 屏幕广播
        self._action_broadcast = QAction("屏幕广播", self)
        self._action_broadcast.setCheckable(True)
        self._action_broadcast.setChecked(True)
        self._action_broadcast.triggered.connect(
            lambda: self._switch_panel(self._PANEL_BROADCAST)
        )
        toolbar.addAction(self._action_broadcast)

        # 屏幕监控
        self._action_monitor = QAction("屏幕监控", self)
        self._action_monitor.setCheckable(True)
        self._action_monitor.triggered.connect(
            lambda: self._switch_panel(self._PANEL_MONITOR)
        )
        toolbar.addAction(self._action_monitor)

        # 远程控制
        self._action_remote = QAction("远程控制", self)
        self._action_remote.setCheckable(True)
        self._action_remote.triggered.connect(
            lambda: self._switch_panel(self._PANEL_REMOTE)
        )
        toolbar.addAction(self._action_remote)

        toolbar.addSeparator()

        # 屏幕锁定
        self._action_lock = QAction("屏幕锁定", self)
        self._action_lock.triggered.connect(self._on_lock_screen)
        toolbar.addAction(self._action_lock)

        # 解除锁定
        self._action_unlock = QAction("解除锁定", self)
        self._action_unlock.triggered.connect(self._on_unlock_screen)
        toolbar.addAction(self._action_unlock)

        toolbar.addSeparator()

        # 文件分发
        self._action_file = QAction("文件分发", self)
        self._action_file.triggered.connect(self._on_file_distribute)
        toolbar.addAction(self._action_file)

        # 维护工具栏选中状态
        self._toolbar_actions = [
            self._action_broadcast,
            self._action_monitor,
            self._action_remote,
        ]

    def _switch_panel(self, index: int) -> None:
        """切换面板"""
        self._stacked.setCurrentIndex(index)
        # 更新工具栏按钮选中状态
        for i, action in enumerate(self._toolbar_actions):
            action.setChecked(i == index)

    def _create_status_widget(self) -> QWidget:
        """创建状态栏组件"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 0, 8, 0)

        self._online_count_label = self.statusBar().findChild(type(widget))
        # 直接在状态栏中显示
        self.statusBar().showMessage("在线学生: 0")
        return widget

    def _setup_server_callbacks(self) -> None:
        """设置服务器回调，将事件桥接到Qt信号"""
        def on_connect(student_id: str, data: dict) -> None:
            name = data.get("name", "")
            ip = data.get("ip_address", "")
            self._bridge.student_connected.emit(student_id, name, ip)

        def on_disconnect(student_id: str) -> None:
            self._bridge.student_disconnected.emit(student_id)

        def on_monitor_frame(student_id: str, frame_data: bytes) -> None:
            self._bridge.monitor_frame_received.emit(student_id, frame_data)

        self._server.on_student_connect = on_connect
        self._server.on_student_disconnect = on_disconnect
        self._server.on_monitor_frame = on_monitor_frame

    def _connect_signals(self) -> None:
        """连接所有信号"""
        # 服务器事件信号 -> UI更新
        self._bridge.student_connected.connect(self._on_student_connected)
        self._bridge.student_disconnected.connect(self._on_student_disconnected)
        self._bridge.monitor_frame_received.connect(self._on_monitor_frame)
        self._bridge.server_started.connect(self._on_server_started)
        self._bridge.server_error.connect(self._on_server_error)

        # 广播面板信号 -> 服务器操作
        self._broadcast_panel.start_broadcast_requested.connect(
            self._on_broadcast_start
        )
        self._broadcast_panel.stop_broadcast_requested.connect(
            self._on_broadcast_stop
        )
        self._broadcast_panel.send_frame_requested.connect(
            self._on_broadcast_send_frame
        )

        # 监控面板信号 -> 服务器操作
        self._monitor_panel.monitor_start_requested.connect(
            self._on_monitor_start
        )
        self._monitor_panel.monitor_stop_requested.connect(
            self._on_monitor_stop
        )

        # 远程控制面板信号 -> 服务器操作
        self._remote_panel.remote_start_requested.connect(
            self._on_remote_start
        )
        self._remote_panel.remote_stop_requested.connect(
            self._on_remote_stop
        )
        self._remote_panel.remote_event_requested.connect(
            self._on_remote_event
        )

    # --- 服务器线程管理 ---

    def _start_server(self) -> None:
        """在后台线程中启动WebSocket服务器"""
        self._server_thread = threading.Thread(
            target=self._run_server_loop,
            daemon=True,
        )
        self._server_thread.start()

    def _run_server_loop(self) -> None:
        """在后台线程中运行服务器事件循环"""
        self._server_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._server_loop)
        try:
            self._server_loop.run_until_complete(self._server.start())
            self._bridge.server_started.emit()
            # 保持事件循环运行
            self._server_loop.run_forever()
        except Exception as e:
            logger.exception("服务器事件循环异常")
            self._bridge.server_error.emit(str(e))
        finally:
            self._server_loop.close()

    def _run_async(self, coro: Any) -> None:
        """从UI线程安全地提交异步任务到服务器事件循环"""
        if self._server_loop and self._server_loop.is_running():
            asyncio.run_coroutine_threadsafe(coro, self._server_loop)
        else:
            logger.warning("服务器事件循环未运行，无法执行异步任务")

    def _stop_server(self) -> None:
        """停止WebSocket服务器"""
        if self._server_loop and self._server_loop.is_running():
            future = asyncio.run_coroutine_threadsafe(
                self._server.stop(), self._server_loop
            )
            try:
                future.result(timeout=5)
            except Exception:
                logger.exception("停止服务器超时")

            # 停止事件循环
            self._server_loop.call_soon_threadsafe(self._server_loop.stop)

    # --- UI事件处理 ---

    def _on_student_connected(self, student_id: str, name: str, ip: str) -> None:
        """学生连接时的UI更新"""
        student = StudentInfo(
            student_id=student_id,
            name=name,
            ip_address=ip,
            status=StudentStatus.ONLINE,
        )

        # 更新学生列表
        self._student_list.add_student(student)

        # 更新监控面板
        self._monitor_panel.add_student(student_id, name)

        # 更新远程控制面板
        self._remote_panel.add_student(student_id, name)

        # 更新在线计数
        self._update_online_count()

    def _on_student_disconnected(self, student_id: str) -> None:
        """学生断开时的UI更新"""
        # 更新学生列表状态
        self._student_list.update_student_status(student_id, StudentStatus.OFFLINE)

        # 更新监控面板
        self._monitor_panel.remove_student(student_id)

        # 更新远程控制面板
        self._remote_panel.remove_student(student_id)

        # 更新在线计数
        self._update_online_count()

    def _on_monitor_frame(self, student_id: str, frame_data: bytes) -> None:
        """收到监控帧时更新UI"""
        self._monitor_panel.update_monitor_frame(student_id, frame_data)

    def _on_server_started(self) -> None:
        """服务器启动后的UI更新"""
        self.statusBar().showMessage(
            f"服务器已启动: {self._config.host}:{self._config.port}"
        )
        logger.info("服务器已启动，UI已收到通知")

    def _on_server_error(self, error_msg: str) -> None:
        """服务器出错时的UI提示"""
        QMessageBox.critical(self, "服务器错误", f"服务器异常: {error_msg}")

    # --- 广播操作 ---

    def _on_broadcast_start(self) -> None:
        """处理开始广播请求"""
        # 在广播开始时捕获第一帧并发送
        if self._broadcast_panel.is_broadcasting and self._broadcast_panel._screen_capture:
            try:
                first_frame = self._broadcast_panel._screen_capture.capture_frame()
                self._run_async(self._server.start_broadcast(first_frame))
            except Exception:
                logger.exception("捕获首帧失败")

    def _on_broadcast_stop(self) -> None:
        """处理停止广播请求"""
        self._run_async(self._server.stop_broadcast())

    def _on_broadcast_send_frame(self, frame_data: bytes) -> None:
        """处理广播帧发送"""
        self._run_async(self._server.send_broadcast_frame(frame_data))

    # --- 监控操作 ---

    def _on_monitor_start(self, student_id: str) -> None:
        """处理开始监控请求"""
        self._run_async(self._server.start_monitor(student_id))
        self._monitor_panel.set_student_monitoring(student_id, True)

    def _on_monitor_stop(self, student_id: str) -> None:
        """处理停止监控请求"""
        self._run_async(self._server.stop_monitor(student_id))
        self._monitor_panel.set_student_monitoring(student_id, False)

    # --- 远程控制操作 ---

    def _on_remote_start(self, student_id: str) -> None:
        """处理请求远程控制"""
        self._run_async(self._server.start_remote_control(student_id))
        self._remote_panel.set_controlling(student_id, True)

    def _on_remote_stop(self, student_id: str) -> None:
        """处理停止远程控制"""
        self._run_async(self._server.stop_remote_control(student_id))
        self._remote_panel.set_controlling(student_id, False)

    def _on_remote_event(self, student_id: str, event_data: dict) -> None:
        """处理远程控制事件，发送给学生端"""
        self._run_async(self._server.send_remote_control_event(student_id, event_data))

    # --- 屏幕锁定操作 ---

    def _on_lock_screen(self) -> None:
        """锁定选中学生的屏幕"""
        selected = self._student_list.get_selected_student_ids()
        if selected:
            self._run_async(self._server.lock_screen(selected))
            for sid in selected:
                self._student_list.update_student_status(sid, StudentStatus.LOCKED)
        else:
            # 如果没有选中，锁定全部
            self._run_async(self._server.lock_screen())
            self.statusBar().showMessage("已锁定全部学生屏幕", 3000)

    def _on_unlock_screen(self) -> None:
        """解锁选中学生的屏幕"""
        selected = self._student_list.get_selected_student_ids()
        if selected:
            self._run_async(self._server.unlock_screen(selected))
            for sid in selected:
                self._student_list.update_student_status(sid, StudentStatus.ONLINE)
        else:
            self._run_async(self._server.unlock_screen())
            self.statusBar().showMessage("已解锁全部学生屏幕", 3000)

    # --- 文件分发操作 ---

    def _on_file_distribute(self) -> None:
        """文件分发（占位）"""
        QMessageBox.information(
            self, "文件分发", "文件分发功能将在后续版本中实现。"
        )

    # --- 辅助方法 ---

    def _update_online_count(self) -> None:
        """更新在线学生数量"""
        count = self._server.connection_manager.online_count
        self.statusBar().showMessage(f"在线学生: {count}")

    # --- 窗口事件 ---

    def closeEvent(self, event: Any) -> None:
        """窗口关闭事件：清理资源"""
        # 停止广播
        self._broadcast_panel.stop_broadcast_if_active()

        # 停止所有监控
        monitored = self._monitor_panel.stop_all_monitoring()
        for sid in monitored:
            self._run_async(self._server.stop_monitor(sid))

        # 停止服务器
        self._stop_server()

        super().closeEvent(event)

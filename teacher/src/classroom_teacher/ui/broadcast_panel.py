"""屏幕广播面板 - 控制屏幕广播功能"""
from __future__ import annotations

import logging
import time

from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..config import ServerConfig
from ..core.screen_capture import ScreenCapture

logger = logging.getLogger(__name__)


class BroadcastPanel(QWidget):
    """屏幕广播控制面板"""

    # 信号：请求调用异步服务器方法
    start_broadcast_requested = pyqtSignal()
    stop_broadcast_requested = pyqtSignal()
    send_frame_requested = pyqtSignal(bytes)  # frame_data

    def __init__(
        self,
        config: ServerConfig | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._config = config or ServerConfig()
        self._screen_capture: ScreenCapture | None = None
        self._is_broadcasting = False
        self._frame_timer = QTimer(self)
        self._frame_timer.timeout.connect(self._capture_and_send_frame)
        self._frame_count = 0
        self._fps_time = time.time()
        self._current_fps = 0.0
        self._setup_ui()

    def _setup_ui(self) -> None:
        """初始化UI"""
        layout = QVBoxLayout(self)

        # 控制按钮区域
        control_group = QGroupBox("广播控制")
        control_layout = QHBoxLayout(control_group)

        self._start_btn = QPushButton("开始广播")
        self._start_btn.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; "
            "padding: 8px 16px; font-size: 14px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #45a049; }"
        )
        self._start_btn.clicked.connect(self._on_start_broadcast)

        self._stop_btn = QPushButton("停止广播")
        self._stop_btn.setStyleSheet(
            "QPushButton { background-color: #f44336; color: white; "
            "padding: 8px 16px; font-size: 14px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #da190b; }"
        )
        self._stop_btn.setEnabled(False)
        self._stop_btn.clicked.connect(self._on_stop_broadcast)

        control_layout.addWidget(self._start_btn)
        control_layout.addWidget(self._stop_btn)
        control_layout.addStretch()

        layout.addWidget(control_group)

        # 状态信息区域
        status_group = QGroupBox("广播状态")
        status_layout = QVBoxLayout(status_group)

        self._status_label = QLabel("状态: 未开始")
        self._status_label.setStyleSheet("font-size: 13px;")
        self._fps_label = QLabel("FPS: --")
        self._fps_label.setStyleSheet("font-size: 13px;")
        self._frame_count_label = QLabel("已发送帧数: 0")
        self._frame_count_label.setStyleSheet("font-size: 13px;")

        status_layout.addWidget(self._status_label)
        status_layout.addWidget(self._fps_label)
        status_layout.addWidget(self._frame_count_label)

        layout.addWidget(status_group)

        # 预览区域
        preview_group = QGroupBox("广播预览")
        preview_layout = QVBoxLayout(preview_group)

        self._preview_label = QLabel("等待广播开始...")
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_label.setMinimumSize(640, 360)
        self._preview_label.setStyleSheet(
            "QLabel { background-color: #1a1a2e; color: #aaa; "
            "border: 1px solid #333; border-radius: 4px; }"
        )

        preview_layout.addWidget(self._preview_label)

        layout.addWidget(preview_group)
        layout.addStretch()

    @property
    def is_broadcasting(self) -> bool:
        return self._is_broadcasting

    def _on_start_broadcast(self) -> None:
        """开始广播"""
        if self._is_broadcasting:
            return

        try:
            self._screen_capture = ScreenCapture(
                quality=self._config.screen_quality,
            )
        except Exception:
            logger.exception("初始化屏幕捕获器失败")
            self._status_label.setText("状态: 初始化失败")
            return

        self._is_broadcasting = True
        self._frame_count = 0
        self._fps_time = time.time()
        self._current_fps = 0.0

        # 更新UI状态
        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._status_label.setText("状态: 广播中")

        # 发送开始广播信号（由MainWindow处理服务器调用）
        self.start_broadcast_requested.emit()

        # 启动帧捕获定时器
        interval_ms = max(1, int(1000 / self._config.broadcast_fps))
        self._frame_timer.start(interval_ms)

    def _on_stop_broadcast(self) -> None:
        """停止广播"""
        if not self._is_broadcasting:
            return

        self._is_broadcasting = False
        self._frame_timer.stop()

        # 关闭屏幕捕获器
        if self._screen_capture:
            self._screen_capture.close()
            self._screen_capture = None

        # 更新UI状态
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._status_label.setText("状态: 已停止")
        self._fps_label.setText("FPS: --")

        # 发送停止广播信号
        self.stop_broadcast_requested.emit()

    def _capture_and_send_frame(self) -> None:
        """捕获屏幕帧并发送"""
        if not self._is_broadcasting or not self._screen_capture:
            return

        try:
            frame_data = self._screen_capture.capture_frame()
        except Exception:
            logger.exception("捕获屏幕帧失败")
            return

        # 更新预览
        self._update_preview(frame_data)

        # 发送帧数据信号（由MainWindow处理服务器调用）
        self.send_frame_requested.emit(frame_data)

        # 更新统计
        self._frame_count += 1
        self._frame_count_label.setText(f"已发送帧数: {self._frame_count}")

        # 计算FPS（每秒更新一次）
        now = time.time()
        elapsed = now - self._fps_time
        if elapsed >= 1.0:
            self._current_fps = self._frame_count / elapsed
            self._fps_label.setText(f"FPS: {self._current_fps:.1f}")
            self._frame_count = 0
            self._fps_time = now

    def _update_preview(self, frame_data: bytes) -> None:
        """更新预览画面"""
        try:
            img = QImage()
            if img.loadFromData(frame_data):
                # 缩放到预览区域大小
                scaled = img.scaled(
                    self._preview_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._preview_label.setPixmap(QPixmap.fromImage(scaled))
        except Exception:
            logger.debug("更新预览画面失败")

    def stop_broadcast_if_active(self) -> None:
        """如果正在广播则停止（用于窗口关闭时清理）"""
        if self._is_broadcasting:
            self._on_stop_broadcast()

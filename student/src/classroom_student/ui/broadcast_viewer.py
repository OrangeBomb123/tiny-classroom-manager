"""屏幕广播查看器 - 显示教师端的屏幕广播画面"""
from __future__ import annotations

import logging

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

logger = logging.getLogger(__name__)


class BroadcastViewer(QWidget):
    """显示教师端屏幕广播的组件"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_pixmap: QPixmap | None = None
        self._is_fullscreen = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 画面显示区域
        self._image_label = QLabel()
        self._image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._image_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._image_label.setStyleSheet("background-color: black;")
        layout.addWidget(self._image_label)

        # 全屏时的浮动退出按钮
        self._exit_fs_button = QPushButton("退出全屏", self._image_label)
        self._exit_fs_button.setFixedSize(120, 40)
        self._exit_fs_button.setStyleSheet(
            "QPushButton { background-color: rgba(0,0,0,180); color: white; "
            "border: 1px solid white; border-radius: 5px; font-size: 14px; }"
            "QPushButton:hover { background-color: rgba(50,50,50,200); }"
        )
        self._exit_fs_button.clicked.connect(self.toggle_fullscreen)
        self._exit_fs_button.hide()

    def display_frame(self, frame_data: bytes) -> None:
        """显示一帧画面

        Args:
            frame_data: JPEG格式的帧数据
        """
        pixmap = QPixmap()
        if pixmap.loadFromData(frame_data, "JPEG"):
            self._current_pixmap = pixmap
            self._update_display()
        else:
            logger.warning("无法解码广播帧")

    def _update_display(self) -> None:
        """根据当前控件大小缩放并显示画面"""
        if self._current_pixmap and not self._current_pixmap.isNull():
            scaled = self._current_pixmap.scaled(
                self._image_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._image_label.setPixmap(scaled)

    def toggle_fullscreen(self) -> None:
        """切换全屏/窗口模式"""
        if self._is_fullscreen:
            self._exit_fs_button.hide()
            self.window().showNormal()
        else:
            self.window().showFullScreen()
            self._update_exit_button_position()
            self._exit_fs_button.show()
        self._is_fullscreen = not self._is_fullscreen

    def _update_exit_button_position(self) -> None:
        """更新退出全屏按钮位置到右上角"""
        self._exit_fs_button.move(
            self._image_label.width() - self._exit_fs_button.width() - 10,
            10,
        )

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        """窗口大小变化时重新缩放画面"""
        super().resizeEvent(event)
        self._update_display()
        if self._exit_fs_button.isVisible():
            self._update_exit_button_position()

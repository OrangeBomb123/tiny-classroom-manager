"""屏幕锁定组件 - 全屏覆盖，学生无法关闭"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget


class LockScreen(QWidget):
    """全屏锁定屏幕，覆盖整个屏幕且无法被学生关闭"""

    def __init__(self, message: str = "屏幕已被教师锁定") -> None:
        super().__init__()
        self._message = message
        self._setup_ui()

    def _setup_ui(self) -> None:
        """初始化界面"""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setStyleSheet("background-color: #1a1a2e; color: white;")

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        # 锁定图标文字
        self._icon_label = QLabel("LOCK")
        self._icon_label.setFont(QFont("Arial", 72, QFont.Weight.Bold))
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setStyleSheet("color: #e94560;")
        layout.addWidget(self._icon_label)

        # 提示消息
        self._message_label = QLabel(self._message)
        self._message_label.setFont(QFont("", 24))
        self._message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._message_label.setWordWrap(True)
        layout.addWidget(self._message_label)

    def set_message(self, text: str) -> None:
        """设置显示消息"""
        self._message = text
        self._message_label.setText(text)

    def show_lock(self) -> None:
        """显示锁定屏幕，覆盖主屏幕"""
        screen = QApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.availableGeometry())
        self.show()
        self.activateWindow()
        self.raise_()

    def hide_lock(self) -> None:
        """隐藏锁定屏幕"""
        self.hide()

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        """拦截所有键盘事件，防止学生操作"""
        pass

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """禁止关闭"""
        event.ignore()

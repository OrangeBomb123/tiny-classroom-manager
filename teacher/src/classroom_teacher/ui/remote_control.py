"""远程控制面板 - 控制远程桌面功能

包含：
- RemoteControlPanel：学生选择与控制按钮
- RemoteControlOverlay：覆盖在监控画面上捕获鼠标/键盘事件
"""
from __future__ import annotations

import logging

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QMouseEvent, QKeyEvent
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

logger = logging.getLogger(__name__)


class RemoteControlOverlay(QFrame):
    """远程控制覆盖层 - 叠加在监控画面上，捕获鼠标和键盘事件

    当教师端处于远程控制模式时，此覆盖层显示在学生屏幕画面上方，
    捕获所有鼠标/键盘输入并通过信号发送给学生端执行。
    """

    # 信号：远程控制事件（event_data: dict）
    remote_event = pyqtSignal(dict)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._student_screen_width = 0
        self._student_screen_height = 0
        self._setup_ui()

    def _setup_ui(self) -> None:
        """初始化覆盖层UI"""
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("background: transparent;")
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

        # 控制提示
        self._hint_label = QLabel("远程控制中 - 鼠标和键盘操作将发送到学生端")
        self._hint_label.setStyleSheet(
            "background-color: rgba(255, 152, 0, 200); "
            "color: white; padding: 6px 12px; border-radius: 4px; "
            "font-size: 12px;"
        )
        self._hint_label.setParent(self)
        self._hint_label.adjustSize()

    def set_student_screen_size(self, width: int, height: int) -> None:
        """设置学生端屏幕分辨率，用于坐标映射"""
        self._student_screen_width = width
        self._student_screen_height = height

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        """窗口大小变化时更新提示标签位置"""
        super().resizeEvent(event)
        self._hint_label.move(
            (self.width() - self._hint_label.width()) // 2, 4
        )

    # ---- 鼠标事件 ----

    def _map_to_student(self, x: int, y: int) -> tuple[int, int]:
        """将覆盖层上的坐标映射到学生端屏幕坐标"""
        if self._student_screen_width <= 0 or self._student_screen_height <= 0:
            return x, y

        # 覆盖层尺寸
        overlay_w = self.width()
        overlay_h = self.height()

        if overlay_w <= 0 or overlay_h <= 0:
            return x, y

        mapped_x = int(x * self._student_screen_width / overlay_w)
        mapped_y = int(y * self._student_screen_height / overlay_h)

        mapped_x = max(0, min(mapped_x, self._student_screen_width - 1))
        mapped_y = max(0, min(mapped_y, self._student_screen_height - 1))

        return mapped_x, mapped_y

    def _get_button_name(self, button: Qt.MouseButton) -> str:
        """将Qt鼠标按键转换为按钮名称"""
        if button == Qt.MouseButton.LeftButton:
            return "left"
        elif button == Qt.MouseButton.RightButton:
            return "right"
        elif button == Qt.MouseButton.MiddleButton:
            return "middle"
        return "left"

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        """鼠标移动"""
        x, y = self._map_to_student(event.position().x(), event.position().y())
        self.remote_event.emit({
            "event_type": "mouse_move",
            "x": x,
            "y": y,
            "width": self._student_screen_width,
            "height": self._student_screen_height,
        })
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        """鼠标按下"""
        x, y = self._map_to_student(event.position().x(), event.position().y())
        button = self._get_button_name(event.button())
        self.remote_event.emit({
            "event_type": "mouse_click",
            "x": x,
            "y": y,
            "button": button,
            "width": self._student_screen_width,
            "height": self._student_screen_height,
        })
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # type: ignore[override]
        """鼠标双击"""
        x, y = self._map_to_student(event.position().x(), event.position().y())
        button = self._get_button_name(event.button())
        self.remote_event.emit({
            "event_type": "mouse_double_click",
            "x": x,
            "y": y,
            "button": button,
            "width": self._student_screen_width,
            "height": self._student_screen_height,
        })
        super().mouseDoubleClickEvent(event)

    # ---- 键盘事件 ----

    def _key_to_name(self, key: int) -> str:
        """将Qt键码转换为按键名称"""
        # 特殊按键映射
        _KEY_MAP = {
            Qt.Key.Key_Backspace: "backspace",
            Qt.Key.Key_Tab: "tab",
            Qt.Key.Key_Return: "enter",
            Qt.Key.Key_Enter: "enter",
            Qt.Key.Key_Shift: "shift",
            Qt.Key.Key_Control: "ctrl",
            Qt.Key.Key_Alt: "alt",
            Qt.Key.Key_Pause: "pause",
            Qt.Key.Key_CapsLock: "capslock",
            Qt.Key.Key_Escape: "escape",
            Qt.Key.Key_Space: "space",
            Qt.Key.Key_PageUp: "page_up",
            Qt.Key.Key_PageDown: "page_down",
            Qt.Key.Key_End: "end",
            Qt.Key.Key_Home: "home",
            Qt.Key.Key_Left: "left",
            Qt.Key.Key_Up: "up",
            Qt.Key.Key_Right: "right",
            Qt.Key.Key_Down: "down",
            Qt.Key.Key_Insert: "insert",
            Qt.Key.Key_Delete: "delete",
            Qt.Key.Key_F1: "f1",
            Qt.Key.Key_F2: "f2",
            Qt.Key.Key_F3: "f3",
            Qt.Key.Key_F4: "f4",
            Qt.Key.Key_F5: "f5",
            Qt.Key.Key_F6: "f6",
            Qt.Key.Key_F7: "f7",
            Qt.Key.Key_F8: "f8",
            Qt.Key.Key_F9: "f9",
            Qt.Key.Key_F10: "f10",
            Qt.Key.Key_F11: "f11",
            Qt.Key.Key_F12: "f12",
            Qt.Key.Key_NumLock: "numlock",
            Qt.Key.Key_ScrollLock: "scrolllock",
            Qt.Key.Key_Meta: "win",
            Qt.Key.Key_Print: "printscreen",
        }

        if key in _KEY_MAP:
            return _KEY_MAP[key]

        # 可打印字符
        if 32 <= key <= 126:
            return chr(key).lower()

        logger.debug("未映射的按键: %d", key)
        return f"unknown_{key}"

    def keyPressEvent(self, event: QKeyEvent) -> None:  # type: ignore[override]
        """按键按下"""
        key_name = self._key_to_name(event.key())
        self.remote_event.emit({
            "event_type": "key_press",
            "key": key_name,
        })
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:  # type: ignore[override]
        """按键释放"""
        key_name = self._key_to_name(event.key())
        self.remote_event.emit({
            "event_type": "key_release",
            "key": key_name,
        })
        super().keyReleaseEvent(event)


class RemoteControlPanel(QWidget):
    """远程控制面板"""

    # 信号：请求服务器操作
    remote_start_requested = pyqtSignal(str)  # student_id
    remote_stop_requested = pyqtSignal(str)  # student_id
    remote_event_requested = pyqtSignal(str, dict)  # student_id, event_data

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_student_id: str | None = None
        self._is_controlling = False
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """初始化UI"""
        layout = QVBoxLayout(self)

        # 学生选择区域
        select_group = QGroupBox("选择学生")
        select_layout = QVBoxLayout(select_group)

        select_row = QHBoxLayout()
        select_label = QLabel("目标学生:")
        select_label.setStyleSheet("font-size: 13px;")

        self._student_combo = QComboBox()
        self._student_combo.setMinimumWidth(200)
        self._student_combo.currentIndexChanged.connect(self._on_student_selected)

        select_row.addWidget(select_label)
        select_row.addWidget(self._student_combo, 1)

        select_layout.addLayout(select_row)

        self._student_info_label = QLabel("请选择要远程控制的学生")
        self._student_info_label.setStyleSheet("color: #888; font-size: 12px;")

        select_layout.addWidget(self._student_info_label)

        layout.addWidget(select_group)

        # 控制按钮区域
        control_group = QGroupBox("远程控制")
        control_layout = QVBoxLayout(control_group)

        btn_row = QHBoxLayout()

        self._start_btn = QPushButton("请求远程控制")
        self._start_btn.setStyleSheet(
            "QPushButton { background-color: #FF9800; color: white; "
            "padding: 10px 20px; font-size: 14px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #F57C00; }"
            "QPushButton:disabled { background-color: #ccc; }"
        )
        self._start_btn.setEnabled(False)
        self._start_btn.clicked.connect(self._on_start_control)

        self._stop_btn = QPushButton("停止远程控制")
        self._stop_btn.setStyleSheet(
            "QPushButton { background-color: #f44336; color: white; "
            "padding: 10px 20px; font-size: 14px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #da190b; }"
            "QPushButton:disabled { background-color: #ccc; }"
        )
        self._stop_btn.setEnabled(False)
        self._stop_btn.clicked.connect(self._on_stop_control)

        btn_row.addWidget(self._start_btn)
        btn_row.addWidget(self._stop_btn)

        control_layout.addLayout(btn_row)

        # 状态显示
        self._status_label = QLabel("状态: 未连接")
        self._status_label.setStyleSheet("font-size: 13px; padding: 8px 0;")

        control_layout.addWidget(self._status_label)

        # 远程控制覆盖层（默认隐藏）
        self._overlay = RemoteControlOverlay(self)
        self._overlay.hide()

        # 提示信息
        tip_label = QLabel(
            "提示：远程控制功能需要学生端配合。\n"
            "点击『请求远程控制』后，将向学生端发送远程控制请求。\n"
            "远程控制激活后，在监控画面上的鼠标和键盘操作将发送到学生端执行。"
        )
        tip_label.setStyleSheet("color: #888; font-size: 11px; padding: 8px;")
        tip_label.setWordWrap(True)

        control_layout.addWidget(tip_label)

        layout.addWidget(control_group)
        layout.addStretch()

    def _connect_signals(self) -> None:
        """连接内部信号"""
        self._overlay.remote_event.connect(self._on_overlay_event)

    def _on_overlay_event(self, event_data: dict) -> None:
        """覆盖层产生远程控制事件，转发到外部"""
        if self._is_controlling and self._current_student_id:
            self.remote_event_requested.emit(self._current_student_id, event_data)

    @property
    def overlay(self) -> RemoteControlOverlay:
        """获取远程控制覆盖层，供监控面板叠加使用"""
        return self._overlay

    def activate_overlay(self, student_screen_width: int = 0, student_screen_height: int = 0) -> None:
        """激活远程控制覆盖层"""
        self._overlay.set_student_screen_size(student_screen_width, student_screen_height)
        self._overlay.show()
        self._overlay.raise_()
        self._overlay.setFocus()

    def deactivate_overlay(self) -> None:
        """停用远程控制覆盖层"""
        self._overlay.hide()

    def add_student(self, student_id: str, name: str = "") -> None:
        """添加可选学生"""
        display = name or student_id
        # 避免重复添加
        for i in range(self._student_combo.count()):
            if self._student_combo.itemData(i) == student_id:
                self._student_combo.setItemText(i, display)
                return

        self._student_combo.addItem(display, student_id)
        self._update_button_state()

    def remove_student(self, student_id: str) -> None:
        """移除可选学生"""
        for i in range(self._student_combo.count()):
            if self._student_combo.itemData(i) == student_id:
                self._student_combo.removeItem(i)
                break

        # 如果移除的是当前控制的学生，停止远程控制
        if self._current_student_id == student_id:
            self._is_controlling = False
            self._current_student_id = None
            self.deactivate_overlay()
            self._status_label.setText("状态: 学生已断开")

        self._update_button_state()

    def set_controlling(self, student_id: str, controlling: bool) -> None:
        """设置远程控制状态"""
        self._is_controlling = controlling
        if controlling:
            self._current_student_id = student_id
            self._status_label.setText(f"状态: 正在远程控制 {student_id}")
            self.activate_overlay()
        else:
            self._status_label.setText("状态: 远程控制已停止")
            self.deactivate_overlay()

        self._update_button_state()

    def clear_students(self) -> None:
        """清空学生列表"""
        self._student_combo.clear()
        self._current_student_id = None
        self._is_controlling = False
        self.deactivate_overlay()
        self._update_button_state()

    def _on_student_selected(self, index: int) -> None:
        """选择学生"""
        if index < 0:
            self._current_student_id = None
            self._student_info_label.setText("请选择要远程控制的学生")
        else:
            self._current_student_id = self._student_combo.itemData(index)
            self._student_info_label.setText(
                f"已选择: {self._student_combo.currentText()}"
            )
        self._update_button_state()

    def _on_start_control(self) -> None:
        """请求远程控制"""
        if not self._current_student_id:
            return
        self._status_label.setText(
            f"状态: 正在请求远程控制 {self._current_student_id}..."
        )
        self.remote_start_requested.emit(self._current_student_id)

    def _on_stop_control(self) -> None:
        """停止远程控制"""
        if not self._current_student_id:
            return
        self.remote_stop_requested.emit(self._current_student_id)

    def _update_button_state(self) -> None:
        """更新按钮状态"""
        has_selection = self._current_student_id is not None
        if self._is_controlling:
            self._start_btn.setEnabled(False)
            self._stop_btn.setEnabled(True)
            self._student_combo.setEnabled(False)
        else:
            self._start_btn.setEnabled(has_selection)
            self._stop_btn.setEnabled(False)
            self._student_combo.setEnabled(True)

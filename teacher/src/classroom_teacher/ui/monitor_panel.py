"""屏幕监控面板 - 查看学生屏幕"""
from __future__ import annotations

import logging

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

logger = logging.getLogger(__name__)


class _StudentScreenCard(QWidget):
    """单个学生屏幕卡片"""

    # 信号：请求开始/停止监控该学生
    monitor_start_requested = pyqtSignal(str)  # student_id
    monitor_stop_requested = pyqtSignal(str)  # student_id

    def __init__(self, student_id: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._student_id = student_id
        self._is_monitoring = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        # 学生信息栏
        header = QHBoxLayout()
        self._name_label = QLabel(self._student_id)
        self._name_label.setStyleSheet("font-weight: bold; font-size: 12px;")

        self._toggle_btn = QPushButton("开始监控")
        self._toggle_btn.setFixedWidth(80)
        self._toggle_btn.setStyleSheet(
            "QPushButton { background-color: #2196F3; color: white; "
            "padding: 2px 8px; font-size: 11px; border-radius: 3px; }"
            "QPushButton:hover { background-color: #1976D2; }"
        )
        self._toggle_btn.clicked.connect(self._on_toggle)

        header.addWidget(self._name_label)
        header.addStretch()
        header.addWidget(self._toggle_btn)

        layout.addLayout(header)

        # 屏幕显示区域
        self._screen_label = QLabel("等待监控...")
        self._screen_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._screen_label.setMinimumSize(320, 180)
        self._screen_label.setStyleSheet(
            "QLabel { background-color: #1a1a2e; color: #666; "
            "border: 1px solid #333; border-radius: 4px; }"
        )

        layout.addWidget(self._screen_label)

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def is_monitoring(self) -> bool:
        return self._is_monitoring

    def set_student_name(self, name: str) -> None:
        """设置学生显示名称"""
        self._name_label.setText(name or self._student_id)

    def update_frame(self, frame_data: bytes) -> None:
        """更新屏幕帧"""
        img = QImage()
        if img.loadFromData(frame_data):
            scaled = img.scaled(
                self._screen_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._screen_label.setPixmap(QPixmap.fromImage(scaled))

    def start_monitoring(self) -> None:
        """切换到监控中状态"""
        self._is_monitoring = True
        self._toggle_btn.setText("停止监控")
        self._toggle_btn.setStyleSheet(
            "QPushButton { background-color: #f44336; color: white; "
            "padding: 2px 8px; font-size: 11px; border-radius: 3px; }"
            "QPushButton:hover { background-color: #da190b; }"
        )

    def stop_monitoring(self) -> None:
        """切换到未监控状态"""
        self._is_monitoring = False
        self._toggle_btn.setText("开始监控")
        self._toggle_btn.setStyleSheet(
            "QPushButton { background-color: #2196F3; color: white; "
            "padding: 2px 8px; font-size: 11px; border-radius: 3px; }"
            "QPushButton:hover { background-color: #1976D2; }"
        )
        self._screen_label.clear()
        self._screen_label.setText("监控已停止")

    def _on_toggle(self) -> None:
        """切换监控状态"""
        if self._is_monitoring:
            self.monitor_stop_requested.emit(self._student_id)
        else:
            self.monitor_start_requested.emit(self._student_id)


class MonitorPanel(QWidget):
    """屏幕监控面板"""

    # 信号：请求服务器操作
    monitor_start_requested = pyqtSignal(str)  # student_id
    monitor_stop_requested = pyqtSignal(str)  # student_id

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cards: dict[str, _StudentScreenCard] = {}
        self._grid_cols = 3
        self._setup_ui()

    def _setup_ui(self) -> None:
        """初始化UI"""
        layout = QVBoxLayout(self)

        # 工具栏
        toolbar = QHBoxLayout()

        cols_label = QLabel("每行显示:")
        cols_label.setStyleSheet("font-size: 12px;")
        self._cols_spin = QSpinBox()
        self._cols_spin.setRange(2, 6)
        self._cols_spin.setValue(self._grid_cols)
        self._cols_spin.valueChanged.connect(self._on_cols_changed)

        self._monitor_all_btn = QPushButton("全部监控")
        self._monitor_all_btn.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; "
            "padding: 6px 12px; font-size: 12px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #45a049; }"
        )
        self._monitor_all_btn.clicked.connect(self._on_monitor_all)

        self._stop_all_btn = QPushButton("全部停止")
        self._stop_all_btn.setStyleSheet(
            "QPushButton { background-color: #f44336; color: white; "
            "padding: 6px 12px; font-size: 12px; border-radius: 4px; }"
            "QPushButton:hover { background-color: #da190b; }"
        )
        self._stop_all_btn.clicked.connect(self._on_stop_all)

        toolbar.addWidget(cols_label)
        toolbar.addWidget(self._cols_spin)
        toolbar.addStretch()
        toolbar.addWidget(self._monitor_all_btn)
        toolbar.addWidget(self._stop_all_btn)

        layout.addLayout(toolbar)

        # 滚动区域包含网格
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        self._grid_container = QWidget()
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setSpacing(8)

        scroll.setWidget(self._grid_container)
        layout.addWidget(scroll)

        # 空提示
        self._empty_label = QLabel("暂无在线学生，等待学生连接...")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet(
            "QLabel { color: #888; font-size: 16px; padding: 40px; }"
        )
        layout.addWidget(self._empty_label)
        self._empty_label.setVisible(True)
        self._grid_container.setVisible(False)

    def add_student(self, student_id: str, name: str = "") -> None:
        """添加学生到监控面板"""
        if student_id in self._cards:
            card = self._cards[student_id]
            if name:
                card.set_student_name(name)
            return

        card = _StudentScreenCard(student_id)
        if name:
            card.set_student_name(name)
        card.monitor_start_requested.connect(self.monitor_start_requested.emit)
        card.monitor_stop_requested.connect(self.monitor_stop_requested.emit)

        self._cards[student_id] = card
        self._refresh_grid()
        self._update_empty_state()

    def remove_student(self, student_id: str) -> None:
        """从监控面板移除学生"""
        card = self._cards.pop(student_id, None)
        if card:
            card.setParent(None)
            card.deleteLater()
            self._refresh_grid()
            self._update_empty_state()

    def update_monitor_frame(self, student_id: str, frame_data: bytes) -> None:
        """更新学生的监控帧画面"""
        card = self._cards.get(student_id)
        if card and card.is_monitoring:
            card.update_frame(frame_data)

    def set_student_monitoring(self, student_id: str, monitoring: bool) -> None:
        """设置学生监控状态"""
        card = self._cards.get(student_id)
        if card:
            if monitoring:
                card.start_monitoring()
            else:
                card.stop_monitoring()

    def get_monitored_student_ids(self) -> list[str]:
        """获取当前正在监控的学生ID列表"""
        return [sid for sid, card in self._cards.items() if card.is_monitoring]

    def get_all_student_ids(self) -> list[str]:
        """获取所有学生ID"""
        return list(self._cards.keys())

    def clear(self) -> None:
        """清空所有卡片"""
        for card in self._cards.values():
            card.setParent(None)
            card.deleteLater()
        self._cards.clear()
        self._refresh_grid()
        self._update_empty_state()

    def stop_all_monitoring(self) -> list[str]:
        """停止所有监控，返回之前被监控的学生ID列表"""
        monitored = self.get_monitored_student_ids()
        for sid in monitored:
            card = self._cards.get(sid)
            if card:
                card.stop_monitoring()
        return monitored

    def _refresh_grid(self) -> None:
        """刷新网格布局"""
        # 清除现有布局
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)

        # 按顺序重新添加卡片
        for i, card in enumerate(self._cards.values()):
            row = i // self._grid_cols
            col = i % self._grid_cols
            self._grid_layout.addWidget(card, row, col)

    def _update_empty_state(self) -> None:
        """更新空状态提示"""
        has_students = len(self._cards) > 0
        self._empty_label.setVisible(not has_students)
        self._grid_container.setVisible(has_students)

    def _on_cols_changed(self, value: int) -> None:
        """每行显示数量变化"""
        self._grid_cols = value
        self._refresh_grid()

    def _on_monitor_all(self) -> None:
        """监控所有学生"""
        for sid, card in self._cards.items():
            if not card.is_monitoring:
                self.monitor_start_requested.emit(sid)

    def _on_stop_all(self) -> None:
        """停止监控所有学生"""
        for sid in self.get_monitored_student_ids():
            self.monitor_stop_requested.emit(sid)

"""学生列表组件 - 显示连接的学生信息"""
from __future__ import annotations

import logging

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHeaderView,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..models.student import StudentInfo, StudentStatus

logger = logging.getLogger(__name__)

# 状态显示文本映射
_STATUS_TEXT: dict[StudentStatus, str] = {
    StudentStatus.ONLINE: "在线",
    StudentStatus.OFFLINE: "离线",
    StudentStatus.LOCKED: "已锁定",
    StudentStatus.MONITORED: "监控中",
}


class StudentListWidget(QWidget):
    """学生列表组件，显示所有连接的学生信息"""

    # 信号：选中的学生ID列表变化
    selection_changed = pyqtSignal(list)  # list[str]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._student_items: dict[str, QTreeWidgetItem] = {}
        self._setup_ui()

    def _setup_ui(self) -> None:
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["学生ID", "姓名", "IP地址", "状态"])
        self._tree.setRootIsDecorated(False)
        self._tree.setAlternatingRowColors(True)
        self._tree.setSelectionMode(
            QTreeWidget.SelectionMode.ExtendedSelection
        )
        self._tree.setSortingEnabled(True)

        # 设置列宽
        header = self._tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        self._tree.itemSelectionChanged.connect(self._on_selection_changed)

        layout.addWidget(self._tree)

    def add_student(self, student: StudentInfo) -> None:
        """添加学生到列表"""
        if student.student_id in self._student_items:
            self.update_student(student)
            return

        item = QTreeWidgetItem()
        item.setText(0, student.student_id)
        item.setText(1, student.name or student.student_id)
        item.setText(2, student.ip_address)
        item.setText(3, _STATUS_TEXT.get(student.status, str(student.status)))
        item.setData(0, Qt.ItemDataRole.UserRole, student.student_id)

        self._apply_status_style(item, student.status)

        self._tree.addTopLevelItem(item)
        self._student_items[student.student_id] = item

    def remove_student(self, student_id: str) -> None:
        """从列表中移除学生"""
        item = self._student_items.pop(student_id, None)
        if item:
            index = self._tree.indexOfTopLevelItem(item)
            if index >= 0:
                self._tree.takeTopLevelItem(index)

    def update_student(self, student: StudentInfo) -> None:
        """更新学生信息"""
        item = self._student_items.get(student.student_id)
        if not item:
            self.add_student(student)
            return

        item.setText(1, student.name or student.student_id)
        item.setText(2, student.ip_address)
        item.setText(3, _STATUS_TEXT.get(student.status, str(student.status)))
        self._apply_status_style(item, student.status)

    def update_student_status(self, student_id: str, status: StudentStatus) -> None:
        """更新学生状态"""
        item = self._student_items.get(student_id)
        if item:
            item.setText(3, _STATUS_TEXT.get(status, str(status)))
            self._apply_status_style(item, status)

    def get_selected_student_ids(self) -> list[str]:
        """获取当前选中的学生ID列表"""
        ids: list[str] = []
        for item in self._tree.selectedItems():
            sid = item.data(0, Qt.ItemDataRole.UserRole)
            if sid:
                ids.append(sid)
        return ids

    def get_all_online_student_ids(self) -> list[str]:
        """获取所有在线学生ID"""
        ids: list[str] = []
        for student_id, item in self._student_items.items():
            status_text = item.text(3)
            if status_text != _STATUS_TEXT.get(StudentStatus.OFFLINE, ""):
                ids.append(student_id)
        return ids

    def clear(self) -> None:
        """清空列表"""
        self._tree.clear()
        self._student_items.clear()

    def _apply_status_style(self, item: QTreeWidgetItem, status: StudentStatus) -> None:
        """根据状态应用样式"""
        if status == StudentStatus.ONLINE:
            item.setForeground(3, Qt.GlobalColor.darkGreen)
        elif status == StudentStatus.OFFLINE:
            item.setForeground(3, Qt.GlobalColor.gray)
        elif status == StudentStatus.LOCKED:
            item.setForeground(3, Qt.GlobalColor.red)
        elif status == StudentStatus.MONITORED:
            item.setForeground(3, Qt.GlobalColor.blue)

    def _on_selection_changed(self) -> None:
        """选中项变化时的处理"""
        self.selection_changed.emit(self.get_selected_student_ids())

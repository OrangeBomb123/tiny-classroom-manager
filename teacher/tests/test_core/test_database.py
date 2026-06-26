"""数据库模块单元测试"""
from __future__ import annotations

import os
import tempfile

import pytest

from classroom_teacher.core.database import Database
from classroom_teacher.models.log import LogAction, LogEntry
from classroom_teacher.models.student import StudentInfo, StudentStatus


class TestDatabase:
    """Database 测试"""

    @pytest.fixture
    def db(self) -> Database:
        """创建临时数据库"""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        database = Database(db_path)
        database.connect()
        yield database
        database.close()
        os.unlink(db_path)

    def test_connect_and_close(self) -> None:
        """测试连接和关闭"""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            db = Database(db_path)
            db.connect()
            db.close()
        finally:
            os.unlink(db_path)

    def test_save_and_get_student(self, db: Database) -> None:
        """测试保存和获取学生"""
        student = StudentInfo(
            student_id="s001",
            name="张三",
            ip_address="192.168.1.100",
            status=StudentStatus.ONLINE,
        )
        db.save_student(student)

        result = db.get_student("s001")
        assert result is not None
        assert result.student_id == "s001"
        assert result.name == "张三"
        assert result.ip_address == "192.168.1.100"
        assert result.status == StudentStatus.ONLINE

    def test_get_nonexistent_student(self, db: Database) -> None:
        """测试获取不存在的学生"""
        result = db.get_student("nonexistent")
        assert result is None

    def test_update_student(self, db: Database) -> None:
        """测试更新学生信息"""
        student = StudentInfo(student_id="s001", name="张三")
        db.save_student(student)

        updated = StudentInfo(student_id="s001", name="张三三", group_name="A组")
        db.save_student(updated)

        result = db.get_student("s001")
        assert result is not None
        assert result.name == "张三三"
        assert result.group_name == "A组"

    def test_get_all_students(self, db: Database) -> None:
        """测试获取所有学生"""
        for i in range(3):
            student = StudentInfo(student_id=f"s{i:03d}", name=f"学生{i}")
            db.save_student(student)

        all_students = db.get_all_students()
        assert len(all_students) == 3

    def test_delete_student(self, db: Database) -> None:
        """测试删除学生"""
        student = StudentInfo(student_id="s001", name="张三")
        db.save_student(student)

        result = db.delete_student("s001")
        assert result is True
        assert db.get_student("s001") is None

    def test_delete_nonexistent_student(self, db: Database) -> None:
        """测试删除不存在的学生"""
        result = db.delete_student("nonexistent")
        assert result is False

    def test_add_and_get_log(self, db: Database) -> None:
        """测试添加和获取日志"""
        entry = LogEntry(
            student_id="s001",
            action=LogAction.CONNECT,
            timestamp=1000000.0,
            detail="学生连接",
        )
        db.add_log(entry)

        logs = db.get_logs(student_id="s001")
        assert len(logs) == 1
        assert logs[0].student_id == "s001"
        assert logs[0].action == LogAction.CONNECT

    def test_get_logs_with_limit(self, db: Database) -> None:
        """测试限制日志数量"""
        for i in range(10):
            entry = LogEntry(
                student_id="s001",
                action=LogAction.CONNECT,
                timestamp=1000000.0 + i,
            )
            db.add_log(entry)

        logs = db.get_logs(limit=5)
        assert len(logs) == 5

    def test_get_all_logs(self, db: Database) -> None:
        """测试获取所有学生的日志"""
        for i in range(3):
            entry = LogEntry(
                student_id=f"s{i:03d}",
                action=LogAction.LOCK,
                timestamp=1000000.0 + i,
            )
            db.add_log(entry)

        logs = db.get_logs()
        assert len(logs) == 3

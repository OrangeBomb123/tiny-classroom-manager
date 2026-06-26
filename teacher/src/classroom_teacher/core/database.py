"""数据库操作模块"""
from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any

from ..models.log import LogAction, LogEntry
from ..models.student import StudentInfo, StudentStatus

logger = logging.getLogger(__name__)


class Database:
    """SQLite数据库操作"""

    def __init__(self, db_path: str = "classroom_teacher.db") -> None:
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> None:
        """连接数据库"""
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._create_tables()
        logger.info("数据库已连接: %s", self._db_path)

    def close(self) -> None:
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None

    def _create_tables(self) -> None:
        """创建数据库表"""
        assert self._conn is not None
        cursor = self._conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                name TEXT DEFAULT '',
                ip_address TEXT DEFAULT '',
                status TEXT DEFAULT 'offline',
                group_name TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}'
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                action TEXT NOT NULL,
                timestamp REAL NOT NULL,
                detail TEXT DEFAULT ''
            )
        """)
        self._conn.commit()

    def save_student(self, student: StudentInfo) -> None:
        """保存学生信息"""
        assert self._conn is not None
        self._conn.execute(
            """INSERT OR REPLACE INTO students (student_id, name, ip_address, status, group_name, metadata)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                student.student_id,
                student.name,
                student.ip_address,
                student.status.value,
                student.group_name,
                str(student.metadata),
            ),
        )
        self._conn.commit()

    def get_student(self, student_id: str) -> StudentInfo | None:
        """获取学生信息"""
        assert self._conn is not None
        row = self._conn.execute(
            "SELECT * FROM students WHERE student_id = ?", (student_id,)
        ).fetchone()
        if row is None:
            return None
        return StudentInfo(
            student_id=row["student_id"],
            name=row["name"],
            ip_address=row["ip_address"],
            status=StudentStatus(row["status"]),
            group_name=row["group_name"],
        )

    def get_all_students(self) -> list[StudentInfo]:
        """获取所有学生"""
        assert self._conn is not None
        rows = self._conn.execute("SELECT * FROM students").fetchall()
        return [
            StudentInfo(
                student_id=row["student_id"],
                name=row["name"],
                ip_address=row["ip_address"],
                status=StudentStatus(row["status"]),
                group_name=row["group_name"],
            )
            for row in rows
        ]

    def delete_student(self, student_id: str) -> bool:
        """删除学生"""
        assert self._conn is not None
        cursor = self._conn.execute(
            "DELETE FROM students WHERE student_id = ?", (student_id,)
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def add_log(self, entry: LogEntry) -> None:
        """添加日志"""
        assert self._conn is not None
        self._conn.execute(
            """INSERT INTO logs (student_id, action, timestamp, detail)
               VALUES (?, ?, ?, ?)""",
            (entry.student_id, entry.action.value, entry.timestamp, entry.detail),
        )
        self._conn.commit()

    def get_logs(
        self, student_id: str | None = None, limit: int = 100
    ) -> list[LogEntry]:
        """获取日志"""
        assert self._conn is not None
        if student_id:
            rows = self._conn.execute(
                "SELECT * FROM logs WHERE student_id = ? ORDER BY timestamp DESC LIMIT ?",
                (student_id, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM logs ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            LogEntry(
                student_id=row["student_id"],
                action=LogAction(row["action"]),
                timestamp=row["timestamp"],
                detail=row["detail"],
            )
            for row in rows
        ]

"""学生模型单元测试"""
from __future__ import annotations

from classroom_teacher.models.student import StudentInfo, StudentStatus


class TestStudentInfo:
    """StudentInfo 测试"""

    def test_create_default(self) -> None:
        """测试默认创建"""
        student = StudentInfo(student_id="s001")
        assert student.student_id == "s001"
        assert student.name == ""
        assert student.ip_address == ""
        assert student.status == StudentStatus.ONLINE
        assert student.group_name == ""

    def test_create_with_all_fields(self) -> None:
        """测试带所有字段创建"""
        student = StudentInfo(
            student_id="s001",
            name="张三",
            ip_address="192.168.1.100",
            status=StudentStatus.LOCKED,
            group_name="A组",
            metadata={"seat": "3-5"},
        )
        assert student.name == "张三"
        assert student.status == StudentStatus.LOCKED
        assert student.metadata["seat"] == "3-5"

    def test_status_enum(self) -> None:
        """测试状态枚举值"""
        assert StudentStatus.ONLINE == "online"
        assert StudentStatus.OFFLINE == "offline"
        assert StudentStatus.LOCKED == "locked"
        assert StudentStatus.MONITORED == "monitored"


class TestStudentStatus:
    """StudentStatus 枚举测试"""

    def test_all_values(self) -> None:
        """测试所有枚举值"""
        assert set(StudentStatus._member_map_.keys()) == {
            "ONLINE",
            "OFFLINE",
            "LOCKED",
            "MONITORED",
        }

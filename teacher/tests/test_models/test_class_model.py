"""班级模型单元测试"""
from __future__ import annotations

from classroom_teacher.models.class_model import ClassModel
from classroom_teacher.models.student import StudentInfo


class TestClassModel:
    """ClassModel 测试"""

    def test_create_default(self) -> None:
        """测试默认创建"""
        cls = ClassModel(class_id="c001")
        assert cls.class_id == "c001"
        assert cls.name == ""
        assert cls.students == []

    def test_create_with_students(self) -> None:
        """测试带学生列表创建"""
        students = [
            StudentInfo(student_id="s001", name="张三"),
            StudentInfo(student_id="s002", name="李四"),
        ]
        cls = ClassModel(class_id="c001", name="1班", students=students)
        assert cls.name == "1班"
        assert len(cls.students) == 2
        assert cls.students[0].name == "张三"

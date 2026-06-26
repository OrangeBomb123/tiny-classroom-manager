"""班级数据模型"""
from __future__ import annotations

from pydantic import BaseModel

from .student import StudentInfo


class ClassModel(BaseModel):
    """班级模型"""
    class_id: str
    name: str = ""
    students: list[StudentInfo] = []

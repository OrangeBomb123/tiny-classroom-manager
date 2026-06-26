"""学生数据模型"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from pydantic import BaseModel


class StudentStatus(str, Enum):
    """学生在线状态"""
    ONLINE = "online"
    OFFLINE = "offline"
    LOCKED = "locked"
    MONITORED = "monitored"


class StudentInfo(BaseModel):
    """学生信息模型"""
    student_id: str
    name: str = ""
    ip_address: str = ""
    status: StudentStatus = StudentStatus.ONLINE
    group_name: str = ""
    metadata: dict[str, Any] = {}

    model_config = {"arbitrary_types_allowed": True}

"""文件接收模块"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 64  # 64KB


@dataclass
class FileReceiveTask:
    """文件接收任务"""
    file_name: str
    file_size: int
    save_dir: str
    transferred: int = 0
    _file_handle: object = None

    @property
    def save_path(self) -> str:
        return os.path.join(self.save_dir, self.file_name)

    @property
    def progress(self) -> float:
        if self.file_size == 0:
            return 1.0
        return self.transferred / self.file_size


class FileReceiver:
    """文件接收器"""

    def __init__(self, save_dir: str = "received_files") -> None:
        self._save_dir = save_dir
        self._tasks: dict[str, FileReceiveTask] = {}
        os.makedirs(save_dir, exist_ok=True)

    def create_task(self, file_name: str, file_size: int) -> FileReceiveTask:
        """创建文件接收任务"""
        task = FileReceiveTask(
            file_name=file_name,
            file_size=file_size,
            save_dir=self._save_dir,
        )
        self._tasks[file_name] = task
        return task

    def write_chunk(self, task: FileReceiveTask, data: bytes) -> None:
        """写入文件分片"""
        with open(task.save_path, "ab") as f:
            f.write(data)
        task.transferred += len(data)

    def is_complete(self, task: FileReceiveTask) -> bool:
        """检查是否接收完成"""
        return task.transferred >= task.file_size

    def remove_task(self, file_name: str) -> None:
        """移除接收任务"""
        self._tasks.pop(file_name, None)

    def get_task(self, file_name: str) -> FileReceiveTask | None:
        """获取接收任务"""
        return self._tasks.get(file_name)

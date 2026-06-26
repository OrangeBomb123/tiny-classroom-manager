"""文件传输模块"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 64  # 64KB


@dataclass
class FileTransferTask:
    """文件传输任务"""
    file_path: str
    file_name: str
    file_size: int
    chunk_index: int = 0
    total_chunks: int = 0
    transferred: int = 0

    def __post_init__(self) -> None:
        if self.total_chunks == 0:
            self.total_chunks = (self.file_size + CHUNK_SIZE - 1) // CHUNK_SIZE


class FileTransferManager:
    """文件传输管理器"""

    def __init__(self, chunk_size: int = CHUNK_SIZE) -> None:
        self._chunk_size = chunk_size
        self._tasks: dict[str, FileTransferTask] = {}

    def create_task(self, file_path: str) -> FileTransferTask:
        """创建文件传输任务"""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)
        task = FileTransferTask(
            file_path=file_path,
            file_name=file_name,
            file_size=file_size,
        )
        self._tasks[file_name] = task
        return task

    def read_chunk(self, task: FileTransferTask) -> bytes | None:
        """读取文件的一个分片"""
        offset = task.chunk_index * self._chunk_size
        if offset >= task.file_size:
            return None
        with open(task.file_path, "rb") as f:
            f.seek(offset)
            chunk = f.read(self._chunk_size)
        task.chunk_index += 1
        task.transferred += len(chunk)
        return chunk

    def get_progress(self, task: FileTransferTask) -> float:
        """获取传输进度 (0.0 ~ 1.0)"""
        if task.file_size == 0:
            return 1.0
        return task.transferred / task.file_size

    def remove_task(self, file_name: str) -> None:
        """移除传输任务"""
        self._tasks.pop(file_name, None)

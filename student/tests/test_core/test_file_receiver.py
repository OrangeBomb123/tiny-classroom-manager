"""文件接收模块单元测试"""
from __future__ import annotations

import os
import tempfile

import pytest

from classroom_student.core.file_receiver import FileReceiveTask, FileReceiver


class TestFileReceiveTask:
    """FileReceiveTask 测试"""

    def test_save_path(self) -> None:
        """测试保存路径"""
        task = FileReceiveTask(
            file_name="test.txt",
            file_size=100,
            save_dir="/tmp/files",
        )
        assert task.save_path == os.path.join("/tmp/files", "test.txt")

    def test_progress_zero(self) -> None:
        """测试初始进度为0"""
        task = FileReceiveTask(
            file_name="test.txt",
            file_size=100,
            save_dir="/tmp",
        )
        assert task.progress == 0.0

    def test_progress_complete(self) -> None:
        """测试完成进度为1.0"""
        task = FileReceiveTask(
            file_name="test.txt",
            file_size=100,
            save_dir="/tmp",
            transferred=100,
        )
        assert task.progress == 1.0

    def test_progress_empty_file(self) -> None:
        """测试空文件进度为1.0"""
        task = FileReceiveTask(
            file_name="empty.txt",
            file_size=0,
            save_dir="/tmp",
        )
        assert task.progress == 1.0


class TestFileReceiver:
    """FileReceiver 测试"""

    @pytest.fixture
    def receiver(self) -> FileReceiver:
        """创建文件接收器"""
        with tempfile.TemporaryDirectory() as tmpdir:
            receiver = FileReceiver(save_dir=tmpdir)
            yield receiver

    def test_create_task(self, receiver: FileReceiver) -> None:
        """测试创建接收任务"""
        task = receiver.create_task("test.txt", 1024)
        assert task.file_name == "test.txt"
        assert task.file_size == 1024
        assert task.transferred == 0

    def test_write_chunk(self, receiver: FileReceiver) -> None:
        """测试写入分片"""
        task = receiver.create_task("test.txt", 10)
        receiver.write_chunk(task, b"hello")
        assert task.transferred == 5

        receiver.write_chunk(task, b"world")
        assert task.transferred == 10

    def test_is_complete(self, receiver: FileReceiver) -> None:
        """测试完成判断"""
        task = receiver.create_task("test.txt", 5)
        assert receiver.is_complete(task) is False

        receiver.write_chunk(task, b"hello")
        assert receiver.is_complete(task) is True

    def test_get_task(self, receiver: FileReceiver) -> None:
        """测试获取任务"""
        receiver.create_task("test.txt", 1024)
        task = receiver.get_task("test.txt")
        assert task is not None
        assert task.file_name == "test.txt"

    def test_get_nonexistent_task(self, receiver: FileReceiver) -> None:
        """测试获取不存在的任务"""
        task = receiver.get_task("nonexistent.txt")
        assert task is None

    def test_remove_task(self, receiver: FileReceiver) -> None:
        """测试移除任务"""
        receiver.create_task("test.txt", 1024)
        receiver.remove_task("test.txt")
        assert receiver.get_task("test.txt") is None

    def test_write_chunk_creates_file(self, receiver: FileReceiver) -> None:
        """测试写入分片会创建文件"""
        task = receiver.create_task("output.txt", 5)
        receiver.write_chunk(task, b"hello")
        assert os.path.isfile(task.save_path)

        with open(task.save_path, "rb") as f:
            assert f.read() == b"hello"

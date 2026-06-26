"""屏幕捕获模块"""
from __future__ import annotations

import io
import logging

import mss
from PIL import Image

logger = logging.getLogger(__name__)


class ScreenCapture:
    """屏幕捕获器"""

    def __init__(self, quality: int = 70, monitor_index: int = 0) -> None:
        self._quality = quality
        self._monitor_index = monitor_index
        self._sct = mss.mss()

    def capture_frame(self) -> bytes:
        """捕获屏幕帧并压缩为JPEG"""
        monitor = self._sct.monitors[self._monitor_index]
        screenshot = self._sct.grab(monitor)
        img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=self._quality)
        return buffer.getvalue()

    def set_quality(self, quality: int) -> None:
        """设置JPEG压缩质量"""
        self._quality = quality

    def set_monitor(self, index: int) -> None:
        """设置显示器索引"""
        self._monitor_index = index

    def close(self) -> None:
        """关闭屏幕捕获器"""
        self._sct.close()

    @property
    def monitor_count(self) -> int:
        """获取显示器数量"""
        return len(self._sct.monitors) - 1  # monitors[0] 是所有显示器的合集

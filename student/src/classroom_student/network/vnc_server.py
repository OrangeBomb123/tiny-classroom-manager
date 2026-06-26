"""基于WebSocket的远程控制服务（学生端）

当教师端发起远程控制时，学生端启动此服务：
1. 通过已有的屏幕捕获模块持续发送屏幕帧
2. 接收并执行教师端发来的鼠标/键盘事件
3. 使用Windows API注入输入事件，无需安装额外VNC服务
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import sys

from ..core.screen_capture import ScreenCapture

logger = logging.getLogger(__name__)

# Windows API 常量
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_ABSOLUTE = 0x8000

KEYEVENTF_KEYUP = 0x0002

# 虚拟按键映射表：常见按键名称 -> Windows VK 码
_VK_MAP: dict[str, int] = {
    "backspace": 0x08,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "shift": 0x10,
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "pause": 0x13,
    "capslock": 0x14,
    "esc": 0x1B,
    "escape": 0x1B,
    "space": 0x20,
    "pageup": 0x21,
    "page_up": 0x21,
    "pagedown": 0x22,
    "page_down": 0x22,
    "end": 0x23,
    "home": 0x24,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "insert": 0x2D,
    "delete": 0x2E,
    "f1": 0x70,
    "f2": 0x71,
    "f3": 0x72,
    "f4": 0x73,
    "f5": 0x74,
    "f6": 0x75,
    "f7": 0x76,
    "f8": 0x77,
    "f9": 0x78,
    "f10": 0x79,
    "f11": 0x7A,
    "f12": 0x7B,
    "numlock": 0x90,
    "scrolllock": 0x91,
    "win": 0x5B,
    "meta": 0x5B,
    "contextmenu": 0x5D,
    "printscreen": 0x2C,
}


def _get_vk(key: str) -> int:
    """将按键名称转换为Windows虚拟按键码"""
    key_lower = key.lower()

    # 优先查映射表
    if key_lower in _VK_MAP:
        return _VK_MAP[key_lower]

    # 单字符：直接用ASCII码
    if len(key) == 1:
        return ord(key.upper())

    # 数字键
    if key_lower in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9"):
        return ord(key)

    logger.warning("未知的按键: %s", key)
    return 0


class VNCServer:
    """基于WebSocket的远程控制服务（学生端）

    接收教师端发来的鼠标/键盘事件并使用Windows API注入本地输入。
    屏幕帧的发送由 ScreenCapture + main_window 中的定时器负责。
    """

    def __init__(self, screen_capture: ScreenCapture | None = None) -> None:
        self._screen_capture = screen_capture
        self._running = False
        self._screen_width = 0
        self._screen_height = 0

        if sys.platform == "win32":
            self._user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        else:
            self._user32 = None
            logger.warning("远程控制目前仅支持Windows平台")

    def start(self) -> None:
        """启动远程控制服务"""
        if self._running:
            return

        if self._user32 is None:
            logger.error("无法启动远程控制：不支持当前平台")
            return

        # 获取屏幕分辨率
        self._screen_width = self._user32.GetSystemMetrics(0)  # SM_CXSCREEN
        self._screen_height = self._user32.GetSystemMetrics(1)  # SM_CYSCREEN

        if self._screen_width <= 0 or self._screen_height <= 0:
            logger.error("获取屏幕分辨率失败")
            return

        self._running = True
        logger.info(
            "远程控制服务已启动，屏幕分辨率: %dx%d",
            self._screen_width,
            self._screen_height,
        )

    def stop(self) -> None:
        """停止远程控制服务"""
        if not self._running:
            return
        self._running = False
        logger.info("远程控制服务已停止")

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def screen_capture(self) -> ScreenCapture | None:
        return self._screen_capture

    @screen_capture.setter
    def screen_capture(self, value: ScreenCapture | None) -> None:
        self._screen_capture = value

    def handle_event(self, event_data: dict) -> None:
        """处理来自教师端的远程控制事件"""
        if not self._running:
            return

        event_type = event_data.get("event_type")
        if event_type == "mouse_move":
            self._handle_mouse_move(event_data)
        elif event_type == "mouse_click":
            self._handle_mouse_click(event_data)
        elif event_type == "mouse_double_click":
            self._handle_mouse_double_click(event_data)
        elif event_type == "key_press":
            self._handle_key_press(event_data)
        elif event_type == "key_release":
            self._handle_key_release(event_data)
        else:
            logger.warning("未知的远程控制事件类型: %s", event_type)

    # ---- 坐标映射 ----

    def _map_coordinates(self, x: int, y: int, src_width: int, src_height: int) -> tuple[int, int]:
        """将教师端屏幕坐标映射到学生端屏幕坐标

        教师端发送的坐标基于教师看到的监控画面尺寸，
        需要按比例转换到学生端实际屏幕坐标。
        """
        if src_width <= 0 or src_height <= 0:
            return x, y

        mapped_x = int(x * self._screen_width / src_width)
        mapped_y = int(y * self._screen_height / src_height)

        # 限制在屏幕范围内
        mapped_x = max(0, min(mapped_x, self._screen_width - 1))
        mapped_y = max(0, min(mapped_y, self._screen_height - 1))

        return mapped_x, mapped_y

    def _to_absolute_coordinates(self, x: int, y: int) -> tuple[int, int]:
        """将像素坐标转换为mouse_event所需的绝对坐标 (0-65535)"""
        abs_x = int(x * 65535 / max(self._screen_width, 1))
        abs_y = int(y * 65535 / max(self._screen_height, 1))
        return abs_x, abs_y

    # ---- 鼠标事件 ----

    def _handle_mouse_move(self, data: dict) -> None:
        """处理鼠标移动事件"""
        x = data.get("x", 0)
        y = data.get("y", 0)
        src_w = data.get("width", self._screen_width)
        src_h = data.get("height", self._screen_height)

        mapped_x, mapped_y = self._map_coordinates(x, y, src_w, src_h)
        abs_x, abs_y = self._to_absolute_coordinates(mapped_x, mapped_y)

        self._user32.SetCursorPos(mapped_x, mapped_y)
        self._user32.mouse_event(
            MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE,
            abs_x,
            abs_y,
            0,
            0,
        )

    def _handle_mouse_click(self, data: dict) -> None:
        """处理鼠标单击事件"""
        x = data.get("x", 0)
        y = data.get("y", 0)
        button = data.get("button", "left")
        src_w = data.get("width", self._screen_width)
        src_h = data.get("height", self._screen_height)

        mapped_x, mapped_y = self._map_coordinates(x, y, src_w, src_h)
        abs_x, abs_y = self._to_absolute_coordinates(mapped_x, mapped_y)

        # 先移动到目标位置
        self._user32.SetCursorPos(mapped_x, mapped_y)
        self._user32.mouse_event(
            MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE,
            abs_x,
            abs_y,
            0,
            0,
        )

        # 根据按键类型执行点击
        down_flag, up_flag = self._get_mouse_flags(button)
        if down_flag and up_flag:
            self._user32.mouse_event(down_flag, 0, 0, 0, 0)
            self._user32.mouse_event(up_flag, 0, 0, 0, 0)

    def _handle_mouse_double_click(self, data: dict) -> None:
        """处理鼠标双击事件"""
        x = data.get("x", 0)
        y = data.get("y", 0)
        button = data.get("button", "left")
        src_w = data.get("width", self._screen_width)
        src_h = data.get("height", self._screen_height)

        mapped_x, mapped_y = self._map_coordinates(x, y, src_w, src_h)
        abs_x, abs_y = self._to_absolute_coordinates(mapped_x, mapped_y)

        # 先移动到目标位置
        self._user32.SetCursorPos(mapped_x, mapped_y)
        self._user32.mouse_event(
            MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE,
            abs_x,
            abs_y,
            0,
            0,
        )

        # 双击 = 两次单击
        down_flag, up_flag = self._get_mouse_flags(button)
        if down_flag and up_flag:
            self._user32.mouse_event(down_flag, 0, 0, 0, 0)
            self._user32.mouse_event(up_flag, 0, 0, 0, 0)
            self._user32.mouse_event(down_flag, 0, 0, 0, 0)
            self._user32.mouse_event(up_flag, 0, 0, 0, 0)

    @staticmethod
    def _get_mouse_flags(button: str) -> tuple[int, int]:
        """获取鼠标按键对应的down/up标志"""
        if button == "left":
            return MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP
        elif button == "right":
            return MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP
        elif button == "middle":
            return MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP
        return 0, 0

    # ---- 键盘事件 ----

    def _handle_key_press(self, data: dict) -> None:
        """处理按键按下事件"""
        key = data.get("key", "")
        if not key:
            return
        vk = _get_vk(key)
        if vk:
            self._user32.keybd_event(vk, 0, 0, 0)

    def _handle_key_release(self, data: dict) -> None:
        """处理按键释放事件"""
        key = data.get("key", "")
        if not key:
            return
        vk = _get_vk(key)
        if vk:
            self._user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)

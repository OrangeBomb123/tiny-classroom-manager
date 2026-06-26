"""VNCServer单元测试"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from classroom_student.network.vnc_server import (
    KEYEVENTF_KEYUP,
    MOUSEEVENTF_ABSOLUTE,
    MOUSEEVENTF_LEFTDOWN,
    MOUSEEVENTF_LEFTUP,
    MOUSEEVENTF_MIDDLEDOWN,
    MOUSEEVENTF_MIDDLEUP,
    MOUSEEVENTF_MOVE,
    MOUSEEVENTF_RIGHTDOWN,
    MOUSEEVENTF_RIGHTUP,
    VNCServer,
    _get_vk,
)


@pytest.fixture
def mock_user32() -> MagicMock:
    """创建模拟的user32模块"""
    user32 = MagicMock()
    user32.GetSystemMetrics.side_effect = [1920, 1080]  # SM_CXSCREEN, SM_CYSCREEN
    return user32


@pytest.fixture
def vnc_server(mock_user32: MagicMock) -> VNCServer:
    """创建使用模拟user32的VNCServer实例"""
    with patch("classroom_student.network.vnc_server.ctypes") as mock_ctypes:
        mock_ctypes.windll.user32 = mock_user32
        # 需要模拟 sys.platform 为 win32
        with patch("classroom_student.network.vnc_server.sys") as mock_sys:
            mock_sys.platform = "win32"
            server = VNCServer()
    # 手动设置 _user32 以便测试
    server._user32 = mock_user32
    return server


@pytest.fixture
def running_vnc_server(vnc_server: VNCServer, mock_user32: MagicMock) -> VNCServer:
    """创建已启动的VNCServer实例"""
    vnc_server.start()
    return vnc_server


class TestVNCServerInit:
    """VNCServer 初始化测试"""

    def test_init_default(self) -> None:
        """测试默认初始化"""
        with patch("classroom_student.network.vnc_server.sys") as mock_sys:
            mock_sys.platform = "win32"
            with patch("classroom_student.network.vnc_server.ctypes") as mock_ctypes:
                mock_ctypes.windll.user32 = MagicMock()
                server = VNCServer()
        assert server.is_running is False
        assert server.screen_capture is None
        assert server._screen_width == 0
        assert server._screen_height == 0

    def test_init_with_screen_capture(self) -> None:
        """测试带ScreenCapture初始化"""
        mock_capture = MagicMock()
        with patch("classroom_student.network.vnc_server.sys") as mock_sys:
            mock_sys.platform = "win32"
            with patch("classroom_student.network.vnc_server.ctypes") as mock_ctypes:
                mock_ctypes.windll.user32 = MagicMock()
                server = VNCServer(screen_capture=mock_capture)
        assert server.screen_capture is mock_capture

    def test_init_non_windows(self) -> None:
        """测试非Windows平台初始化"""
        with patch("classroom_student.network.vnc_server.sys") as mock_sys:
            mock_sys.platform = "linux"
            server = VNCServer()
        assert server._user32 is None
        assert server.is_running is False

    def test_screen_capture_setter(self) -> None:
        """测试screen_capture属性设置"""
        server = VNCServer.__new__(VNCServer)
        server._screen_capture = None
        server._running = False
        server._screen_width = 0
        server._screen_height = 0
        server._user32 = None

        mock_capture = MagicMock()
        server.screen_capture = mock_capture
        assert server.screen_capture is mock_capture

        server.screen_capture = None
        assert server.screen_capture is None


class TestVNCServerLifecycle:
    """VNCServer 启动/停止生命周期测试"""

    def test_start(self, vnc_server: VNCServer, mock_user32: MagicMock) -> None:
        """测试启动VNCServer"""
        mock_user32.GetSystemMetrics.side_effect = [1920, 1080]

        vnc_server.start()

        assert vnc_server.is_running is True
        assert vnc_server._screen_width == 1920
        assert vnc_server._screen_height == 1080
        mock_user32.GetSystemMetrics.assert_any_call(0)
        mock_user32.GetSystemMetrics.assert_any_call(1)

    def test_start_already_running(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试重复启动"""
        call_count_before = mock_user32.GetSystemMetrics.call_count
        running_vnc_server.start()
        # 不应再次调用GetSystemMetrics
        assert mock_user32.GetSystemMetrics.call_count == call_count_before

    def test_start_no_user32(self) -> None:
        """测试在无user32时启动"""
        server = VNCServer.__new__(VNCServer)
        server._screen_capture = None
        server._running = False
        server._screen_width = 0
        server._screen_height = 0
        server._user32 = None

        server.start()
        assert server.is_running is False

    def test_start_invalid_screen_resolution(
        self, vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试获取屏幕分辨率失败时无法启动"""
        mock_user32.GetSystemMetrics.side_effect = [0, 0]

        vnc_server.start()
        assert vnc_server.is_running is False

    def test_start_negative_screen_resolution(
        self, vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试屏幕分辨率为负值时无法启动"""
        mock_user32.GetSystemMetrics.side_effect = [-1, 1080]

        vnc_server.start()
        assert vnc_server.is_running is False

    def test_stop(self, running_vnc_server: VNCServer) -> None:
        """测试停止VNCServer"""
        running_vnc_server.stop()
        assert running_vnc_server.is_running is False

    def test_stop_not_running(self, vnc_server: VNCServer) -> None:
        """测试停止未启动的VNCServer"""
        vnc_server.stop()  # 不应抛出异常
        assert vnc_server.is_running is False


class TestVNCServerMouseMove:
    """VNCServer 鼠标移动事件测试"""

    def test_handle_mouse_move(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理鼠标移动事件"""
        event_data = {
            "event_type": "mouse_move",
            "x": 960,
            "y": 540,
            "width": 1920,
            "height": 1080,
        }

        running_vnc_server.handle_event(event_data)

        mock_user32.SetCursorPos.assert_called_once()
        mock_user32.mouse_event.assert_called_once()
        # 验证SetCursorPos的参数（映射后的坐标）
        call_args = mock_user32.SetCursorPos.call_args[0]
        assert call_args[0] == 960
        assert call_args[1] == 540

    def test_handle_mouse_move_with_coordinate_mapping(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试鼠标移动时的坐标映射（教师端分辨率与学生端不同）"""
        # 学生端屏幕 1920x1080，教师端发送 960x540 的坐标
        # 教师端监控画面尺寸为 800x600
        event_data = {
            "event_type": "mouse_move",
            "x": 400,
            "y": 300,
            "width": 800,
            "height": 600,
        }

        running_vnc_server.handle_event(event_data)

        # 映射: 400 * 1920 / 800 = 960, 300 * 1080 / 600 = 540
        call_args = mock_user32.SetCursorPos.call_args[0]
        assert call_args[0] == 960
        assert call_args[1] == 540

    def test_handle_mouse_move_default_coords(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试鼠标移动事件缺少坐标时使用默认值0"""
        event_data = {"event_type": "mouse_move"}

        running_vnc_server.handle_event(event_data)

        mock_user32.SetCursorPos.assert_called_once()


class TestVNCServerMouseClick:
    """VNCServer 鼠标点击事件测试"""

    def test_handle_mouse_click_left(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理鼠标左键点击事件"""
        event_data = {
            "event_type": "mouse_click",
            "x": 100,
            "y": 200,
            "button": "left",
            "width": 1920,
            "height": 1080,
        }

        running_vnc_server.handle_event(event_data)

        # SetCursorPos + mouse_event(move) + mouse_event(down) + mouse_event(up)
        assert mock_user32.SetCursorPos.call_count == 1
        assert mock_user32.mouse_event.call_count == 3

        # 验证down和up事件
        down_call = mock_user32.mouse_event.call_args_list[1]
        up_call = mock_user32.mouse_event.call_args_list[2]
        assert down_call[0][0] == MOUSEEVENTF_LEFTDOWN
        assert up_call[0][0] == MOUSEEVENTF_LEFTUP

    def test_handle_mouse_click_right(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理鼠标右键点击事件"""
        event_data = {
            "event_type": "mouse_click",
            "x": 100,
            "y": 200,
            "button": "right",
            "width": 1920,
            "height": 1080,
        }

        running_vnc_server.handle_event(event_data)

        down_call = mock_user32.mouse_event.call_args_list[1]
        up_call = mock_user32.mouse_event.call_args_list[2]
        assert down_call[0][0] == MOUSEEVENTF_RIGHTDOWN
        assert up_call[0][0] == MOUSEEVENTF_RIGHTUP

    def test_handle_mouse_click_middle(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理鼠标中键点击事件"""
        event_data = {
            "event_type": "mouse_click",
            "x": 100,
            "y": 200,
            "button": "middle",
            "width": 1920,
            "height": 1080,
        }

        running_vnc_server.handle_event(event_data)

        down_call = mock_user32.mouse_event.call_args_list[1]
        up_call = mock_user32.mouse_event.call_args_list[2]
        assert down_call[0][0] == MOUSEEVENTF_MIDDLEDOWN
        assert up_call[0][0] == MOUSEEVENTF_MIDDLEUP

    def test_handle_mouse_click_unknown_button(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理未知鼠标按键点击事件"""
        event_data = {
            "event_type": "mouse_click",
            "x": 100,
            "y": 200,
            "button": "unknown",
            "width": 1920,
            "height": 1080,
        }

        running_vnc_server.handle_event(event_data)

        # 未知按钮时 _get_mouse_flags 返回 (0, 0)，不执行 down/up
        # 只有 mouse_event(move)
        assert mock_user32.mouse_event.call_count == 1

    def test_handle_mouse_double_click(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理鼠标双击事件"""
        event_data = {
            "event_type": "mouse_double_click",
            "x": 100,
            "y": 200,
            "button": "left",
            "width": 1920,
            "height": 1080,
        }

        running_vnc_server.handle_event(event_data)

        # SetCursorPos + mouse_event(move) + down/up + down/up
        assert mock_user32.SetCursorPos.call_count == 1
        assert mock_user32.mouse_event.call_count == 5


class TestVNCServerKeyPress:
    """VNCServer 键盘事件测试"""

    def test_handle_key_press(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理按键按下事件"""
        event_data = {"event_type": "key_press", "key": "A"}

        running_vnc_server.handle_event(event_data)

        mock_user32.keybd_event.assert_called_once_with(ord("A"), 0, 0, 0)

    def test_handle_key_press_special_key(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理特殊按键按下事件"""
        event_data = {"event_type": "key_press", "key": "enter"}

        running_vnc_server.handle_event(event_data)

        # VK_RETURN = 0x0D
        mock_user32.keybd_event.assert_called_once_with(0x0D, 0, 0, 0)

    def test_handle_key_release(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试处理按键释放事件"""
        event_data = {"event_type": "key_release", "key": "B"}

        running_vnc_server.handle_event(event_data)

        mock_user32.keybd_event.assert_called_once_with(
            ord("B"), 0, KEYEVENTF_KEYUP, 0
        )

    def test_handle_key_press_empty_key(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试空按键不触发事件"""
        event_data = {"event_type": "key_press", "key": ""}

        running_vnc_server.handle_event(event_data)

        mock_user32.keybd_event.assert_not_called()

    def test_handle_key_press_missing_key(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试缺少key字段时不触发事件"""
        event_data = {"event_type": "key_press"}

        running_vnc_server.handle_event(event_data)

        mock_user32.keybd_event.assert_not_called()

    def test_handle_key_press_unknown_key(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试未知按键不触发事件"""
        event_data = {"event_type": "key_press", "key": "unknown_special_key"}

        running_vnc_server.handle_event(event_data)

        # _get_vk returns 0 for unknown keys, and keybd_event is not called for vk=0
        mock_user32.keybd_event.assert_not_called()


class TestVNCServerIgnoreEvents:
    """VNCServer 事件忽略测试"""

    def test_event_ignored_when_not_running(
        self, vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试服务器未运行时忽略所有事件"""
        assert vnc_server.is_running is False

        event_data = {"event_type": "mouse_move", "x": 100, "y": 200}
        vnc_server.handle_event(event_data)

        mock_user32.SetCursorPos.assert_not_called()
        mock_user32.mouse_event.assert_not_called()
        mock_user32.keybd_event.assert_not_called()

    def test_unknown_event_type(
        self, running_vnc_server: VNCServer, mock_user32: MagicMock
    ) -> None:
        """测试未知事件类型"""
        event_data = {"event_type": "unknown_event"}

        running_vnc_server.handle_event(event_data)

        mock_user32.SetCursorPos.assert_not_called()
        mock_user32.mouse_event.assert_not_called()
        mock_user32.keybd_event.assert_not_called()


class TestVNCServerCoordinateMapping:
    """VNCServer 坐标映射测试"""

    def test_map_coordinates_same_resolution(
        self, running_vnc_server: VNCServer
    ) -> None:
        """测试相同分辨率下坐标映射不变"""
        # 屏幕 1920x1080, 源分辨率 1920x1080
        x, y = running_vnc_server._map_coordinates(960, 540, 1920, 1080)
        assert x == 960
        assert y == 540

    def test_map_coordinates_different_resolution(
        self, running_vnc_server: VNCServer
    ) -> None:
        """测试不同分辨率下坐标映射"""
        # 屏幕 1920x1080, 源分辨率 800x600
        # 400 -> 400 * 1920 / 800 = 960
        # 300 -> 300 * 1080 / 600 = 540
        x, y = running_vnc_server._map_coordinates(400, 300, 800, 600)
        assert x == 960
        assert y == 540

    def test_map_coordinates_clamp_to_screen(
        self, running_vnc_server: VNCServer
    ) -> None:
        """测试坐标映射限制在屏幕范围内"""
        # 超出屏幕的坐标应被限制
        x, y = running_vnc_server._map_coordinates(2000, 1200, 1920, 1080)
        assert x == 1919  # screen_width - 1
        assert y == 1079  # screen_height - 1

    def test_map_coordinates_zero_source(
        self, running_vnc_server: VNCServer
    ) -> None:
        """测试源分辨率为0时返回原始坐标"""
        x, y = running_vnc_server._map_coordinates(100, 200, 0, 0)
        assert x == 100
        assert y == 200

    def test_map_coordinates_negative_source(
        self, running_vnc_server: VNCServer
    ) -> None:
        """测试源分辨率为负值时返回原始坐标"""
        x, y = running_vnc_server._map_coordinates(100, 200, -10, -10)
        assert x == 100
        assert y == 200

    def test_to_absolute_coordinates(
        self, running_vnc_server: VNCServer
    ) -> None:
        """测试像素坐标转绝对坐标"""
        abs_x, abs_y = running_vnc_server._to_absolute_coordinates(960, 540)
        # 960 * 65535 / 1920 ≈ 32767, 540 * 65535 / 1080 ≈ 32767
        assert abs_x == int(960 * 65535 / 1920)
        assert abs_y == int(540 * 65535 / 1080)

    def test_to_absolute_coordinates_zero(
        self, running_vnc_server: VNCServer
    ) -> None:
        """测试零坐标转绝对坐标"""
        abs_x, abs_y = running_vnc_server._to_absolute_coordinates(0, 0)
        assert abs_x == 0
        assert abs_y == 0


class TestGetVk:
    """_get_vk 按键码映射测试"""

    def test_single_char(self) -> None:
        """测试单字符按键映射"""
        assert _get_vk("A") == ord("A")
        assert _get_vk("z") == ord("Z")

    def test_special_keys(self) -> None:
        """测试特殊按键映射"""
        assert _get_vk("enter") == 0x0D
        assert _get_vk("return") == 0x0D
        assert _get_vk("space") == 0x20
        assert _get_vk("esc") == 0x1B
        assert _get_vk("escape") == 0x1B
        assert _get_vk("tab") == 0x09
        assert _get_vk("backspace") == 0x08

    def test_modifier_keys(self) -> None:
        """测试修饰键映射"""
        assert _get_vk("shift") == 0x10
        assert _get_vk("ctrl") == 0x11
        assert _get_vk("control") == 0x11
        assert _get_vk("alt") == 0x12

    def test_function_keys(self) -> None:
        """测试功能键映射"""
        assert _get_vk("f1") == 0x70
        assert _get_vk("f12") == 0x7B

    def test_arrow_keys(self) -> None:
        """测试方向键映射"""
        assert _get_vk("left") == 0x25
        assert _get_vk("up") == 0x26
        assert _get_vk("right") == 0x27
        assert _get_vk("down") == 0x28

    def test_unknown_key(self) -> None:
        """测试未知按键返回0"""
        assert _get_vk("unknown_key") == 0

    def test_case_insensitive(self) -> None:
        """测试按键名称不区分大小写"""
        assert _get_vk("Enter") == 0x0D
        assert _get_vk("ENTER") == 0x0D
        assert _get_vk("Space") == 0x20


class TestGetMouseFlags:
    """_get_mouse_flags 测试"""

    def test_left_button(self) -> None:
        """测试左键标志"""
        down, up = VNCServer._get_mouse_flags("left")
        assert down == MOUSEEVENTF_LEFTDOWN
        assert up == MOUSEEVENTF_LEFTUP

    def test_right_button(self) -> None:
        """测试右键标志"""
        down, up = VNCServer._get_mouse_flags("right")
        assert down == MOUSEEVENTF_RIGHTDOWN
        assert up == MOUSEEVENTF_RIGHTUP

    def test_middle_button(self) -> None:
        """测试中键标志"""
        down, up = VNCServer._get_mouse_flags("middle")
        assert down == MOUSEEVENTF_MIDDLEDOWN
        assert up == MOUSEEVENTF_MIDDLEUP

    def test_unknown_button(self) -> None:
        """测试未知按键标志"""
        down, up = VNCServer._get_mouse_flags("unknown")
        assert down == 0
        assert up == 0

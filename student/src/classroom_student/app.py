"""学生端应用启动"""
from __future__ import annotations

import asyncio
import logging
import sys

from .config import DEFAULT_CONFIG
from .network.websocket_client import WebSocketClient
from .protocol import MessageType

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def _run() -> None:
    config = DEFAULT_CONFIG.client
    client = WebSocketClient(config)

    # 注册消息回调
    async def on_broadcast_start(msg: object) -> None:
        logger.info("收到屏幕广播开始指令")

    async def on_broadcast_frame(msg: object) -> None:
        pass  # 后续阶段实现

    async def on_broadcast_stop(msg: object) -> None:
        logger.info("收到屏幕广播停止指令")

    async def on_lock_screen(msg: object) -> None:
        logger.info("收到屏幕锁定指令")

    async def on_unlock_screen(msg: object) -> None:
        logger.info("收到屏幕解锁指令")

    client.on(MessageType.BROADCAST_START, on_broadcast_start)
    client.on(MessageType.BROADCAST_FRAME, on_broadcast_frame)
    client.on(MessageType.BROADCAST_STOP, on_broadcast_stop)
    client.on(MessageType.LOCK_SCREEN, on_lock_screen)
    client.on(MessageType.UNLOCK_SCREEN, on_unlock_screen)

    if not await client.connect():
        logger.error("无法连接教师端")
        sys.exit(1)

    # 启动心跳和消息监听
    await asyncio.gather(
        client.start_heartbeat(),
        client.listen(),
    )


def main() -> None:
    """学生端主入口"""
    logger.info("学生端启动中...")
    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在关闭...")
    except Exception:
        logger.exception("客户端异常退出")
        sys.exit(1)


if __name__ == "__main__":
    main()

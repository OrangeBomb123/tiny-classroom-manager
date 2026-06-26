"""教师端应用启动"""
from __future__ import annotations

import asyncio
import logging
import sys

from .config import DEFAULT_CONFIG
from .server.websocket_server import WebSocketServer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def _run(server: WebSocketServer) -> None:
    """运行服务器，保持事件循环"""
    await server.start()
    stop_event = asyncio.Event()
    try:
        await stop_event.wait()
    except asyncio.CancelledError:
        pass
    finally:
        await server.stop()


def main() -> None:
    """教师端主入口"""
    logger.info("教师端启动中...")
    server = WebSocketServer(DEFAULT_CONFIG.server)

    try:
        asyncio.run(_run(server))
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在关闭...")
    except Exception:
        logger.exception("服务器异常退出")
        sys.exit(1)


if __name__ == "__main__":
    main()

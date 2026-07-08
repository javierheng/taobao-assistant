"""
结构化日志 — 基于 loguru，文件 + 控制台双输出。
"""

import sys
from pathlib import Path
from loguru import logger


def setup_logger(log_dir: str | Path = "./data", level: str = "INFO"):
    """初始化日志系统。"""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    # 移除默认处理器
    logger.remove()

    # 控制台输出 — 简洁格式
    logger.add(
        sys.stdout,
        format="<level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=level,
        colorize=True,
    )

    # 文件输出 — 详细格式，按天轮转
    logger.add(
        log_dir / "app.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        encoding="utf-8",
    )

    logger.info("日志系统初始化完成")
    return logger


# 默认实例
log = logger

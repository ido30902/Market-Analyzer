"""
Logging setup and configuration
"""

import sys
import os
from pathlib import Path
from loguru import logger


def setup_logging(level: str = "INFO", debug: bool = False):
    """Setup logging configuration"""
    
    # Remove default handler
    logger.remove()
    
    # Ensure logs directory exists
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Console handler
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )
    
    if debug:
        # More verbose format for debug
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<yellow>PID:{process}</yellow> | "
            "<level>{message}</level>"
        )
    
    logger.add(
        sys.stdout,
        format=log_format,
        level=level,
        colorize=True,
        backtrace=debug,
        diagnose=debug
    )
    
    # File handler for all logs
    logger.add(
        log_dir / "market_analysis.log",
        format=(
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "PID:{process} | "
            "{message}"
        ),
        level="DEBUG",
        rotation="1 day",
        retention="30 days",
        compression="gz",
        backtrace=True,
        diagnose=True
    )
    
    # Error file handler
    logger.add(
        log_dir / "errors.log",
        format=(
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "PID:{process} | "
            "{message}"
        ),
        level="ERROR",
        rotation="1 day",
        retention="90 days",
        compression="gz",
        backtrace=True,
        diagnose=True
    )
    
    # Performance log for execution metrics
    logger.add(
        log_dir / "performance.log",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {message}",
        filter=lambda record: "PERFORMANCE" in record["extra"],
        rotation="1 day",
        retention="60 days"
    )
    
    # Set logging level for specific modules
    if not debug:
        # Reduce verbosity for external libraries
        import logging
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        logging.getLogger("requests").setLevel(logging.WARNING)
        logging.getLogger("aiohttp").setLevel(logging.WARNING)
        logging.getLogger("motor").setLevel(logging.WARNING)
        logging.getLogger("pymongo").setLevel(logging.WARNING)
    
    logger.info(f"Logging initialized - Level: {level}, Debug: {debug}")


def log_performance(operation: str, duration: float, **kwargs):
    """Log performance metrics"""
    
    extra_data = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
    message = f"PERFORMANCE | {operation} | {duration:.3f}s"
    
    if extra_data:
        message += f" | {extra_data}"
    
    logger.bind(PERFORMANCE=True).info(message)


def log_execution_summary(
    operation: str,
    success: bool,
    duration: float,
    **metrics
):
    """Log execution summary with metrics"""
    
    status = "SUCCESS" if success else "FAILED"
    message = f"EXECUTION | {operation} | {status} | {duration:.3f}s"
    
    for key, value in metrics.items():
        message += f" | {key}={value}"
    
    if success:
        logger.info(message)
    else:
        logger.error(message)
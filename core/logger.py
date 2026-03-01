"""
日志模块
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

def setup_logger(name: str = "mas", log_dir: str = None) -> logging.Logger:
    """
    设置日志
    
    参数:
        name: 日志名称
        log_dir: 日志目录
    
    返回:
        logging.Logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # 清除已有处理器
    logger.handlers = []
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s | %(levelname)s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # 文件处理器
    if log_dir:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        
        log_file = log_path / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    
    return logger


# 全局日志实例
logger = setup_logger("mas", "/home/hung/.openclaw/workspace/multi-agent-system/memory/logs")


def get_logger(name: str = None) -> logging.Logger:
    """获取日志实例"""
    if name:
        return setup_logger(name, "/home/hung/.openclaw/workspace/multi-agent-system/memory/logs")
    return logger

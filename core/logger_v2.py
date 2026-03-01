"""
统一日志系统

提供结构化的日志记录功能
"""

import logging
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import asyncio


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器"""
    
    COLORS = {
        'DEBUG': '\033[36m',     # 青色
        'INFO': '\033[32m',      # 绿色
        'WARNING': '\033[33m',   # 黄色
        'ERROR': '\033[31m',     # 红色
        'CRITICAL': '\033[35m',  # 紫色
    }
    RESET = '\033[0m'
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{color}{record.levelname}{self.RESET}"
        return super().format(record)


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器 (JSON)"""
    
    def format(self, record):
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # 添加额外字段
        if hasattr(record, 'task_id'):
            log_data["task_id"] = record.task_id
        if hasattr(record, 'agent_id'):
            log_data["agent_id"] = record.agent_id
        if hasattr(record, 'error_code'):
            log_data["error_code"] = record.error_code
        
        # 异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


class LoggerManager:
    """日志管理器"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if LoggerManager._initialized:
            return
        
        self.loggers: Dict[str, logging.Logger] = {}
        self.log_dir: Optional[Path] = None
        self.default_level = logging.INFO
        
        LoggerManager._initialized = True
    
    def configure(
        self,
        log_dir: str = None,
        level: str = "INFO",
        console: bool = True,
        file: bool = True,
        structured: bool = False,
        colored: bool = True
    ):
        """
        配置日志系统
        
        参数:
            log_dir: 日志目录
            level: 日志级别
            console: 是否输出到控制台
            file: 是否输出到文件
            structured: 是否使用结构化日志 (JSON)
            colored: 是否使用彩色日志
        """
        self.default_level = getattr(logging, level.upper())
        
        if log_dir:
            self.log_dir = Path(log_dir)
            self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 配置根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(self.default_level)
        
        # 清除已有处理器
        root_logger.handlers = []
        
        # 控制台处理器
        if console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.default_level)
            
            if colored:
                console_formatter = ColoredFormatter(
                    '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
                    datefmt='%H:%M:%S'
                )
            else:
                console_formatter = logging.Formatter(
                    '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )
            
            console_handler.setFormatter(console_formatter)
            root_logger.addHandler(console_handler)
        
        # 文件处理器
        if file and self.log_dir:
            # 普通日志文件
            log_file = self.log_dir / f"mas_{datetime.now().strftime('%Y%m%d')}.log"
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(self.default_level)
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            ))
            root_logger.addHandler(file_handler)
            
            # 结构化日志文件 (JSON)
            if structured:
                json_file = self.log_dir / f"mas_{datetime.now().strftime('%Y%m%d')}.jsonl"
                json_handler = logging.FileHandler(json_file, encoding='utf-8')
                json_handler.setLevel(self.default_level)
                json_handler.setFormatter(StructuredFormatter())
                root_logger.addHandler(json_handler)
            
            # 错误日志文件
            error_file = self.log_dir / f"mas_errors_{datetime.now().strftime('%Y%m%d')}.log"
            error_handler = logging.FileHandler(error_file, encoding='utf-8')
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(logging.Formatter(
                '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            ))
            root_logger.addHandler(error_handler)
    
    def get_logger(self, name: str) -> logging.Logger:
        """
        获取日志器
        
        参数:
            name: 日志器名称
        
        返回:
            logging.Logger
        """
        if name not in self.loggers:
            self.loggers[name] = logging.getLogger(name)
        
        return self.loggers[name]
    
    def set_context(self, **kwargs):
        """
        设置日志上下文
        
        参数:
            **kwargs: 上下文信息
        """
        # 使用 Filter 添加上下文
        class ContextFilter(logging.Filter):
            def __init__(self, context):
                self.context = context
            
            def filter(self, record):
                for key, value in self.context.items():
                    setattr(record, key, value)
                return True
        
        context_filter = ContextFilter(kwargs)
        
        for logger in self.loggers.values():
            for handler in logger.handlers:
                handler.addFilter(context_filter)


# 全局日志管理器实例
logger_manager = LoggerManager()


# ========== 便捷函数 ==========

def setup_logging(
    log_dir: str = None,
    level: str = "INFO",
    **kwargs
):
    """
    设置日志系统
    
    参数:
        log_dir: 日志目录
        level: 日志级别
        **kwargs: 其他配置参数
    """
    logger_manager.configure(log_dir=log_dir, level=level, **kwargs)


def get_logger(name: str) -> logging.Logger:
    """
    获取日志器
    
    参数:
        name: 日志器名称
    
    返回:
        logging.Logger
    """
    return logger_manager.get_logger(name)


def set_log_context(**kwargs):
    """
    设置日志上下文
    
    参数:
        **kwargs: 上下文信息
    """
    logger_manager.set_context(**kwargs)


def log_execution(func):
    """
    装饰器：记录函数执行
    
    用法:
        @log_execution
        async def my_function(arg1, arg2):
            ...
    """
    import functools
    
    @functools.wraps(func)
    async def async_wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        
        logger.debug(f"开始执行 {func.__name__}")
        start_time = datetime.now()
        
        try:
            result = await func(*args, **kwargs)
            duration = (datetime.now() - start_time).total_seconds()
            logger.debug(f"{func.__name__} 执行完成，耗时 {duration:.2f}秒")
            return result
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"{func.__name__} 执行失败，耗时 {duration:.2f}秒，错误：{e}")
            raise
    
    @functools.wraps(func)
    def sync_wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        
        logger.debug(f"开始执行 {func.__name__}")
        start_time = datetime.now()
        
        try:
            result = func(*args, **kwargs)
            duration = (datetime.now() - start_time).total_seconds()
            logger.debug(f"{func.__name__} 执行完成，耗时 {duration:.2f}秒")
            return result
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"{func.__name__} 执行失败，耗时 {duration:.2f}秒，错误：{e}")
            raise
    
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    else:
        return sync_wrapper


# ========== 自动初始化 ==========

# 默认配置
default_log_dir = "/home/hung/.openclaw/workspace/multi-agent-system/memory/logs"
setup_logging(log_dir=default_log_dir, level="INFO", colored=True)


# ========== 使用示例 ==========

if __name__ == "__main__":
    logger = get_logger("test")
    
    logger.debug("调试信息")
    logger.info("普通信息")
    logger.warning("警告信息")
    logger.error("错误信息")
    
    # 设置上下文
    set_log_context(task_id="task_001", agent_id="agent_001")
    logger.info("带上下文的日志")
    
    # 使用装饰器
    @log_execution
    async def test_function(x, y):
        await asyncio.sleep(0.1)
        return x + y
    
    asyncio.run(test_function(1, 2))

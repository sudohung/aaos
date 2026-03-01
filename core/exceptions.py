"""
异常处理模块

定义系统统一的异常类型
"""


class AgentSystemError(Exception):
    """Agent 系统基础异常"""
    def __init__(self, message: str, code: str = None, details: dict = None):
        self.message = message
        self.code = code or "UNKNOWN_ERROR"
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> dict:
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details
        }


# ========== Agent 相关异常 ==========

class AgentError(AgentSystemError):
    """Agent 错误"""
    code = "AGENT_ERROR"


class AgentInitializationError(AgentError):
    """Agent 初始化失败"""
    code = "AGENT_INIT_FAILED"


class AgentExecutionError(AgentError):
    """Agent 执行失败"""
    code = "AGENT_EXEC_FAILED"


class AgentTimeoutError(AgentError):
    """Agent 执行超时"""
    code = "AGENT_TIMEOUT"


class AgentPoolExhaustedError(AgentError):
    """Agent 池耗尽"""
    code = "AGENT_POOL_EXHAUSTED"


# ========== 任务相关异常 ==========

class TaskError(AgentSystemError):
    """任务错误"""
    code = "TASK_ERROR"


class TaskNotFoundError(TaskError):
    """任务不存在"""
    code = "TASK_NOT_FOUND"


class TaskExecutionError(TaskError):
    """任务执行失败"""
    code = "TASK_EXEC_FAILED"


class TaskTimeoutError(TaskError):
    """任务超时"""
    code = "TASK_TIMEOUT"


class TaskDecompositionError(TaskError):
    """任务分解失败"""
    code = "TASK_DECOMPOSITION_FAILED"


# ========== 上下文相关异常 ==========

class ContextError(AgentSystemError):
    """上下文错误"""
    code = "CONTEXT_ERROR"


class ContextNotFoundError(ContextError):
    """上下文不存在"""
    code = "CONTEXT_NOT_FOUND"


class ContextExpiredError(ContextError):
    """上下文已过期"""
    code = "CONTEXT_EXPIRED"


class ContextSnapshotError(ContextError):
    """快照操作失败"""
    code = "CONTEXT_SNAPSHOT_FAILED"


# ========== 协作相关异常 ==========

class CollaborationError(AgentSystemError):
    """协作错误"""
    code = "COLLABORATION_ERROR"


class CollaborationTimeoutError(CollaborationError):
    """协作超时"""
    code = "COLLABORATION_TIMEOUT"


class CollaborationRejectedError(CollaborationError):
    """协作被拒绝"""
    code = "COLLABORATION_REJECTED"


# ========== 记忆相关异常 ==========

class MemoryError(AgentSystemError):
    """记忆系统错误"""
    code = "MEMORY_ERROR"


class MemoryNotFoundError(MemoryError):
    """记忆数据不存在"""
    code = "MEMORY_NOT_FOUND"


class MemoryWriteError(MemoryError):
    """记忆写入失败"""
    code = "MEMORY_WRITE_FAILED"


# ========== 配置相关异常 ==========

class ConfigurationError(AgentSystemError):
    """配置错误"""
    code = "CONFIGURATION_ERROR"


class ConfigurationValidationError(ConfigurationError):
    """配置验证失败"""
    code = "CONFIGURATION_VALIDATION_FAILED"


class ConfigurationMissingError(ConfigurationError):
    """配置缺失"""
    code = "CONFIGURATION_MISSING"


# ========== LLM 相关异常 ==========

class LLMError(AgentSystemError):
    """LLM 错误"""
    code = "LLM_ERROR"


class LLMTimeoutError(LLMError):
    """LLM 调用超时"""
    code = "LLM_TIMEOUT"


class LLMAPIError(LLMError):
    """LLM API 错误"""
    code = "LLM_API_ERROR"


class LLMAuthenticationError(LLMError):
    """LLM 认证失败"""
    code = "LLM_AUTH_FAILED"


# ========== 资源相关异常 ==========

class ResourceError(AgentSystemError):
    """资源错误"""
    code = "RESOURCE_ERROR"


class ResourceExhaustedError(ResourceError):
    """资源耗尽"""
    code = "RESOURCE_EXHAUSTED"


class DiskSpaceError(ResourceError):
    """磁盘空间不足"""
    code = "DISK_SPACE_INSUFFICIENT"


# ========== 工具函数 ==========

def handle_exception(e: Exception, context: str = None) -> dict:
    """
    处理异常，转换为统一格式
    
    参数:
        e: 异常对象
        context: 上下文信息
    
    返回:
        dict: 标准化错误信息
    """
    if isinstance(e, AgentSystemError):
        error_dict = e.to_dict()
    else:
        error_dict = {
            "error": "INTERNAL_ERROR",
            "message": str(e),
            "details": {"type": type(e).__name__}
        }
    
    if context:
        error_dict["details"]["context"] = context
    
    return error_dict


def raise_from_error(error_dict: dict):
    """
    从错误字典抛出异常
    
    参数:
        error_dict: 错误信息字典
    """
    code = error_dict.get("error", "UNKNOWN_ERROR")
    message = error_dict.get("message", "未知错误")
    details = error_dict.get("details", {})
    
    # 根据 code 映射到具体异常类型
    error_map = {
        "AGENT_INIT_FAILED": AgentInitializationError,
        "AGENT_EXEC_FAILED": AgentExecutionError,
        "AGENT_TIMEOUT": AgentTimeoutError,
        "TASK_NOT_FOUND": TaskNotFoundError,
        "TASK_EXEC_FAILED": TaskExecutionError,
        "CONTEXT_EXPIRED": ContextExpiredError,
        "LLM_TIMEOUT": LLMTimeoutError,
        "LLM_AUTH_FAILED": LLMAuthenticationError,
        "CONFIGURATION_MISSING": ConfigurationMissingError,
    }
    
    error_class = error_map.get(code, AgentSystemError)
    raise error_class(message, code, details)

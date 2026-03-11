"""
异常类定义
"""

from enum import Enum
from typing import Optional


class ErrorCode(Enum):
    """错误码枚举"""
    # 订阅配置类错误 (1xxx)
    E1001 = ("E1001", "WARN", "订阅URL格式无效")
    E1002 = ("E1002", "ERROR", "订阅地址不可达")
    E1003 = ("E1003", "ERROR", "数据库操作失败")
    E1004 = ("E1004", "INFO", "订阅URL已存在")
    E1005 = ("E1005", "WARN", "订阅名称已存在")

    # 订阅获取类错误 (2xxx)
    E2001 = ("E2001", "ERROR", "HTTP请求失败")
    E2002 = ("E2002", "WARN", "HTTP状态码非200")
    E2003 = ("E2003", "INFO", "响应内容为空")
    E2004 = ("E2004", "WARN", "响应超过大小限制")

    # 解析类错误 (3xxx)
    E3001 = ("E3001", "ERROR", "解析失败-格式不支持")
    E3002 = ("E3002", "WARN", "解析失败-部分节点无效")
    E3003 = ("E3003", "INFO", "Base64解码失败")
    E3004 = ("E3004", "WARN", "节点配置缺少必要字段")

    # 存储类错误 (4xxx)
    E4001 = ("E4001", "ERROR", "数据库事务失败")
    E4002 = ("E4002", "ERROR", "节点存储失败")
    E4003 = ("E4003", "WARN", "节点去重冲突")

    # 更新调度类错误 (5xxx)
    E5001 = ("E5001", "WARN", "更新频率过快")
    E5002 = ("E5002", "INFO", "达到最大重试次数")
    E5003 = ("E5003", "INFO", "订阅已被禁用")

    # 系统类错误 (9xxx)
    E9001 = ("E9001", "ERROR", "配置加载失败")
    E9002 = ("E9002", "ERROR", "模块初始化失败")
    E9999 = ("E9999", "ERROR", "未知错误")

    def __init__(self, code: str, level: str, message: str):
        self.code = code
        self.level = level
        self.message = message


class SubscriptionError(Exception):
    """订阅管理模块统一异常类"""

    def __init__(
        self,
        error_code: ErrorCode,
        message: Optional[str] = None,
        details: Optional[dict] = None
    ):
        self.error_code = error_code
        self.code = error_code.code
        self.level = error_code.level
        self.message = message or error_code.message
        self.details = details or {}
        super().__init__(f"[{self.code}] {self.message}")

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "level": self.level,
            "message": self.message,
            "details": self.details,
        }

    @classmethod
    def url_invalid(cls, url: str):
        return cls(ErrorCode.E1001, details={"url": url})

    @classmethod
    def url_unreachable(cls, url: str, reason: str = ""):
        return cls(ErrorCode.E1002, message=f"订阅地址不可达: {reason}", details={"url": url})

    @classmethod
    def database_error(cls, operation: str, reason: str = ""):
        return cls(ErrorCode.E1003, message=f"数据库操作失败 [{operation}]: {reason}")

    @classmethod
    def url_exists(cls, url: str):
        return cls(ErrorCode.E1004, details={"url": url})

    @classmethod
    def fetch_failed(cls, url: str, status_code: int = None, reason: str = ""):
        details = {"url": url}
        if status_code:
            details["status_code"] = status_code
        return cls(ErrorCode.E2001, message=f"HTTP请求失败: {reason}", details=details)

    @classmethod
    def parse_failed(cls, format_type: str, reason: str = ""):
        return cls(ErrorCode.E3001, message=f"解析失败 [{format_type}]: {reason}")

    @classmethod
    def config_error(cls, reason: str = ""):
        return cls(ErrorCode.E9001, message=f"配置加载失败: {reason}")

    @classmethod
    def init_error(cls, reason: str = ""):
        return cls(ErrorCode.E9002, message=f"模块初始化失败: {reason}")

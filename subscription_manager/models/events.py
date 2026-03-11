"""
事件数据模型
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from subscription_manager.models.update_result import UpdateResult


@dataclass
class UpdateEvent:
    """更新完成事件"""
    type: str = "update_complete"
    subscription_id: int = 0
    subscription_url: str = ""
    result: Optional[UpdateResult] = None
    timestamp: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "subscription_id": self.subscription_id,
            "subscription_url": self.subscription_url,
            "result": self.result.to_dict() if self.result else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


@dataclass
class ErrorEvent:
    """错误事件"""
    type: str = "fetch_failed"
    subscription_id: int = 0
    subscription_url: str = ""
    error: str = ""
    error_code: Optional[str] = None
    retry_count: int = 0
    next_retry_time: Optional[datetime] = None
    timestamp: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "subscription_id": self.subscription_id,
            "subscription_url": self.subscription_url,
            "error": self.error,
            "error_code": self.error_code,
            "retry_count": self.retry_count,
            "next_retry_time": self.next_retry_time.isoformat() if self.next_retry_time else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }

"""
订阅数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from subscription_manager.models.config import RetryConfig


@dataclass
class Subscription:
    """订阅信息"""
    id: Optional[int] = None
    url: str = ""
    url_hash: bytes = b""
    name: str = ""
    type: str = "auto"  # auto, base64, clash, ss, ssr, v2ray, trojan
    status: str = "active"  # active, inactive, error, updating

    # 更新配置
    update_interval: int = 3600
    auto_update: bool = True
    retry_times: int = 3
    timeout: int = 30
    user_agent: str = "Mozilla/5.0 (compatible; ProxyCenter/1.0)"

    # 统计信息
    total_nodes: int = 0
    fetch_count: int = 0
    fail_count: int = 0
    consecutive_fails: int = 0

    # 时间信息
    last_fetch_time: Optional[datetime] = None
    last_success_time: Optional[datetime] = None
    last_fail_time: Optional[datetime] = None
    last_fail_reason: Optional[str] = None
    next_update_time: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # 扩展字段
    extra_config: Optional[dict] = None
    remark: Optional[str] = None

    # 版本控制
    version: int = 1

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "url": self.url,
            "name": self.name,
            "type": self.type,
            "status": self.status,
            "update_interval": self.update_interval,
            "auto_update": self.auto_update,
            "retry_times": self.retry_times,
            "timeout": self.timeout,
            "user_agent": self.user_agent,
            "total_nodes": self.total_nodes,
            "fetch_count": self.fetch_count,
            "fail_count": self.fail_count,
            "consecutive_fails": self.consecutive_fails,
            "last_fetch_time": self.last_fetch_time.isoformat() if self.last_fetch_time else None,
            "last_success_time": self.last_success_time.isoformat() if self.last_success_time else None,
            "last_fail_time": self.last_fail_time.isoformat() if self.last_fail_time else None,
            "last_fail_reason": self.last_fail_reason,
            "next_update_time": self.next_update_time.isoformat() if self.next_update_time else None,
            "extra_config": self.extra_config,
            "remark": self.remark,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Subscription":
        """从字典创建"""
        return cls(
            id=data.get("id"),
            url=data.get("url", ""),
            url_hash=data.get("url_hash", b""),
            name=data.get("name", ""),
            type=data.get("type", "auto"),
            status=data.get("status", "active"),
            update_interval=data.get("update_interval", 3600),
            auto_update=data.get("auto_update", True),
            retry_times=data.get("retry_times", 3),
            timeout=data.get("timeout", 30),
            user_agent=data.get("user_agent", "Mozilla/5.0 (compatible; ProxyCenter/1.0)"),
            total_nodes=data.get("total_nodes", 0),
            fetch_count=data.get("fetch_count", 0),
            fail_count=data.get("fail_count", 0),
            consecutive_fails=data.get("consecutive_fails", 0),
            last_fetch_time=data.get("last_fetch_time"),
            last_success_time=data.get("last_success_time"),
            last_fail_time=data.get("last_fail_time"),
            last_fail_reason=data.get("last_fail_reason"),
            next_update_time=data.get("next_update_time"),
            extra_config=data.get("extra_config"),
            remark=data.get("remark"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            version=data.get("version", 1),
        )


@dataclass
class AddSubscriptionRequest:
    """添加订阅请求"""
    url: str
    name: str = ""
    type: str = "auto"
    update_interval: int = 3600
    auto_update: bool = True
    retry_times: int = 3
    timeout: int = 30
    user_agent: str = ""
    extra_config: Optional[dict] = None
    remark: str = ""


@dataclass
class UpdateSubscriptionRequest:
    """更新订阅请求"""
    name: Optional[str] = None
    type: Optional[str] = None
    update_interval: Optional[int] = None
    auto_update: Optional[bool] = None
    retry_times: Optional[int] = None
    timeout: Optional[int] = None
    user_agent: Optional[str] = None
    extra_config: Optional[dict] = None
    remark: Optional[str] = None


@dataclass
class SubscriptionFilter:
    """订阅查询过滤器"""
    status: Optional[str] = None
    type: Optional[str] = None
    auto_update: Optional[bool] = None
    keyword: Optional[str] = None
    page: int = 1
    page_size: int = 20


@dataclass
class SubscriptionStats:
    """订阅统计信息"""
    id: int
    total_nodes: int
    fetch_count: int
    fail_count: int
    success_rate: float
    avg_duration_ms: float
    last_success_time: Optional[datetime]
    last_fail_time: Optional[datetime]

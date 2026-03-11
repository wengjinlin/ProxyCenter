"""
更新结果数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class UpdateResult:
    """订阅更新结果"""
    id: str = ""
    subscription_id: int = 0
    status: str = "success"  # success, partial, failed, cancelled

    # 节点变化
    previous_count: int = 0
    current_count: int = 0
    added_count: int = 0
    removed_count: int = 0
    changed_count: int = 0

    # 变更详情
    added_nodes: List[str] = field(default_factory=list)
    removed_nodes: List[str] = field(default_factory=list)
    changed_nodes: List[str] = field(default_factory=list)

    # 性能指标
    fetch_duration_ms: int = 0
    parse_duration_ms: int = 0
    total_duration_ms: int = 0
    data_size_bytes: int = 0

    # 请求信息
    http_status: Optional[int] = None
    retry_count: int = 0

    # 错误信息
    error_code: Optional[str] = None
    error_message: Optional[str] = None

    # 时间信息
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "subscription_id": self.subscription_id,
            "status": self.status,
            "previous_count": self.previous_count,
            "current_count": self.current_count,
            "added_count": self.added_count,
            "removed_count": self.removed_count,
            "changed_count": self.changed_count,
            "added_nodes": self.added_nodes,
            "removed_nodes": self.removed_nodes,
            "changed_nodes": self.changed_nodes,
            "fetch_duration_ms": self.fetch_duration_ms,
            "parse_duration_ms": self.parse_duration_ms,
            "total_duration_ms": self.total_duration_ms,
            "data_size_bytes": self.data_size_bytes,
            "http_status": self.http_status,
            "retry_count": self.retry_count,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
        }

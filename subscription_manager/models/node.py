"""
节点数据模型
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Node:
    """节点信息"""
    id: Optional[int] = None
    node_id: str = ""
    subscription_id: int = 0
    group_id: Optional[int] = None

    # 基础信息
    type: str = ""  # ss, ssr, vmess, vless, trojan, socks5, http
    name: str = ""
    server: str = ""
    port: int = 0

    # 协议配置
    config: dict = None

    # 节点状态
    enabled: bool = True
    status: str = "unknown"  # unknown, online, offline, timeout, error
    weight: int = 1

    # 性能指标
    latency: Optional[int] = None
    speed: Optional[int] = None
    loss_rate: Optional[float] = None
    last_check_time: Optional[datetime] = None

    # 流量统计
    upload_total: int = 0
    download_total: int = 0
    last_used_time: Optional[datetime] = None

    # 地理位置信息
    country: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    isp: Optional[str] = None

    # 时间信息
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    # 扩展字段
    extra: Optional[dict] = None
    remark: Optional[str] = None

    # 版本控制
    version: int = 1

    def __post_init__(self):
        if self.config is None:
            self.config = {}

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "node_id": self.node_id,
            "subscription_id": self.subscription_id,
            "group_id": self.group_id,
            "type": self.type,
            "name": self.name,
            "server": self.server,
            "port": self.port,
            "config": self.config,
            "enabled": self.enabled,
            "status": self.status,
            "weight": self.weight,
            "latency": self.latency,
            "speed": self.speed,
            "loss_rate": self.loss_rate,
            "last_check_time": self.last_check_time.isoformat() if self.last_check_time else None,
            "upload_total": self.upload_total,
            "download_total": self.download_total,
            "last_used_time": self.last_used_time.isoformat() if self.last_used_time else None,
            "country": self.country,
            "region": self.region,
            "city": self.city,
            "isp": self.isp,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "extra": self.extra,
            "remark": self.remark,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Node":
        """从字典创建"""
        return cls(
            id=data.get("id"),
            node_id=data.get("node_id", ""),
            subscription_id=data.get("subscription_id", 0),
            group_id=data.get("group_id"),
            type=data.get("type", ""),
            name=data.get("name", ""),
            server=data.get("server", ""),
            port=data.get("port", 0),
            config=data.get("config") or {},
            enabled=data.get("enabled", True),
            status=data.get("status", "unknown"),
            weight=data.get("weight", 1),
            latency=data.get("latency"),
            speed=data.get("speed"),
            loss_rate=data.get("loss_rate"),
            last_check_time=data.get("last_check_time"),
            upload_total=data.get("upload_total", 0),
            download_total=data.get("download_total", 0),
            last_used_time=data.get("last_used_time"),
            country=data.get("country"),
            region=data.get("region"),
            city=data.get("city"),
            isp=data.get("isp"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            deleted_at=data.get("deleted_at"),
            extra=data.get("extra"),
            remark=data.get("remark"),
            version=data.get("version", 1),
        )


@dataclass
class NodeFilter:
    """节点查询过滤器"""
    subscription_id: Optional[int] = None
    type: Optional[str] = None
    enabled: Optional[bool] = None
    status: Optional[str] = None
    keyword: Optional[str] = None
    page: int = 1
    page_size: int = 100

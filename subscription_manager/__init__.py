"""
订阅管理模块 (Subscription Manager)

提供代理订阅的自动获取、解析、存储和定时更新功能。
"""

__version__ = "1.0.0"
__author__ = "ProxyCenter Team"

from .manager import SubscriptionManager
from .models.subscription import Subscription
from .models.node import Node
from .models.update_result import UpdateResult
from .models.events import UpdateEvent, ErrorEvent
from .models.config import Config
from .exceptions import SubscriptionError, ErrorCode
from .config_loader import load_config

__all__ = [
    "SubscriptionManager",
    "Subscription",
    "Node",
    "UpdateResult",
    "UpdateEvent",
    "ErrorEvent",
    "Config",
    "SubscriptionError",
    "ErrorCode",
    "load_config",
]

"""
订阅管理模块主接口
"""

import logging
from datetime import datetime
from typing import List, Optional, Dict, Callable

from subscription_manager.database import DatabasePool
from subscription_manager.models.config import Config
from subscription_manager.models.subscription import (
    Subscription,
    AddSubscriptionRequest,
    UpdateSubscriptionRequest,
    SubscriptionFilter,
    SubscriptionStats,
)
from subscription_manager.models.node import Node, NodeFilter
from subscription_manager.models.update_result import UpdateResult
from subscription_manager.models.events import UpdateEvent, ErrorEvent
from subscription_manager.services.subscription_service import SubscriptionService
from subscription_manager.services.fetcher_service import FetcherService
from subscription_manager.services.parser_service import ParserService
from subscription_manager.services.node_service import NodeService
from subscription_manager.services.scheduler_service import SchedulerService
from subscription_manager.repositories.history_repository import HistoryRepository
from subscription_manager.config_loader import load_config

logger = logging.getLogger(__name__)


class SubscriptionManager:
    """订阅管理模块主接口"""

    def __init__(self):
        self._config: Optional[Config] = None
        self._db: Optional[DatabasePool] = None
        self._subscription_service: Optional[SubscriptionService] = None
        self._fetcher_service: Optional[FetcherService] = None
        self._parser_service: Optional[ParserService] = None
        self._node_service: Optional[NodeService] = None
        self._scheduler_service: Optional[SchedulerService] = None
        self._history_repository: Optional[HistoryRepository] = None
        self._initialized = False
        self._running = False

    def init(self, config: Config = None, config_path: str = "config.yaml") -> None:
        """初始化模块"""
        if self._initialized:
            return

        # 加载配置
        self._config = config or load_config(config_path)

        # 配置日志
        self._setup_logging()

        # 初始化数据库连接池
        self._db = DatabasePool(self._config.database)
        self._db.init()

        # 初始化服务
        self._subscription_service = SubscriptionService(self._db)
        self._fetcher_service = FetcherService(self._config)
        self._parser_service = ParserService(self._config)
        self._node_service = NodeService(self._db)
        self._history_repository = HistoryRepository(self._db)
        self._scheduler_service = SchedulerService(self._db, self._config)

        self._initialized = True
        logger.info("订阅管理模块初始化完成")

    def _setup_logging(self) -> None:
        """配置日志"""
        log_config = self._config.logging
        logging.basicConfig(
            level=getattr(logging, log_config.level.upper(), logging.INFO),
            format=log_config.format,
        )

    def start(self) -> None:
        """启动模块"""
        if not self._initialized:
            raise RuntimeError("模块未初始化，请先调用 init()")

        if self._running:
            return

        # 启动调度器
        self._scheduler_service.start()
        self._running = True
        logger.info("订阅管理模块已启动")

    def stop(self) -> None:
        """停止模块"""
        if not self._running:
            return

        # 停止调度器
        self._scheduler_service.stop()
        self._fetcher_service.close()
        self._running = False
        logger.info("订阅管理模块已停止")

    def close(self) -> None:
        """关闭模块，释放资源"""
        self.stop()
        if self._db:
            self._db.close()
            self._db = None
        self._initialized = False
        logger.info("订阅管理模块已关闭")

    # ==================== 订阅管理 ====================

    def add_subscription(self, request: AddSubscriptionRequest) -> Subscription:
        """添加订阅"""
        return self._subscription_service.add_subscription(request)

    def get_subscription(self, subscription_id: int) -> Optional[Subscription]:
        """获取订阅"""
        return self._subscription_service.get_subscription(subscription_id)

    def get_subscription_by_url(self, url: str) -> Optional[Subscription]:
        """根据 URL 获取订阅"""
        return self._subscription_service.get_subscription_by_url(url)

    def update_subscription(self, subscription_id: int, request: UpdateSubscriptionRequest) -> Subscription:
        """更新订阅"""
        return self._subscription_service.update_subscription(subscription_id, request)

    def delete_subscription(self, subscription_id: int) -> bool:
        """删除订阅"""
        return self._subscription_service.delete_subscription(subscription_id)

    def list_subscriptions(self, filter: SubscriptionFilter = None) -> tuple:
        """查询订阅列表"""
        return self._subscription_service.list_subscriptions(filter)

    # ==================== 手动更新 ====================

    def update_now(self, subscription_id: int) -> UpdateResult:
        """手动触发单个订阅更新"""
        return self._scheduler_service.update_now(subscription_id)

    def update_all(self) -> Dict[int, UpdateResult]:
        """手动触发所有订阅更新"""
        return self._scheduler_service.update_all()

    # ==================== 节点查询 ====================

    def get_nodes(self, subscription_id: int, filter: NodeFilter = None) -> List[Node]:
        """获取订阅下的节点"""
        return self._node_service.get_nodes(subscription_id)

    def get_node(self, node_id: str) -> Optional[Node]:
        """获取单个节点"""
        return self._node_service.get_node(node_id)

    def get_all_nodes(self, filter: NodeFilter = None) -> List[Node]:
        """获取所有节点"""
        return self._node_service.get_all_nodes()

    def get_nodes_by_type(self, node_type: str) -> List[Node]:
        """按类型获取节点"""
        return self._node_service.get_all_nodes(node_type=node_type)

    # ==================== 节点管理 ====================

    def enable_node(self, node_id: str) -> bool:
        """启用节点"""
        return self._node_service.enable_node(node_id)

    def disable_node(self, node_id: str) -> bool:
        """禁用节点"""
        return self._node_service.disable_node(node_id)

    def update_node_config(self, node_id: str, config: dict) -> bool:
        """更新节点配置"""
        return self._node_service.update_node_config(node_id, config)

    # ==================== 统计查询 ====================

    def get_subscription_stats(self, subscription_id: int) -> Optional[SubscriptionStats]:
        """获取订阅统计信息"""
        return self._subscription_service.get_subscription_stats(subscription_id)

    def get_update_history(self, subscription_id: int, limit: int = 10) -> List[UpdateResult]:
        """获取更新历史"""
        return self._history_repository.get_by_subscription(subscription_id, limit)

    # ==================== 事件回调 ====================

    def on_update(self, callback: Callable) -> None:
        """注册更新事件回调"""
        self._scheduler_service.on_update(callback)

    def on_error(self, callback: Callable) -> None:
        """注册错误事件回调"""
        self._scheduler_service.on_error(callback)

    # ==================== 状态查询 ====================

    def status(self) -> dict:
        """获取模块状态"""
        return {
            "initialized": self._initialized,
            "running": self._running,
            "scheduler_running": self._scheduler_service.is_running if self._scheduler_service else False,
            "last_scan_time": self._scheduler_service.last_scan_time.isoformat() if self._scheduler_service and self._scheduler_service.last_scan_time else None,
        }

    # ==================== 上下文管理器 ====================

    def __enter__(self):
        self.init()
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False

"""
定时更新调度服务
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from subscription_manager.database import DatabasePool
from subscription_manager.models.subscription import Subscription
from subscription_manager.models.config import Config
from subscription_manager.models.update_result import UpdateResult
from subscription_manager.models.events import UpdateEvent, ErrorEvent
from subscription_manager.repositories.subscription_repository import SubscriptionRepository
from subscription_manager.services.subscription_service import SubscriptionService
from subscription_manager.services.fetcher_service import FetcherService
from subscription_manager.services.parser_service import ParserService
from subscription_manager.services.node_service import NodeService

logger = logging.getLogger(__name__)


class SchedulerService:
    """定时更新调度服务"""

    def __init__(self, db: DatabasePool, config: Config):
        self.db = db
        self.config = config
        self.scheduler: Optional[BackgroundScheduler] = None
        self.subscription_repo = SubscriptionRepository(db)
        self.subscription_service = SubscriptionService(db)
        self.fetcher_service = FetcherService(config)
        self.parser_service = ParserService(config)
        self.node_service = NodeService(db)

        # 事件回调
        self._update_callbacks: List[Callable] = []
        self._error_callbacks: List[Callable] = []

        # 状态
        self._running = False
        self._last_scan_time: Optional[datetime] = None

    def start(self) -> None:
        """启动调度器"""
        if self._running:
            return

        self.scheduler = BackgroundScheduler()
        self.scheduler.add_job(
            self._scan_and_update,
            trigger=IntervalTrigger(seconds=self.config.updater.scan_interval),
            id='subscription_scan',
            max_instances=1,
            replace_existing=True,
        )
        self.scheduler.start()
        self._running = True
        logger.info(f"调度器已启动，扫描间隔: {self.config.updater.scan_interval}秒")

        # 启动时检查过期订阅
        self._check_startup_updates()

    def stop(self) -> None:
        """停止调度器"""
        if self.scheduler:
            self.scheduler.shutdown(wait=True)
            self.scheduler = None
        self._running = False
        self.fetcher_service.close()
        logger.info("调度器已停止")

    def _scan_and_update(self) -> None:
        """扫描并更新到期的订阅"""
        self._last_scan_time = datetime.now()
        logger.debug("开始扫描待更新订阅...")

        # 获取待更新的订阅
        pending = self.subscription_repo.get_pending_updates(self.config.updater.batch_size)

        if not pending:
            logger.debug("没有待更新的订阅")
            return

        logger.info(f"发现 {len(pending)} 个待更新订阅")

        for subscription in pending:
            try:
                self._update_subscription(subscription)
            except Exception as e:
                logger.error(f"更新订阅失败: id={subscription.id}, error={e}")

    def _update_subscription(self, subscription: Subscription) -> UpdateResult:
        """更新单个订阅"""
        logger.info(f"开始更新订阅: id={subscription.id}, url={subscription.url}")

        # 标记为更新中
        self.subscription_service.mark_updating(subscription.id)

        # 获取订阅内容
        fetch_result = self.fetcher_service.fetch(subscription)

        if not fetch_result.success:
            # 更新失败
            self.subscription_service.mark_failed(subscription.id, fetch_result.error)
            self._fire_error_event(subscription, fetch_result.error)
            return UpdateResult(
                subscription_id=subscription.id,
                status="failed",
                error_message=fetch_result.error,
                fetch_duration_ms=fetch_result.fetch_duration_ms,
            )

        # 解析订阅内容
        parse_result = self.parser_service.parse(fetch_result.raw_data, subscription.id)

        if not parse_result.success:
            self.subscription_service.mark_failed(subscription.id, parse_result.errors[0] if parse_result.errors else "解析失败")
            return UpdateResult(
                subscription_id=subscription.id,
                status="failed",
                error_message=parse_result.errors[0] if parse_result.errors else "解析失败",
                fetch_duration_ms=fetch_result.fetch_duration_ms,
                parse_duration_ms=parse_result.parse_duration_ms,
            )

        # 同步节点
        sync_result = self.node_service.sync_nodes(subscription.id, parse_result.nodes)

        # 更新订阅状态
        self.subscription_service.mark_success(subscription.id, len(parse_result.nodes))
        self.subscription_service.schedule_next_update(subscription.id)

        # 计算总耗时
        sync_result.fetch_duration_ms = fetch_result.fetch_duration_ms
        sync_result.parse_duration_ms = parse_result.parse_duration_ms
        sync_result.total_duration_ms = fetch_result.fetch_duration_ms + parse_result.parse_duration_ms + sync_result.total_duration_ms
        sync_result.data_size_bytes = fetch_result.content_length
        sync_result.http_status = fetch_result.status_code

        # 触发更新事件
        self._fire_update_event(subscription, sync_result)

        logger.info(f"订阅更新完成: id={subscription.id}, 节点数={len(parse_result.nodes)}")
        return sync_result

    def update_now(self, subscription_id: int) -> UpdateResult:
        """手动触发单个订阅更新"""
        subscription = self.subscription_repo.get_by_id(subscription_id)
        if not subscription:
            raise ValueError(f"订阅不存在: id={subscription_id}")
        return self._update_subscription(subscription)

    def update_all(self) -> Dict[int, UpdateResult]:
        """手动触发所有活跃订阅更新"""
        from subscription_manager.models.subscription import SubscriptionFilter
        filter = SubscriptionFilter(status="active")
        subscriptions, _ = self.subscription_repo.list(filter)

        results = {}
        for subscription in subscriptions:
            try:
                result = self._update_subscription(subscription)
                results[subscription.id] = result
            except Exception as e:
                logger.error(f"更新订阅失败: id={subscription.id}, error={e}")
                results[subscription.id] = UpdateResult(
                    subscription_id=subscription.id,
                    status="failed",
                    error_message=str(e),
                )
        return results

    def _check_startup_updates(self) -> None:
        """启动时检查过期订阅"""
        pending = self.subscription_repo.get_pending_updates(self.config.updater.batch_size)
        if pending:
            logger.info(f"启动时发现 {len(pending)} 个过期订阅，将在后台更新")
            # 不立即更新，让定时任务处理

    def on_update(self, callback: Callable) -> None:
        """注册更新事件回调"""
        self._update_callbacks.append(callback)

    def on_error(self, callback: Callable) -> None:
        """注册错误事件回调"""
        self._error_callbacks.append(callback)

    def _fire_update_event(self, subscription: Subscription, result: UpdateResult) -> None:
        """触发更新事件"""
        event = UpdateEvent(
            subscription_id=subscription.id,
            subscription_url=subscription.url,
            result=result,
            timestamp=datetime.now(),
        )
        for callback in self._update_callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"更新回调执行失败: {e}")

    def _fire_error_event(self, subscription: Subscription, error: str) -> None:
        """触发错误事件"""
        event = ErrorEvent(
            subscription_id=subscription.id,
            subscription_url=subscription.url,
            error=error,
            timestamp=datetime.now(),
        )
        for callback in self._error_callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"错误回调执行失败: {e}")

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def last_scan_time(self) -> Optional[datetime]:
        return self._last_scan_time

"""
订阅配置管理服务
"""

import hashlib
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from urllib.parse import urlparse

from subscription_manager.database import DatabasePool
from subscription_manager.models.subscription import (
    Subscription,
    AddSubscriptionRequest,
    UpdateSubscriptionRequest,
    SubscriptionFilter,
    SubscriptionStats,
)
from subscription_manager.repositories.subscription_repository import SubscriptionRepository
from subscription_manager.repositories.history_repository import HistoryRepository
from subscription_manager.exceptions import SubscriptionError, ErrorCode

logger = logging.getLogger(__name__)


class SubscriptionService:
    """订阅配置管理服务"""

    def __init__(self, db: DatabasePool):
        self.db = db
        self.repository = SubscriptionRepository(db)

    def add_subscription(self, request: AddSubscriptionRequest) -> Subscription:
        """添加订阅"""
        # 验证 URL 格式
        if not self._validate_url(request.url):
            raise SubscriptionError.url_invalid(request.url)

        # 检查 URL 是否已存在
        existing = self.repository.get_by_url(request.url)
        if existing:
            raise SubscriptionError.url_exists(request.url)

        # 生成 URL 哈希
        url_hash = self._generate_url_hash(request.url)

        # 创建订阅对象
        subscription = Subscription(
            url=request.url,
            url_hash=url_hash,
            name=request.name,
            type=request.type,
            update_interval=request.update_interval,
            auto_update=request.auto_update,
            retry_times=request.retry_times,
            timeout=request.timeout,
            user_agent=request.user_agent or "Mozilla/5.0 (compatible; ProxyCenter/1.0)",
            extra_config=request.extra_config,
            remark=request.remark,
        )

        # 保存到数据库
        subscription_id = self.repository.add(subscription)
        subscription.id = subscription_id

        logger.info(f"添加订阅成功: id={subscription_id}, url={request.url}")
        return subscription

    def update_subscription(self, subscription_id: int, request: UpdateSubscriptionRequest) -> Subscription:
        """更新订阅"""
        subscription = self.repository.get_by_id(subscription_id)
        if not subscription:
            raise SubscriptionError.database_error("get", f"订阅不存在: id={subscription_id}")

        # 更新字段
        if request.name is not None:
            subscription.name = request.name
        if request.type is not None:
            subscription.type = request.type
        if request.update_interval is not None:
            subscription.update_interval = request.update_interval
        if request.auto_update is not None:
            subscription.auto_update = request.auto_update
        if request.retry_times is not None:
            subscription.retry_times = request.retry_times
        if request.timeout is not None:
            subscription.timeout = request.timeout
        if request.user_agent is not None:
            subscription.user_agent = request.user_agent
        if request.extra_config is not None:
            subscription.extra_config = request.extra_config
        if request.remark is not None:
            subscription.remark = request.remark

        # 保存更新
        if not self.repository.update(subscription):
            raise SubscriptionError.database_error("update", "更新订阅失败,可能存在并发冲突")

        logger.info(f"更新订阅成功: id={subscription_id}")
        return subscription

    def delete_subscription(self, subscription_id: int) -> bool:
        """删除订阅"""
        subscription = self.repository.get_by_id(subscription_id)
        if not subscription:
            raise SubscriptionError.database_error("get", f"订阅不存在: id={subscription_id}")

        result = self.repository.delete(subscription_id)
        if result:
            logger.info(f"删除订阅成功: id={subscription_id}")
        return result

    def get_subscription(self, subscription_id: int) -> Optional[Subscription]:
        """获取单个订阅"""
        return self.repository.get_by_id(subscription_id)

    def get_subscription_by_url(self, url: str) -> Optional[Subscription]:
        """根据 URL 获取订阅"""
        return self.repository.get_by_url(url)

    def list_subscriptions(self, filter: SubscriptionFilter = None) -> Tuple[List[Subscription], int]:
        """查询订阅列表"""
        return self.repository.list(filter)

    def _validate_url(self, url: str) -> bool:
        """验证 URL 格式"""
        try:
            result = urlparse(url)
            return all([result.scheme in ('http', 'https'), result.netloc])
        except Exception:
            return False

    def _generate_url_hash(self, url: str) -> bytes:
        """生成 URL 的 SHA256 哈希"""
        return hashlib.sha256(url.encode()).digest()

    # 状态管理方法
    def set_status(self, subscription_id: int, status: str, **kwargs) -> bool:
        """设置订阅状态"""
        return self.repository.update_status(subscription_id, status, **kwargs)

    def mark_updating(self, subscription_id: int) -> bool:
        """标记为更新中"""
        return self.set_status(subscription_id, "updating")

    def mark_success(self, subscription_id: int, total_nodes: int = None) -> bool:
        """标记更新成功"""
        now = datetime.now()
        kwargs = {
            "consecutive_fails": 0,
            "last_success_time": now,
            "last_fetch_time": now,
        }
        if total_nodes is not None:
            kwargs["total_nodes"] = total_nodes
        return self.set_status(subscription_id, "active", **kwargs)

    def mark_failed(self, subscription_id: int, reason: str) -> bool:
        """标记更新失败"""
        subscription = self.get_subscription(subscription_id)
        if not subscription:
            return False

        consecutive_fails = subscription.consecutive_fails + 1
        new_status = "error" if consecutive_fails >= 3 else subscription.status

        return self.set_status(
            subscription_id,
            new_status,
            consecutive_fails=consecutive_fails,
            last_fail_time=datetime.now(),
            last_fail_reason=reason,
        )

    def schedule_next_update(self, subscription_id: int, interval: int = None) -> bool:
        """安排下次更新"""
        subscription = self.get_subscription(subscription_id)
        if not subscription:
            return False
        if interval is None:
            interval = subscription.update_interval

        next_time = datetime.now() + timedelta(seconds=interval)
        return self.set_status(subscription_id, subscription.status, next_update_time=next_time)

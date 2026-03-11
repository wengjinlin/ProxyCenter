"""
订阅数据访问层
"""

import logging
from datetime import datetime
from typing import List, Optional, Dict, Any

from subscription_manager.database import DatabasePool
from subscription_manager.models.subscription import Subscription, SubscriptionFilter

logger = logging.getLogger(__name__)


class SubscriptionRepository:
    """订阅数据访问"""

    def __init__(self, db: DatabasePool):
        self.db = db

    def add(self, subscription: Subscription) -> int:
        """添加订阅"""
        sql = """
        INSERT INTO subscriptions (
            url, name, type, status, update_interval, auto_update,
            retry_times, timeout, user_agent, extra_config, remark, next_update_time
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        now = datetime.now()
        params = (
            subscription.url,
            subscription.name,
            subscription.type,
            subscription.status,
            subscription.update_interval,
            subscription.auto_update,
            subscription.retry_times,
            subscription.timeout,
            subscription.user_agent,
            subscription.extra_config,
            subscription.remark,
            now,
        )
        return self.db.insert(sql, params)

    def get_by_id(self, subscription_id: int) -> Optional[Subscription]:
        """根据ID获取订阅"""
        sql = "SELECT * FROM subscriptions WHERE id = %s"
        row = self.db.fetchone(sql, (subscription_id,))
        if row:
            return self._row_to_subscription(row)
        return None

    def get_by_url(self, url: str) -> Optional[Subscription]:
        """根据URL获取订阅"""
        sql = "SELECT * FROM subscriptions WHERE url = %s"
        row = self.db.fetchone(sql, (url,))
        if row:
            return self._row_to_subscription(row)
        return None

    def get_by_url_hash(self, url_hash: bytes) -> Optional[Subscription]:
        """根据URL哈希获取订阅"""
        sql = "SELECT * FROM subscriptions WHERE url_hash = %s"
        row = self.db.fetchone(sql, (url_hash,))
        if row:
            return self._row_to_subscription(row)
        return None

    def update(self, subscription: Subscription) -> bool:
        """更新订阅"""
        sql = """
        UPDATE subscriptions SET
            name = %s, type = %s, status = %s, update_interval = %s,
            auto_update = %s, retry_times = %s, timeout = %s, user_agent = %s,
            total_nodes = %s, fetch_count = %s, fail_count = %s, consecutive_fails = %s,
            last_fetch_time = %s, last_success_time = %s, last_fail_time = %s,
            last_fail_reason = %s, next_update_time = %s, extra_config = %s,
            remark = %s, version = version + 1, updated_at = NOW(3)
        WHERE id = %s AND version = %s
        """
        params = (
            subscription.name,
            subscription.type,
            subscription.status,
            subscription.update_interval,
            subscription.auto_update,
            subscription.retry_times,
            subscription.timeout,
            subscription.user_agent,
            subscription.total_nodes,
            subscription.fetch_count,
            subscription.fail_count,
            subscription.consecutive_fails,
            subscription.last_fetch_time,
            subscription.last_success_time,
            subscription.last_fail_time,
            subscription.last_fail_reason,
            subscription.next_update_time,
            subscription.extra_config,
            subscription.remark,
            subscription.id,
            subscription.version,
        )
        return self.db.execute(sql, params) > 0

    def delete(self, subscription_id: int) -> bool:
        """删除订阅"""
        sql = "DELETE FROM subscriptions WHERE id = %s"
        return self.db.execute(sql, (subscription_id,)) > 0

    def list(self, filter: SubscriptionFilter = None) -> tuple:
        """查询订阅列表"""
        conditions = ["1=1"]
        params = []

        if filter:
            if filter.status:
                conditions.append("status = %s")
                params.append(filter.status)
            if filter.type:
                conditions.append("`type` = %s")
                params.append(filter.type)
            if filter.auto_update is not None:
                conditions.append("auto_update = %s")
                params.append(filter.auto_update)
            if filter.keyword:
                conditions.append("(name LIKE %s OR url LIKE %s OR remark LIKE %s)")
                keyword = f"%{filter.keyword}%"
                params.extend([keyword, keyword, keyword])

        where_clause = " AND ".join(conditions)

        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM subscriptions WHERE {where_clause}"
        count_row = self.db.fetchone(count_sql, tuple(params))
        total = count_row["total"] if count_row else 0

        # 查询列表
        page = filter.page if filter else 1
        page_size = filter.page_size if filter else 20
        offset = (page - 1) * page_size

        list_sql = f"""
        SELECT * FROM subscriptions WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
        """
        params.extend([page_size, offset])
        rows = self.db.fetchall(list_sql, tuple(params))

        subscriptions = [self._row_to_subscription(row) for row in rows]
        return subscriptions, total

    def get_pending_updates(self, batch_size: int = 10) -> List[Subscription]:
        """获取待更新的订阅列表"""
        sql = """
        SELECT * FROM subscriptions
        WHERE status = 'active' AND auto_update = 1
        AND (next_update_time IS NULL OR next_update_time <= NOW(3))
        ORDER BY next_update_time ASC
        LIMIT %s
        """
        rows = self.db.fetchall(sql, (batch_size,))
        return [self._row_to_subscription(row) for row in rows]

    def update_status(self, subscription_id: int, status: str, **kwargs) -> bool:
        """更新订阅状态"""
        set_parts = ["status = %s"]
        params = [status]

        if "consecutive_fails" in kwargs:
            set_parts.append("consecutive_fails = %s")
            params.append(kwargs["consecutive_fails"])
        if "last_fail_reason" in kwargs:
            set_parts.append("last_fail_reason = %s")
            params.append(kwargs["last_fail_reason"])
        if "last_fetch_time" in kwargs:
            set_parts.append("last_fetch_time = %s")
            params.append(kwargs["last_fetch_time"])
        if "last_success_time" in kwargs:
            set_parts.append("last_success_time = %s")
            params.append(kwargs["last_success_time"])
        if "last_fail_time" in kwargs:
            set_parts.append("last_fail_time = %s")
            params.append(kwargs["last_fail_time"])
        if "next_update_time" in kwargs:
            set_parts.append("next_update_time = %s")
            params.append(kwargs["next_update_time"])
        if "fetch_count" in kwargs:
            set_parts.append("fetch_count = %s")
            params.append(kwargs["fetch_count"])
        if "fail_count" in kwargs:
            set_parts.append("fail_count = %s")
            params.append(kwargs["fail_count"])
        if "total_nodes" in kwargs:
            set_parts.append("total_nodes = %s")
            params.append(kwargs["total_nodes"])

        set_parts.append("updated_at = NOW(3)")
        params.append(subscription_id)

        sql = f"UPDATE subscriptions SET {', '.join(set_parts)} WHERE id = %s"
        return self.db.execute(sql, tuple(params)) > 0

    def _row_to_subscription(self, row: Dict[str, Any]) -> Subscription:
        """将数据库行转换为Subscription对象"""
        return Subscription(
            id=row.get("id"),
            url=row.get("url", ""),
            url_hash=row.get("url_hash", b""),
            name=row.get("name", ""),
            type=row.get("type", "auto"),
            status=row.get("status", "active"),
            update_interval=row.get("update_interval", 3600),
            auto_update=row.get("auto_update", True),
            retry_times=row.get("retry_times", 3),
            timeout=row.get("timeout", 30),
            user_agent=row.get("user_agent", ""),
            total_nodes=row.get("total_nodes", 0),
            fetch_count=row.get("fetch_count", 0),
            fail_count=row.get("fail_count", 0),
            consecutive_fails=row.get("consecutive_fails", 0),
            last_fetch_time=row.get("last_fetch_time"),
            last_success_time=row.get("last_success_time"),
            last_fail_time=row.get("last_fail_time"),
            last_fail_reason=row.get("last_fail_reason"),
            next_update_time=row.get("next_update_time"),
            extra_config=row.get("extra_config"),
            remark=row.get("remark"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
            version=row.get("version", 1),
        )

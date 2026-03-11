"""
历史数据访问层
"""

import json
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any

from subscription_manager.database import DatabasePool
from subscription_manager.models.update_result import UpdateResult

logger = logging.getLogger(__name__)


class HistoryRepository:
    """历史数据访问"""

    def __init__(self, db: DatabasePool):
        self.db = db

    def add(self, result: UpdateResult) -> int:
        """添加更新历史记录"""
        sql = """
        INSERT INTO update_history (
            subscription_id, update_id, update_type, status,
            previous_count, current_count, added_count, removed_count, changed_count,
            added_nodes, removed_nodes, changed_nodes,
            fetch_duration_ms, parse_duration_ms, total_duration_ms, data_size_bytes,
            http_status, retry_count, error_code, error_message,
            start_time, end_time
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            result.subscription_id,
            result.id,
            "auto",  # 默认自动更新
            result.status,
            result.previous_count,
            result.current_count,
            result.added_count,
            result.removed_count,
            result.changed_count,
            json.dumps(result.added_nodes) if result.added_nodes else None,
            json.dumps(result.removed_nodes) if result.removed_nodes else None,
            json.dumps(result.changed_nodes) if result.changed_nodes else None,
            result.fetch_duration_ms,
            result.parse_duration_ms,
            result.total_duration_ms,
            result.data_size_bytes,
            result.http_status,
            result.retry_count,
            result.error_code,
            result.error_message,
            result.start_time,
            result.end_time,
        )
        return self.db.insert(sql, params)

    def get_by_subscription(self, subscription_id: int, limit: int = 10) -> List[UpdateResult]:
        """获取订阅的更新历史"""
        sql = """
        SELECT * FROM update_history
        WHERE subscription_id = %s
        ORDER BY start_time DESC
        LIMIT %s
        """
        rows = self.db.fetchall(sql, (subscription_id, limit))
        return [self._row_to_result(row) for row in rows]

    def get_latest(self, subscription_id: int) -> Optional[UpdateResult]:
        """获取订阅的最新更新记录"""
        sql = """
        SELECT * FROM update_history
        WHERE subscription_id = %s
        ORDER BY start_time DESC
        LIMIT 1
        """
        row = self.db.fetchone(sql, (subscription_id,))
        if row:
            return self._row_to_result(row)
        return None

    def get_success_rate(self, subscription_id: int, hours: int = 24) -> float:
        """获取订阅的成功率"""
        sql = """
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success
        FROM update_history
        WHERE subscription_id = %s AND start_time > DATE_SUB(NOW(), INTERVAL %s HOUR)
        """
        row = self.db.fetchone(sql, (subscription_id, hours))
        if row and row["total"] > 0:
            return row["success"] / row["total"]
        return 0.0

    def get_avg_duration(self, subscription_id: int, hours: int = 168) -> float:
        """获取订阅的平均更新耗时"""
        sql = """
        SELECT AVG(total_duration_ms) as avg_duration
        FROM update_history
        WHERE subscription_id = %s AND start_time > DATE_SUB(NOW(), INTERVAL %s HOUR)
        AND total_duration_ms IS NOT NULL
        """
        row = self.db.fetchone(sql, (subscription_id, hours))
        if row and row["avg_duration"]:
            return float(row["avg_duration"])
        return 0.0

    def cleanup_old_records(self, days: int = 90) -> int:
        """清理旧历史记录"""
        sql = """
        DELETE FROM update_history
        WHERE created_at < DATE_SUB(NOW(), INTERVAL %s DAY)
        """
        return self.db.execute(sql, (days,))

    def _row_to_result(self, row: Dict[str, Any]) -> UpdateResult:
        """将数据库行转换为UpdateResult对象"""
        def parse_json_list(data):
            if data is None:
                return []
            if isinstance(data, str):
                return json.loads(data)
            return data

        return UpdateResult(
            id=row.get("update_id", ""),
            subscription_id=row.get("subscription_id", 0),
            status=row.get("status", "failed"),
            previous_count=row.get("previous_count", 0),
            current_count=row.get("current_count", 0),
            added_count=row.get("added_count", 0),
            removed_count=row.get("removed_count", 0),
            changed_count=row.get("changed_count", 0),
            added_nodes=parse_json_list(row.get("added_nodes")),
            removed_nodes=parse_json_list(row.get("removed_nodes")),
            changed_nodes=parse_json_list(row.get("changed_nodes")),
            fetch_duration_ms=row.get("fetch_duration_ms") or 0,
            parse_duration_ms=row.get("parse_duration_ms") or 0,
            total_duration_ms=row.get("total_duration_ms") or 0,
            data_size_bytes=row.get("data_size_bytes") or 0,
            http_status=row.get("http_status"),
            retry_count=row.get("retry_count", 0),
            error_code=row.get("error_code"),
            error_message=row.get("error_message"),
            start_time=row.get("start_time"),
            end_time=row.get("end_time"),
        )

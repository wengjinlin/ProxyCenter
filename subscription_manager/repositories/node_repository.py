"""
节点数据访问层
"""

import json
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any, Set

from subscription_manager.database import DatabasePool
from subscription_manager.models.node import Node, NodeFilter

logger = logging.getLogger(__name__)


class NodeRepository:
    """节点数据访问"""

    def __init__(self, db: DatabasePool):
        self.db = db

    def add(self, node: Node) -> int:
        """添加节点"""
        sql = """
        INSERT INTO nodes (
            node_id, subscription_id, type, name, server, port, config,
            enabled, status, weight, extra, remark
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            node.node_id,
            node.subscription_id,
            node.type,
            node.name,
            node.server,
            node.port,
            json.dumps(node.config),
            node.enabled,
            node.status,
            node.weight,
            json.dumps(node.extra) if node.extra else None,
            node.remark,
        )
        return self.db.insert(sql, params)

    def add_many(self, nodes: List[Node]) -> int:
        """批量添加节点"""
        if not nodes:
            return 0

        sql = """
        INSERT INTO nodes (
            node_id, subscription_id, type, name, server, port, config,
            enabled, status, weight, extra, remark
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params_list = [
            (
                node.node_id,
                node.subscription_id,
                node.type,
                node.name,
                node.server,
                node.port,
                json.dumps(node.config),
                node.enabled,
                node.status,
                node.weight,
                json.dumps(node.extra) if node.extra else None,
                node.remark,
            )
            for node in nodes
        ]
        return self.db.execute_many(sql, params_list)

    def get_by_id(self, node_id: int) -> Optional[Node]:
        """根据ID获取节点"""
        sql = "SELECT * FROM nodes WHERE id = %s AND deleted_at IS NULL"
        row = self.db.fetchone(sql, (node_id,))
        if row:
            return self._row_to_node(row)
        return None

    def get_by_node_id(self, node_id: str) -> Optional[Node]:
        """根据node_id获取节点"""
        sql = "SELECT * FROM nodes WHERE node_id = %s AND deleted_at IS NULL"
        row = self.db.fetchone(sql, (node_id,))
        if row:
            return self._row_to_node(row)
        return None

    def get_by_subscription(self, subscription_id: int, include_deleted: bool = False) -> List[Node]:
        """获取订阅下的所有节点"""
        if include_deleted:
            sql = "SELECT * FROM nodes WHERE subscription_id = %s ORDER BY created_at"
        else:
            sql = "SELECT * FROM nodes WHERE subscription_id = %s AND deleted_at IS NULL ORDER BY created_at"
        rows = self.db.fetchall(sql, (subscription_id,))
        return [self._row_to_node(row) for row in rows]

    def get_node_ids_by_subscription(self, subscription_id: int) -> Set[str]:
        """获取订阅下所有节点的node_id集合"""
        sql = "SELECT node_id FROM nodes WHERE subscription_id = %s AND deleted_at IS NULL"
        rows = self.db.fetchall(sql, (subscription_id,))
        return {row["node_id"] for row in rows}

    def update(self, node: Node) -> bool:
        """更新节点"""
        sql = """
        UPDATE nodes SET
            name = %s, config = %s, enabled = %s, status = %s, weight = %s,
            latency = %s, speed = %s, loss_rate = %s, extra = %s, remark = %s,
            version = version + 1, updated_at = NOW(3)
        WHERE id = %s AND version = %s
        """
        params = (
            node.name,
            json.dumps(node.config),
            node.enabled,
            node.status,
            node.weight,
            node.latency,
            node.speed,
            node.loss_rate,
            json.dumps(node.extra) if node.extra else None,
            node.remark,
            node.id,
            node.version,
        )
        return self.db.execute(sql, params) > 0

    def update_config(self, node_id: str, config: dict) -> bool:
        """更新节点配置"""
        sql = """
        UPDATE nodes SET config = %s, version = version + 1, updated_at = NOW(3)
        WHERE node_id = %s AND deleted_at IS NULL
        """
        return self.db.execute(sql, (json.dumps(config), node_id)) > 0

    def set_enabled(self, node_id: str, enabled: bool) -> bool:
        """设置节点启用状态"""
        sql = """
        UPDATE nodes SET enabled = %s, updated_at = NOW(3)
        WHERE node_id = %s AND deleted_at IS NULL
        """
        return self.db.execute(sql, (enabled, node_id)) > 0

    def soft_delete(self, node_ids: List[str], subscription_id: int) -> int:
        """软删除节点"""
        if not node_ids:
            return 0
        placeholders = ", ".join(["%s"] * len(node_ids))
        sql = f"""
        UPDATE nodes SET deleted_at = NOW(3)
        WHERE subscription_id = %s AND node_id IN ({placeholders}) AND deleted_at IS NULL
        """
        params = [subscription_id] + list(node_ids)
        return self.db.execute(sql, tuple(params))

    def hard_delete(self, node_ids: List[str], subscription_id: int) -> int:
        """硬删除节点"""
        if not node_ids:
            return 0
        placeholders = ", ".join(["%s"] * len(node_ids))
        sql = f"DELETE FROM nodes WHERE subscription_id = %s AND node_id IN ({placeholders})"
        params = [subscription_id] + list(node_ids)
        return self.db.execute(sql, tuple(params))

    def restore(self, node_ids: List[str], subscription_id: int) -> int:
        """恢复软删除的节点"""
        if not node_ids:
            return 0
        placeholders = ", ".join(["%s"] * len(node_ids))
        sql = f"""
        UPDATE nodes SET deleted_at = NULL
        WHERE subscription_id = %s AND node_id IN ({placeholders})
        """
        params = [subscription_id] + list(node_ids)
        return self.db.execute(sql, tuple(params))

    def list(self, filter: NodeFilter = None) -> List[Node]:
        """查询节点列表"""
        conditions = ["deleted_at IS NULL"]
        params = []

        if filter:
            if filter.subscription_id:
                conditions.append("subscription_id = %s")
                params.append(filter.subscription_id)
            if filter.type:
                conditions.append("`type` = %s")
                params.append(filter.type)
            if filter.enabled is not None:
                conditions.append("enabled = %s")
                params.append(filter.enabled)
            if filter.status:
                conditions.append("status = %s")
                params.append(filter.status)
            if filter.keyword:
                conditions.append("(name LIKE %s OR server LIKE %s OR remark LIKE %s)")
                keyword = f"%{filter.keyword}%"
                params.extend([keyword, keyword, keyword])

        where_clause = " AND ".join(conditions)
        page = filter.page if filter else 1
        page_size = filter.page_size if filter else 100
        offset = (page - 1) * page_size

        sql = f"""
        SELECT * FROM nodes WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT %s OFFSET %s
        """
        params.extend([page_size, offset])
        rows = self.db.fetchall(sql, tuple(params))
        return [self._row_to_node(row) for row in rows]

    def get_by_type(self, node_type: str) -> List[Node]:
        """按类型获取节点"""
        sql = """
        SELECT * FROM nodes WHERE `type` = %s AND deleted_at IS NULL AND enabled = 1
        ORDER BY weight DESC, latency ASC
        """
        rows = self.db.fetchall(sql, (node_type,))
        return [self._row_to_node(row) for row in rows]

    def count_by_subscription(self, subscription_id: int) -> int:
        """统计订阅下的节点数量"""
        sql = "SELECT COUNT(*) as count FROM nodes WHERE subscription_id = %s AND deleted_at IS NULL"
        row = self.db.fetchone(sql, (subscription_id,))
        return row["count"] if row else 0

    def _row_to_node(self, row: Dict[str, Any]) -> Node:
        """将数据库行转换为Node对象"""
        config = row.get("config")
        if isinstance(config, str):
            config = json.loads(config)

        extra = row.get("extra")
        if isinstance(extra, str):
            extra = json.loads(extra)

        return Node(
            id=row.get("id"),
            node_id=row.get("node_id", ""),
            subscription_id=row.get("subscription_id", 0),
            group_id=row.get("group_id"),
            type=row.get("type", ""),
            name=row.get("name", ""),
            server=row.get("server", ""),
            port=row.get("port", 0),
            config=config or {},
            enabled=row.get("enabled", True),
            status=row.get("status", "unknown"),
            weight=row.get("weight", 1),
            latency=row.get("latency"),
            speed=row.get("speed"),
            loss_rate=row.get("loss_rate"),
            last_check_time=row.get("last_check_time"),
            upload_total=row.get("upload_total", 0),
            download_total=row.get("download_total", 0),
            last_used_time=row.get("last_used_time"),
            country=row.get("country"),
            region=row.get("region"),
            city=row.get("city"),
            isp=row.get("isp"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
            deleted_at=row.get("deleted_at"),
            extra=extra,
            remark=row.get("remark"),
            version=row.get("version", 1),
        )

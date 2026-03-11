"""
节点存储服务
"""

import json
import logging
from datetime import datetime
from typing import List, Set, Tuple

from subscription_manager.database import DatabasePool
from subscription_manager.models.node import Node
from subscription_manager.models.update_result import UpdateResult
from subscription_manager.repositories.node_repository import NodeRepository
from subscription_manager.repositories.history_repository import HistoryRepository

logger = logging.getLogger(__name__)


class NodeService:
    """节点存储服务"""

    def __init__(self, db: DatabasePool):
        self.db = db
        self.node_repo = NodeRepository(db)
        self.history_repo = HistoryRepository(db)

    def sync_nodes(self, subscription_id: int, new_nodes: List[Node]) -> UpdateResult:
        """同步节点（增量更新）"""
        import uuid

        update_id = f"update_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        start_time = datetime.now()

        # 获取现有节点
        existing_nodes = self.node_repo.get_by_subscription(subscription_id)
        existing_map = {n.node_id: n for n in existing_nodes}

        # 计算变更
        new_node_ids = {n.node_id for n in new_nodes}
        existing_node_ids = set(existing_map.keys())

        added_ids = new_node_ids - existing_node_ids
        removed_ids = existing_node_ids - new_node_ids
        common_ids = new_node_ids & existing_node_ids

        # 检测变更的节点
        changed_ids = set()
        for node_id in common_ids:
            new_node = next(n for n in new_nodes if n.node_id == node_id)
            existing_node = existing_map[node_id]
            if json.dumps(new_node.config, sort_keys=True) != json.dumps(existing_node.config, sort_keys=True):
                changed_ids.add(node_id)

        # 执行变更
        added_nodes = [n for n in new_nodes if n.node_id in added_ids]
        removed_nodes = [n for n in existing_nodes if n.node_id in removed_ids]

        # 批量添加新节点
        if added_nodes:
            self.node_repo.add_many(added_nodes)
            logger.info(f"新增 {len(added_nodes)} 个节点")

        # 软删除移除的节点
        if removed_ids:
            self.node_repo.soft_delete(list(removed_ids), subscription_id)
            logger.info(f"软删除 {len(removed_ids)} 个节点")

        # 更新变更的节点
        for node_id in changed_ids:
            new_node = next(n for n in new_nodes if n.node_id == node_id)
            existing = existing_map[node_id]
            existing.config = new_node.config
            existing.name = new_node.name
            self.node_repo.update(existing)
        if changed_ids:
            logger.info(f"更新 {len(changed_ids)} 个节点")

        # 更新订阅统计
        current_count = len(new_nodes) - len(removed_ids) + len(added_ids)

        end_time = datetime.now()

        # 创建更新结果
        result = UpdateResult(
            id=update_id,
            subscription_id=subscription_id,
            status="success" if not removed_ids or added_nodes else "partial",
            previous_count=len(existing_nodes),
            current_count=len(new_nodes),
            added_count=len(added_ids),
            removed_count=len(removed_ids),
            changed_count=len(changed_ids),
            added_nodes=list(added_ids),
            removed_nodes=list(removed_ids),
            changed_nodes=list(changed_ids),
            start_time=start_time,
            end_time=end_time,
            total_duration_ms=int((end_time - start_time).total_seconds() * 1000),
        )

        # 记录更新历史
        self.history_repo.add(result)

        return result

    def enable_node(self, node_id: str) -> bool:
        """启用节点"""
        return self.node_repo.set_enabled(node_id, True)

    def disable_node(self, node_id: str) -> bool:
        """禁用节点"""
        return self.node_repo.set_enabled(node_id, False)

    def update_node_config(self, node_id: str, config: dict) -> bool:
        """更新节点配置"""
        return self.node_repo.update_config(node_id, config)

    def get_nodes(self, subscription_id: int, include_deleted: bool = False) -> List[Node]:
        """获取订阅下的节点"""
        return self.node_repo.get_by_subscription(subscription_id, include_deleted)

    def get_node(self, node_id: str) -> Node:
        """获取单个节点"""
        return self.node_repo.get_by_node_id(node_id)

    def get_all_nodes(self, node_type: str = None, enabled_only: bool = True) -> List[Node]:
        """获取所有节点"""
        if node_type:
            return self.node_repo.get_by_type(node_type)

        from subscription_manager.models.node import NodeFilter
        filter = NodeFilter()
        if enabled_only:
            filter.enabled = True
        return self.node_repo.list(filter)

    def count_nodes(self, subscription_id: int) -> int:
        """统计节点数量"""
        return self.node_repo.count_by_subscription(subscription_id)

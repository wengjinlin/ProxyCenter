"""
解析器基类和协议定义
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Protocol

from subscription_manager.models.node import Node


@dataclass
class ParseResult:
    """解析结果"""
    success: bool
    nodes: List[Node]
    total_nodes: int = 0
    parse_duration_ms: int = 0
    errors: List[str] = None
    format_detected: str = ""

    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        self.total_nodes = len(self.nodes)


class ParserStrategy(Protocol):
    """解析器策略协议"""

    def can_parse(self, content: str) -> bool:
        """检查是否能解析此内容"""
        ...

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析内容返回节点列表"""
        ...


class BaseParser(ABC):
    """解析器基类"""

    @abstractmethod
    def can_parse(self, content: str) -> bool:
        """检查是否能解析此内容"""
        pass

    @abstractmethod
    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析内容返回节点列表"""
        pass

    def _create_node(
        self,
        subscription_id: int,
        node_type: str,
        name: str,
        server: str,
        port: int,
        config: dict,
    ) -> Node:
        """创建节点对象"""
        from subscription_manager.utils import generate_node_id, sanitize_name

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type=node_type,
            name=sanitize_name(name),
            server=server,
            port=port,
            config=config,
            enabled=True,
            status="unknown",
            weight=1,
        )

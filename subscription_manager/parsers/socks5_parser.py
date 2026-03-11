"""
SOCKS5 协议解析器
"""

import logging
from typing import List
from urllib.parse import urlparse, unquote

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class SOCKS5UriParser(BaseParser):
    """SOCKS5 URI 解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 socks5:// 链接"""
        content = content.strip()
        return content.startswith('socks5://') or content.startswith('socks://')

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 socks5:// 链接"""
        nodes = []
        content = content.strip()

        lines = content.split('\n') if '\n' in content else [content]

        for line in lines:
            line = line.strip()
            if not (line.startswith('socks5://') or line.startswith('socks://')):
                continue

            try:
                node = self._parse_single(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析 socks5:// 链接失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_single(self, line: str, subscription_id: int) -> Node:
        """解析单个 socks5:// 链接"""
        # 格式: socks5://username:password@server:port#name

        # 提取节点名称
        name = ""
        if '#' in line:
            line, name = line.rsplit('#', 1)
            name = unquote(name)

        # 解析 URL
        parsed = urlparse(line)

        server = parsed.hostname or ''
        port = parsed.port or 1080
        username = parsed.username or ''
        password = parsed.password or ''

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type='socks5',
            name=sanitize_name(name) or f'SOCKS5-{server}',
            server=server,
            port=port,
            config={
                'username': username,
                'password': password,
                'tls': False,
            },
            enabled=True,
            status='unknown',
        )

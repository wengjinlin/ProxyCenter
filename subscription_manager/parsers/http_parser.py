"""
HTTP 代理协议解析器
"""

import logging
from typing import List
from urllib.parse import urlparse, unquote

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class HTTPUriParser(BaseParser):
    """HTTP 代理 URI 解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 http 代理链接"""
        content = content.strip()
        # 注意: 需要区分普通 http 网址和 http 代理
        # http 代理链接通常格式为 http://user:pass@server:port
        if content.startswith('http://'):
            # 检查是否像代理链接（包含认证信息或端口不是80）
            try:
                parsed = urlparse(content)
                # 如果有用户名密码或者端口不是80/443，可能是代理
                if parsed.username or parsed.port not in (None, 80, 443):
                    return True
                # 如果路径为空或只有 /，可能是代理
                if parsed.path in ('', '/'):
                    return True
            except Exception:
                pass
        return False

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 http:// 代理链接"""
        nodes = []
        content = content.strip()

        lines = content.split('\n') if '\n' in content else [content]

        for line in lines:
            line = line.strip()
            if not line.startswith('http://'):
                continue

            try:
                node = self._parse_single(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析 http:// 代理链接失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_single(self, line: str, subscription_id: int) -> Node:
        """解析单个 http:// 代理链接"""
        # 格式: http://username:password@server:port#name

        # 提取节点名称
        name = ""
        if '#' in line:
            line, name = line.rsplit('#', 1)
            name = unquote(name)

        # 解析 URL
        parsed = urlparse(line)

        server = parsed.hostname or ''
        port = parsed.port or 80
        username = parsed.username or ''
        password = parsed.password or ''

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type='http',
            name=sanitize_name(name) or f'HTTP-{server}',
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

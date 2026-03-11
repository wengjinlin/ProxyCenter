"""
Trojan 协议解析器
"""

import logging
from typing import List
from urllib.parse import urlparse, parse_qs, unquote

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class TrojanUriParser(BaseParser):
    """Trojan URI 解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 trojan:// 链接"""
        content = content.strip()
        return content.startswith('trojan://')

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 trojan:// 链接"""
        nodes = []
        content = content.strip()

        lines = content.split('\n') if '\n' in content else [content]

        for line in lines:
            line = line.strip()
            if not line.startswith('trojan://'):
                continue

            try:
                node = self._parse_single(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析 trojan:// 链接失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_single(self, line: str, subscription_id: int) -> Node:
        """解析单个 trojan:// 链接"""
        # 格式: trojan://password@server:port?sni=xxx&type=xxx#name

        # 提取节点名称
        name = ""
        if '#' in line:
            line, name = line.rsplit('#', 1)
            name = unquote(name)

        # 解析 URL
        parsed = urlparse(line)

        password = parsed.username or ''
        server = parsed.hostname or ''
        port = parsed.port or 443

        # 解析参数
        params = parse_qs(parsed.query)

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type='trojan',
            name=sanitize_name(name) or f'Trojan-{server}',
            server=server,
            port=port,
            config={
                'password': password,
                'sni': params.get('sni', [''])[0],
                'type': params.get('type', ['tcp'])[0],
                'host': params.get('host', [''])[0],
                'path': params.get('path', [''])[0],
                'security': params.get('security', ['tls'])[0],
                'allowInsecure': params.get('allowInsecure', ['0'])[0] == '1',
                'skip_cert_verify': params.get('skip-cert-verify', ['0'])[0] == '1',
            },
            enabled=True,
            status='unknown',
        )

"""
VMess 协议解析器
"""

import base64
import json
import logging
from typing import List
from urllib.parse import urlparse, parse_qs, unquote

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class VMessUriParser(BaseParser):
    """VMess URI 解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 vmess:// 链接"""
        content = content.strip()
        return content.startswith('vmess://')

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 vmess:// 链接"""
        nodes = []
        content = content.strip()

        lines = content.split('\n') if '\n' in content else [content]

        for line in lines:
            line = line.strip()
            if not line.startswith('vmess://'):
                continue

            try:
                node = self._parse_single(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析 vmess:// 链接失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_single(self, line: str, subscription_id: int) -> Node:
        """解析单个 vmess:// 链接"""
        # 格式: vmess://BASE64_JSON
        # JSON 结构: {v, ps, add, port, id, aid, net, type, host, path, tls, sni, ...}

        # 移除 vmess:// 前缀
        encoded = line[8:]

        # Base64 解码
        try:
            padding = 4 - len(encoded) % 4
            if padding != 4:
                encoded += '=' * padding
            decoded = base64.urlsafe_b64decode(encoded).decode('utf-8')
            config = json.loads(decoded)
        except Exception as e:
            logger.error(f"VMess Base64 解码失败: {e}")
            return None

        server = config.get('add', config.get('host', ''))
        port = int(config.get('port', 443))
        name = config.get('ps', config.get('remarks', ''))

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type='vmess',
            name=sanitize_name(name) or f'VMess-{server}',
            server=server,
            port=port,
            config={
                'uuid': config.get('id', ''),
                'alterId': int(config.get('aid', 0)),
                'security': config.get('scy', 'auto'),
                'network': config.get('net', 'tcp'),
                'type': config.get('type', 'none'),
                'host': config.get('host', ''),
                'path': config.get('path', ''),
                'tls': config.get('tls', ''),
                'sni': config.get('sni', ''),
                'ws_headers': {
                    'Host': config.get('host', '')
                } if config.get('host') else {},
                'ws_path': config.get('path', ''),
            },
            enabled=True,
            status='unknown',
        )

"""
VLESS 协议解析器
"""

import logging
from typing import List
from urllib.parse import urlparse, parse_qs, unquote

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class VLESSUriParser(BaseParser):
    """VLESS URI 解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 vless:// 链接"""
        content = content.strip()
        return content.startswith('vless://')

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 vless:// 链接"""
        nodes = []
        content = content.strip()

        lines = content.split('\n') if '\n' in content else [content]

        for line in lines:
            line = line.strip()
            if not line.startswith('vless://'):
                continue

            try:
                node = self._parse_single(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析 vless:// 链接失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_single(self, line: str, subscription_id: int) -> Node:
        """解析单个 vless:// 链接"""
        # 格式: vless://uuid@server:port?type=xxx&security=xxx&sni=xxx#name

        # 提取节点名称
        name = ""
        if '#' in line:
            line, name = line.rsplit('#', 1)
            name = unquote(name)

        # 移除 vless:// 前缀
        line = line[8:]

        # 解析 URL
        if '@' not in line:
            return None

        uuid, server_part = line.split('@', 1)

        # 分离参数
        if '?' in server_part:
            server_port, params_str = server_part.split('?', 1)
            params = parse_qs(params_str)
        else:
            server_port = server_part
            params = {}

        # 解析服务器和端口
        if ':' in server_port:
            server, port_str = server_port.rsplit(':', 1)
            port = int(port_str)
        else:
            return None

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type='vless',
            name=sanitize_name(name) or f'VLESS-{server}',
            server=server,
            port=port,
            config={
                'uuid': uuid,
                'flow': params.get('flow', [''])[0],
                'security': params.get('security', [''])[0],
                'type': params.get('type', ['tcp'])[0],
                'host': params.get('host', [''])[0],
                'path': params.get('path', [''])[0],
                'sni': params.get('sni', [''])[0],
                'fp': params.get('fp', [''])[0],
                'pbk': params.get('pbk', [''])[0],
                'sid': params.get('sid', [''])[0],
                'spx': params.get('spx', [''])[0],
            },
            enabled=True,
            status='unknown',
        )

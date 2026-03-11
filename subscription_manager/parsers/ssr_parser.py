"""
ShadowsocksR 协议解析器
"""

import base64
import logging
from typing import List
from urllib.parse import unquote

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class SSRUriParser(BaseParser):
    """ShadowsocksR URI 解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 ssr:// 链接"""
        content = content.strip()
        return content.startswith('ssr://')

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 ssr:// 链接"""
        nodes = []
        content = content.strip()

        lines = content.split('\n') if '\n' in content else [content]

        for line in lines:
            line = line.strip()
            if not line.startswith('ssr://'):
                continue

            try:
                node = self._parse_single(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析 ssr:// 链接失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_single(self, line: str, subscription_id: int) -> Node:
        """解析单个 ssr:// 链接"""
        # 格式: ssr://BASE64(server:port:protocol:method:obfs:password_base64/?params)
        # 其中 password_base64 是 base64 编码的密码

        # 移除 ssr:// 前缀
        encoded = line[6:]

        # Base64 解码
        try:
            # 添加填充
            padding = 4 - len(encoded) % 4
            if padding != 4:
                encoded += '=' * padding
            decoded = base64.urlsafe_b64decode(encoded).decode('utf-8')
        except Exception as e:
            logger.error(f"SSR Base64 解码失败: {e}")
            return None

        # 分离参数
        if '/?' in decoded:
            main_part, params_part = decoded.split('/?', 1)
        else:
            main_part = decoded
            params_part = ''

        # 解析主要部分
        parts = main_part.split(':')
        if len(parts) < 6:
            return None

        server = parts[0]
        port = int(parts[1])
        protocol = parts[2]
        method = parts[3]
        obfs = parts[4]
        password_base64 = parts[5]

        # 解码密码
        try:
            padding = 4 - len(password_base64) % 4
            if padding != 4:
                password_base64 += '=' * padding
            password = base64.urlsafe_b64decode(password_base64).decode('utf-8')
        except Exception:
            password = password_base64

        # 解析参数
        name = ''
        obfs_param = ''
        protocol_param = ''

        if params_part:
            param_pairs = params_part.split('&')
            for pair in param_pairs:
                if '=' in pair:
                    key, value = pair.split('=', 1)
                    if key == 'remarks':
                        try:
                            name = base64.urlsafe_b64decode(value + '==').decode('utf-8')
                        except Exception:
                            name = unquote(value)
                    elif key == 'obfsparam':
                        try:
                            obfs_param = base64.urlsafe_b64decode(value + '==').decode('utf-8')
                        except Exception:
                            obfs_param = value
                    elif key == 'protoparam':
                        try:
                            protocol_param = base64.urlsafe_b64decode(value + '==').decode('utf-8')
                        except Exception:
                            protocol_param = value

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type='ssr',
            name=sanitize_name(name) or f'SSR-{server}',
            server=server,
            port=port,
            config={
                'method': method,
                'password': password,
                'protocol': protocol,
                'protocol_param': protocol_param,
                'obfs': obfs,
                'obfs_param': obfs_param,
            },
            enabled=True,
            status='unknown',
        )

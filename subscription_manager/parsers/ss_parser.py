"""
Shadowsocks 协议解析器
"""

import base64
import logging
from typing import List
from urllib.parse import urlparse, parse_qs, unquote

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class SSUriParser(BaseParser):
    """Shadowsocks URI 解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 ss:// 链接"""
        content = content.strip()
        return content.startswith('ss://')

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 ss:// 链接"""
        nodes = []
        content = content.strip()

        # 处理多个链接（换行分隔）
        lines = content.split('\n') if '\n' in content else [content]

        for line in lines:
            line = line.strip()
            if not line.startswith('ss://'):
                continue

            try:
                node = self._parse_single(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析 ss:// 链接失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_single(self, line: str, subscription_id: int) -> Node:
        """解析单个 ss:// 链接"""
        # 格式: ss://BASE64@server:port#name 或 ss://BASE64#name
        # 或 SIP002: ss://method:password@server:port#name

        # 提取节点名称
        name = ""
        if '#' in line:
            line, name = line.rsplit('#', 1)
            name = unquote(name)

        # 移除 ss:// 前缀
        line = line[5:]

        # 尝试 SIP002 格式 (method:password@server:port)
        if '@' in line:
            userinfo, server_part = line.rsplit('@', 1)
            if ':' in userinfo:
                method, password = userinfo.split(':', 1)
            else:
                # Base64 编码的 userinfo
                try:
                    decoded = base64.urlsafe_b64decode(userinfo + '==').decode('utf-8')
                    method, password = decoded.split(':', 1)
                except Exception:
                    method, password = '', ''
        else:
            # 旧格式: Base64(method:password@server:port)
            try:
                decoded = base64.urlsafe_b64decode(line + '==').decode('utf-8')
                if '@' in decoded:
                    userinfo, server_part = decoded.rsplit('@', 1)
                    method, password = userinfo.split(':', 1)
                else:
                    return None
            except Exception:
                return None

        # 解析服务器和端口
        if ':' in server_part:
            server, port_str = server_part.rsplit(':', 1)
            # 处理可能存在的额外参数
            if '?' in port_str:
                port_str = port_str.split('?')[0]
            port = int(port_str)
        else:
            return None

        # 提取插件参数
        plugin = ''
        plugin_opts = {}
        if '?' in line:
            params = parse_qs(line.split('?')[1])
            plugin = params.get('plugin', [''])[0]
            # 解析插件选项

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type='ss',
            name=sanitize_name(name) or f'SS-{server}',
            server=server,
            port=port,
            config={
                'method': method,
                'password': password,
                'plugin': plugin,
                'plugin_opts': plugin_opts,
            },
            enabled=True,
            status='unknown',
        )

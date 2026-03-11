"""
Clash YAML 配置解析器
"""

import logging
from typing import List

import yaml

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class ClashParser(BaseParser):
    """Clash YAML 配置解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 Clash YAML 格式"""
        content = content.strip()
        if not content:
            return False
        # 检查是否包含 proxies 字段
        try:
            data = yaml.safe_load(content)
            return isinstance(data, dict) and 'proxies' in data
        except Exception:
            return False

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 Clash YAML 配置"""
        nodes = []

        try:
            data = yaml.safe_load(content)
        except Exception as e:
            logger.error(f"YAML 解析失败: {e}")
            return nodes

        proxies = data.get('proxies', [])
        if not proxies:
            return nodes

        for proxy in proxies:
            try:
                node = self._parse_proxy(proxy, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析代理失败: {proxy.get('name', 'unknown')}, error={e}")

        return nodes

    def _parse_proxy(self, proxy: dict, subscription_id: int) -> Node:
        """解析单个代理配置"""
        proxy_type = proxy.get('type', '').lower()
        name = sanitize_name(proxy.get('name', '未命名节点'))
        server = proxy.get('server', '')
        port = int(proxy.get('port', 0))

        if not server or not port:
            return None

        config = {}
        node_type = proxy_type

        if proxy_type == 'ss':
            config = {
                'method': proxy.get('cipher', proxy.get('method', '')),
                'password': proxy.get('password', ''),
                'plugin': proxy.get('plugin', ''),
                'plugin_opts': proxy.get('plugin-opts', {}),
            }
        elif proxy_type == 'ssr':
            config = {
                'method': proxy.get('cipher', ''),
                'password': proxy.get('password', ''),
                'obfs': proxy.get('obfs', ''),
                'obfs_param': proxy.get('obfs-param', ''),
                'protocol': proxy.get('protocol', ''),
                'protocol_param': proxy.get('protocol-param', ''),
            }
        elif proxy_type == 'vmess':
            config = {
                'uuid': proxy.get('uuid', ''),
                'alterId': int(proxy.get('alterId', 0)),
                'security': proxy.get('cipher', 'auto'),
                'network': proxy.get('network', 'tcp'),
                'tls': proxy.get('tls', False),
                'ws_path': proxy.get('ws-path', ''),
                'ws_headers': proxy.get('ws-headers', {}),
                'servername': proxy.get('servername', ''),
            }
        elif proxy_type == 'socks5':
            config = {
                'username': proxy.get('username', ''),
                'password': proxy.get('password', ''),
                'tls': proxy.get('tls', False),
            }
        elif proxy_type == 'http':
            config = {
                'username': proxy.get('username', ''),
                'password': proxy.get('password', ''),
                'tls': proxy.get('tls', False),
            }
        elif proxy_type == 'trojan':
            config = {
                'password': proxy.get('password', ''),
                'sni': proxy.get('sni', ''),
                'skip_cert_verify': proxy.get('skip-cert-verify', False),
            }
        else:
            # 未知类型，保存原始配置
            config = {k: v for k, v in proxy.items() if k not in ['type', 'name', 'server', 'port']}

        node_id = generate_node_id(subscription_id, server, port)

        return Node(
            node_id=node_id,
            subscription_id=subscription_id,
            type=node_type,
            name=name,
            server=server,
            port=port,
            config=config,
            enabled=True,
            status='unknown',
        )

"""
Base64 订阅解析器
"""

import base64
import logging
from typing import List

from subscription_manager.parsers.base import BaseParser
from subscription_manager.models.node import Node
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class Base64Parser(BaseParser):
    """Base64 编码的订阅解析器"""

    def can_parse(self, content: str) -> bool:
        """检查是否为 Base64 编码"""
        content = content.strip()
        # 检查是否看起来像 Base64
        if not content:
            return False
        # Base64 通常不包含大量空白和换行
        if '\n' in content[:100] and not content.startswith('ss://'):
            return False
        # 尝试解码
        try:
            decoded = base64.b64decode(content).decode('utf-8')
            # 检查解码后是否包含代理链接
            return any(proto in decoded for proto in ['ss://', 'vmess://', 'vless://', 'trojan://', 'ssr://'])
        except Exception:
            return False

    def parse(self, content: str, subscription_id: int) -> List[Node]:
        """解析 Base64 编码的订阅内容"""
        nodes = []
        content = content.strip()

        try:
            # Base64 解码
            decoded = base64.b64decode(content).decode('utf-8')
        except Exception as e:
            logger.error(f"Base64 解码失败: {e}")
            return nodes

        # 逐行解析
        lines = decoded.strip().split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue

            try:
                node = self._parse_line(line, subscription_id)
                if node:
                    nodes.append(node)
            except Exception as e:
                logger.warning(f"解析行失败: {line[:50]}..., error={e}")

        return nodes

    def _parse_line(self, line: str, subscription_id: int) -> Node:
        """解析单行代理链接"""
        if line.startswith('ss://'):
            return self._parse_ss(line, subscription_id)
        elif line.startswith('ssr://'):
            return self._parse_ssr(line, subscription_id)
        elif line.startswith('vmess://'):
            return self._parse_vmess(line, subscription_id)
        elif line.startswith('vless://'):
            return self._parse_vless(line, subscription_id)
        elif line.startswith('trojan://'):
            return self._parse_trojan(line, subscription_id)
        return None

    def _parse_ss(self, line: str, subscription_id: int) -> Node:
        """解析 ss:// 链接"""
        from subscription_manager.parsers.ss_parser import SSUriParser
        return SSUriParser().parse(line, subscription_id)[0] if SSUriParser().can_parse(line) else None

    def _parse_ssr(self, line: str, subscription_id: int) -> Node:
        """解析 ssr:// 链接"""
        from subscription_manager.parsers.ssr_parser import SSRUriParser
        return SSRUriParser().parse(line, subscription_id)[0] if SSRUriParser().can_parse(line) else None

    def _parse_vmess(self, line: str, subscription_id: int) -> Node:
        """解析 vmess:// 链接"""
        from subscription_manager.parsers.vmess_parser import VMessUriParser
        return VMessUriParser().parse(line, subscription_id)[0] if VMessUriParser().can_parse(line) else None

    def _parse_vless(self, line: str, subscription_id: int) -> Node:
        """解析 vless:// 链接"""
        from subscription_manager.parsers.vless_parser import VLESSUriParser
        return VLESSUriParser().parse(line, subscription_id)[0] if VLESSUriParser().can_parse(line) else None

    def _parse_trojan(self, line: str, subscription_id: int) -> Node:
        """解析 trojan:// 链接"""
        from subscription_manager.parsers.trojan_parser import TrojanUriParser
        return TrojanUriParser().parse(line, subscription_id)[0] if TrojanUriParser().can_parse(line) else None

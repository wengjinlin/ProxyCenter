"""
格式自动检测器
"""

import base64
from typing import List, Optional, Type

from subscription_manager.parsers.base import ParserStrategy
from subscription_manager.parsers.ss_parser import SSUriParser
from subscription_manager.parsers.ssr_parser import SSRUriParser
from subscription_manager.parsers.vmess_parser import VMessUriParser
from subscription_manager.parsers.vless_parser import VLESSUriParser
from subscription_manager.parsers.trojan_parser import TrojanUriParser
from subscription_manager.parsers.socks5_parser import SOCKS5UriParser
from subscription_manager.parsers.http_parser import HTTPUriParser
from subscription_manager.parsers.clash_parser import ClashParser
from subscription_manager.parsers.base64_parser import Base64Parser


class FormatDetector:
    """格式自动检测器"""

    def __init__(self):
        self._parsers: List[ParserStrategy] = [
            # 检测顺序很重要
            Base64Parser(),      # 先尝试 Base64 解码
            ClashParser(),       # Clash YAML 格式
            SSUriParser(),       # ss:// 单链接
            SSRUriParser(),      # ssr:// 单链接
            VMessUriParser(),    # vmess:// 单链接
            VLESSUriParser(),    # vless:// 单链接
            TrojanUriParser(),   # trojan:// 单链接
            SOCKS5UriParser(),   # socks5:// 单链接
            HTTPUriParser(),     # http:// 代理链接
        ]

    def detect(self, content: str) -> Optional[ParserStrategy]:
        """检测内容格式并返回对应的解析器"""
        content = content.strip()

        for parser in self._parsers:
            try:
                if parser.can_parse(content):
                    return parser
            except Exception:
                continue

        return None

    def get_all_parsers(self) -> List[ParserStrategy]:
        """获取所有解析器"""
        return self._parsers.copy()

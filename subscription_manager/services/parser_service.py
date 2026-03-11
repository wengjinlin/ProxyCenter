"""
解析服务
"""

import base64
import logging
import time
from typing import List, Optional

from subscription_manager.models.node import Node
from subscription_manager.models.config import Config
from subscription_manager.parsers.base import ParseResult
from subscription_manager.parsers.detector import FormatDetector
from subscription_manager.utils import generate_node_id, sanitize_name

logger = logging.getLogger(__name__)


class ParserService:
    """解析服务"""

    def __init__(self, config: Config):
        self.config = config
        self.detector = FormatDetector()

    def parse(self, content: bytes, subscription_id: int) -> ParseResult:
        """解析订阅内容"""
        start_time = time.time()
        errors = []

        # 尝试解码为字符串
        try:
            text_content = content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                text_content = content.decode('latin-1')
            except Exception as e:
                return ParseResult(
                    success=False,
                    nodes=[],
                    errors=[f"无法解码内容: {str(e)}"],
                )

        # 检测格式
        parser = self.detector.detect(text_content)
        if not parser:
            return ParseResult(
                success=False,
                nodes=[],
                errors=["无法识别订阅格式"],
            )

        format_name = parser.__class__.__name__
        logger.info(f"检测到格式: {format_name}")

        # 解析节点
        try:
            nodes = parser.parse(text_content, subscription_id)
        except Exception as e:
            logger.error(f"解析失败: {e}")
            return ParseResult(
                success=False,
                nodes=[],
                errors=[f"解析失败: {str(e)}"],
            )

        # 节点去重
        if self.config.parser.deduplication:
            nodes = self._deduplicate(nodes)

        # 限制节点数量
        if len(nodes) > self.config.parser.max_nodes:
            logger.warning(f"节点数量超过限制: {len(nodes)} > {self.config.parser.max_nodes}")
            nodes = nodes[:self.config.parser.max_nodes]
            errors.append(f"节点数量已截断至 {self.config.parser.max_nodes}")

        parse_duration_ms = int((time.time() - start_time) * 1000)

        return ParseResult(
            success=len(nodes) > 0,
            nodes=nodes,
            parse_duration_ms=parse_duration_ms,
            errors=errors,
            format_detected=format_name,
        )

    def _deduplicate(self, nodes: List[Node]) -> List[Node]:
        """节点去重"""
        seen = set()
        result = []
        for node in nodes:
            key = f"{node.server}:{node.port}"
            if key not in seen:
                seen.add(key)
                result.append(node)
        return result

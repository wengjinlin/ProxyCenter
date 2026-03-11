"""
URL 验证和工具函数
"""

import hashlib
import re
from urllib.parse import urlparse
from typing import Optional


def validate_url(url: str) -> bool:
    """验证 URL 格式是否有效"""
    if not url:
        return False
    try:
        result = urlparse(url)
        return result.scheme in ('http', 'https') and bool(result.netloc)
    except Exception:
        return False


def generate_url_hash(url: str) -> bytes:
    """生成 URL 的 SHA256 哈希"""
    return hashlib.sha256(url.encode('utf-8')).digest()


def generate_node_id(subscription_id: int, server: str, port: int) -> str:
    """生成节点唯一 ID"""
    data = f"{subscription_id}:{server}:{port}"
    return hashlib.sha256(data.encode('utf-8')).hexdigest()[:16]


def calculate_retry_interval(
    attempt: int,
    initial_interval: int = 60,
    multiplier: float = 2.0,
    max_interval: int = 3600,
    jitter: float = 0.1
) -> int:
    """计算指数退避重试间隔"""
    import random

    interval = initial_interval * (multiplier ** attempt)
    interval = min(interval, max_interval)

    if jitter > 0:
        jitter_value = interval * jitter * random.random()
        interval = int(interval + jitter_value)

    return int(interval)


def sanitize_name(name: str, max_length: int = 255) -> str:
    """清理节点名称"""
    if not name:
        return ""
    # 移除控制字符
    name = re.sub(r'[\x00-\x1f\x7f]', '', name)
    # 截断长度
    return name[:max_length].strip()

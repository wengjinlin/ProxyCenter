"""
订阅内容获取服务
"""

import logging
import time
import random
from datetime import datetime
from typing import Optional
from dataclasses import dataclass

import requests

from subscription_manager.models.subscription import Subscription
from subscription_manager.models.config import Config

from subscription_manager.exceptions import SubscriptionError, ErrorCode

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    """获取结果"""
    success: bool
    status_code: Optional[int] = None
    content_type: Optional[str] = None
    raw_data: Optional[bytes] = None
    content_length: int = 0
    fetch_time: Optional[datetime] = None
    fetch_duration_ms: int = 0
    error: Optional[str] = None
    retry_used: int = 0


class FetcherService:
    """订阅内容获取服务"""

    def __init__(self, config: Config):
        self.config = config
        self._session: Optional[requests.Session] = None

    def _get_session(self) -> requests.Session:
        """获取或创建 Session"""
        if self._session is None:
            self._session = requests.Session()
        return self._session

    def fetch(self, subscription: Subscription, retry_count: int = 0) -> FetchResult:
        """获取订阅内容"""
        start_time = time.time()
        fetch_time = datetime.now()

        headers = {
            'User-Agent': subscription.user_agent or 'Mozilla/5.0 (compatible; ProxyCenter/1.0)',
            'Accept': '*/*',
        }

        timeout = subscription.timeout or self.config.updater.fetch_timeout
        max_size = self.config.updater.max_response_size

        try:
            session = self._get_session()
            response = session.get(
                subscription.url,
                headers=headers,
                timeout=timeout,
                allow_redirects=True,
            )

            # 检查响应大小
            content_length = len(response.content)
            if content_length > max_size:
                logger.warning(f"响应超过大小限制: {content_length} > {max_size}")
                raw_data = response.content[:max_size]
            else:
                raw_data = response.content

            fetch_duration_ms = int((time.time() - start_time) * 1000)

            if response.status_code != 200:
                return FetchResult(
                    success=False,
                    status_code=response.status_code,
                    content_length=content_length,
                    fetch_time=fetch_time,
                    fetch_duration_ms=fetch_duration_ms,
                    error=f"HTTP状态码非200: {response.status_code}",
                    retry_used=retry_count,
                )

            return FetchResult(
                success=True,
                status_code=response.status_code,
                content_type=response.headers.get('Content-Type', ''),
                raw_data=raw_data,
                content_length=content_length,
                fetch_time=fetch_time,
                fetch_duration_ms=fetch_duration_ms,
                retry_used=retry_count,
            )

        except requests.exceptions.Timeout:
            fetch_duration_ms = int((time.time() - start_time) * 1000)
            error_msg = "请求超时"

            if retry_count < subscription.retry_times:
                return self._retry(subscription, retry_count, error_msg)

            return FetchResult(
                success=False,
                fetch_time=fetch_time,
                fetch_duration_ms=fetch_duration_ms,
                error=error_msg,
                retry_used=retry_count,
            )

        except requests.exceptions.RequestException as e:
            fetch_duration_ms = int((time.time() - start_time) * 1000)
            error_msg = f"请求错误: {str(e)}"

            if retry_count < subscription.retry_times:
                return self._retry(subscription, retry_count, error_msg)

            return FetchResult(
                success=False,
                fetch_time=fetch_time,
                fetch_duration_ms=fetch_duration_ms,
                error=error_msg,
                retry_used=retry_count,
            )

    def _retry(self, subscription: Subscription, retry_count: int, error_msg: str) -> FetchResult:
        """执行重试"""
        retry_config = self.config.retry
        interval = self._calculate_retry_interval(
            retry_count,
            retry_config.initial_interval,
            retry_config.multiplier,
            retry_config.max_interval,
            retry_config.jitter,
        )

        logger.info(f"将在 {interval} 秒后重试: {subscription.url}")
        time.sleep(interval)

        return self.fetch(subscription, retry_count + 1)

    def _calculate_retry_interval(
        self,
        attempt: int,
        initial: int,
        multiplier: float,
        max_interval: int,
        jitter: float,
    ) -> int:
        """计算重试间隔（指数退避）"""
        interval = initial * (multiplier ** attempt)
        interval = min(interval, max_interval)
        jitter_value = interval * jitter * random.random()
        return int(interval + jitter_value)

    def close(self):
        """关闭 Session"""
        if self._session:
            self._session.close()
            self._session = None

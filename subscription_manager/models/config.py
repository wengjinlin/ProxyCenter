"""
配置数据模型
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, Any


@dataclass
class DatabaseConfig:
    """数据库配置"""
    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "proxy_center"
    charset: str = "utf8mb4"
    collation: str = "utf8mb4_unicode_ci"
    max_connections: int = 100
    min_cached: int = 10
    max_shared: int = 10
    connection_timeout: int = 30
    ping: int = 1


@dataclass
class RetryConfig:
    """重试配置"""
    max_attempts: int = 3
    initial_interval: int = 60
    multiplier: float = 2.0
    max_interval: int = 3600
    jitter: float = 0.1


@dataclass
class UpdaterConfig:
    """更新器配置"""
    scan_interval: int = 60
    batch_size: int = 10
    max_concurrent: int = 1
    default_interval: int = 3600
    min_interval: int = 300
    fetch_timeout: int = 30
    max_response_size: int = 10485760  # 10MB


@dataclass
class ParserConfig:
    """解析器配置"""
    max_nodes: int = 1000
    strict_mode: bool = False
    deduplication: bool = True
    dedup_strategy: str = "server_port"


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file: Optional[Dict[str, Any]] = None


@dataclass
class Config:
    """主配置类"""
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    updater: UpdaterConfig = field(default_factory=UpdaterConfig)
    parser: ParserConfig = field(default_factory=ParserConfig)
    retry: RetryConfig = field(default_factory=RetryConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

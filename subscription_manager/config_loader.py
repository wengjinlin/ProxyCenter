"""
配置加载器
"""

import os
import re
import logging
from typing import Any, Dict, Optional

import yaml

from subscription_manager.models.config import (
    Config,
    DatabaseConfig,
    UpdaterConfig,
    ParserConfig,
    RetryConfig,
    LoggingConfig,
)

logger = logging.getLogger(__name__)


def _expand_env_vars(value: str) -> str:
    """展开字符串中的环境变量"""
    pattern = r'\$\{([^}:]+)(?::([^}]*))?\}'

    def replace(match):
        env_var = match.group(1)
        default = match.group(2) if match.group(2) is not None else ""
        return os.environ.get(env_var, default)

    return re.sub(pattern, replace, value)


def _process_values(obj: Any) -> Any:
    """递归处理配置值，展开环境变量"""
    if isinstance(obj, dict):
        return {k: _process_values(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_process_values(item) for item in obj]
    elif isinstance(obj, str):
        expanded = _expand_env_vars(obj)
        # 尝试转换为数字
        if expanded.isdigit():
            return int(expanded)
        try:
            return float(expanded)
        except ValueError:
            pass
        # 布尔值
        if expanded.lower() == "true":
            return True
        if expanded.lower() == "false":
            return False
        return expanded
    return obj


def _dict_to_config(data: Dict[str, Any]) -> Config:
    """将字典转换为配置对象"""
    db_data = data.get('database', {})
    updater_data = data.get('updater', {})
    parser_data = data.get('parser', {})
    retry_data = data.get('retry', {})
    logging_data = data.get('logging', {})

    return Config(
        database=DatabaseConfig(**db_data),
        updater=UpdaterConfig(**updater_data),
        parser=ParserConfig(**parser_data),
        retry=RetryConfig(**retry_data),
        logging=LoggingConfig(**logging_data),
    )


def load_config(config_path: str = "config.yaml") -> Config:
    """从 YAML 文件加载配置"""
    if not os.path.exists(config_path):
        logger.warning(f"配置文件不存在: {config_path}, 使用默认配置")
        return Config()

    with open(config_path, 'r', encoding='utf-8') as f:
        raw_data = yaml.safe_load(f)

    if not raw_data:
        logger.warning(f"配置文件为空: {config_path}, 使用默认配置")
        return Config()

    # 处理环境变量
    data = _process_values(raw_data)

    # 获取 subscription_manager 配置块
    sm_config = data.get('subscription_manager', data)

    return _dict_to_config(sm_config)


def load_config_from_env() -> Config:
    """从环境变量加载配置"""
    return Config(
        database=DatabaseConfig(
            host=os.environ.get("DB_HOST", "localhost"),
            port=int(os.environ.get("DB_PORT", "3306")),
            user=os.environ.get("DB_USER", "root"),
            password=os.environ.get("DB_PASSWORD", ""),
            database=os.environ.get("DB_NAME", "proxy_center"),
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
            max_connections=int(os.environ.get("DB_MAX_CONNECTIONS", "100")),
            min_cached=int(os.environ.get("DB_MIN_CACHED", "10")),
        ),
        logging=LoggingConfig(
            level=os.environ.get("LOG_LEVEL", "INFO"),
        ),
    )

"""
数据库连接池管理器
"""

import logging
from contextlib import contextmanager
from typing import Optional, List, Dict, Any

import pymysql
from dbutils.pooled_db import PooledDB

from subscription_manager.models.config import DatabaseConfig

logger = logging.getLogger(__name__)


class DatabasePool:
    """数据库连接池管理器"""

    def __init__(self, config: DatabaseConfig):
        self.config = config
        self._pool: Optional[PooledDB] = None

    def init(self) -> None:
        """初始化连接池"""
        self._pool = PooledDB(
            creator=pymysql,
            maxconnections=self.config.max_connections,
            mincached=self.config.min_cached,
            maxshared=self.config.max_shared,
            blocking=True,
            ping=self.config.ping,
            host=self.config.host,
            port=self.config.port,
            user=self.config.user,
            password=self.config.password,
            database=self.config.database,
            charset=self.config.charset,
            connect_timeout=self.config.connection_timeout,
        )
        logger.info(f"数据库连接池初始化成功: {self.config.host}:{self.config.port}/{self.config.database}")

    def close(self) -> None:
        """关闭连接池"""
        if self._pool:
            self._pool.close()
            self._pool = None
            logger.info("数据库连接池已关闭")

    @contextmanager
    def get_connection(self):
        """获取数据库连接（上下文管理器）"""
        if not self._pool:
            raise RuntimeError("数据库连接池未初始化")

        conn = self._pool.connection()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def get_cursor(self, dictionary: bool = True):
        """获取数据库游标（上下文管理器）"""
        with self.get_connection() as conn:
            cursor = conn.cursor(pymysql.cursors.DictCursor if dictionary else pymysql.cursors.Cursor)
            try:
                yield cursor
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                cursor.close()

    def execute(self, sql: str, params: tuple = None) -> int:
        """执行单条 SQL"""
        with self.get_cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.rowcount

    def fetchone(self, sql: str, params: tuple = None) -> Optional[Dict[str, Any]]:
        """查询单条记录"""
        with self.get_cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()

    def fetchall(self, sql: str, params: tuple = None) -> List[Dict[str, Any]]:
        """查询多条记录"""
        with self.get_cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()

    def execute_many(self, sql: str, params_list: List[tuple]) -> int:
        """批量执行 SQL"""
        with self.get_cursor() as cursor:
            cursor.executemany(sql, params_list)
            return cursor.rowcount

    def insert(self, sql: str, params: tuple = None) -> int:
        """插入记录并返回自增ID"""
        with self.get_cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.lastrowid

    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            with self.get_cursor() as cursor:
                cursor.execute("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"数据库连接测试失败: {e}")
            return False

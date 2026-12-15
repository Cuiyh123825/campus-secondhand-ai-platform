"""只允许读取/操作测试库的 MySQL 客户端。"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from .config import DBConfig

TEST_DATABASE_NAME = "campus_market_it"


class DBGuardError(RuntimeError):
    """目标数据库不是项目三测试库。"""


class DBClient:
    def __init__(self, config: DBConfig) -> None:
        self.config = config
        self._connection: pymysql.connections.Connection | None = None

    def connect(self) -> "DBClient":
        if self.config.name != TEST_DATABASE_NAME:
            raise DBGuardError(
                f"项目三只允许操作测试库 {TEST_DATABASE_NAME}，当前配置为 {self.config.name}"
            )
        self._connection = pymysql.connect(
            host=self.config.host,
            port=self.config.port,
            user=self.config.user,
            password=self.config.password,
            database=self.config.name,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=True,
            connect_timeout=5,
        )
        return self

    def _require_connection(self) -> pymysql.connections.Connection:
        if self._connection is None:
            raise RuntimeError("DBClient 尚未 connect()")
        return self._connection

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def fetch_one(
        self, sql: str, params: Sequence[Any] = ()
    ) -> dict[str, Any] | None:
        with self._require_connection().cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()

    def fetch_all(
        self, sql: str, params: Sequence[Any] = ()
    ) -> list[dict[str, Any]]:
        with self._require_connection().cursor() as cursor:
            cursor.execute(sql, params)
            return list(cursor.fetchall())

    def scalar(self, sql: str, params: Sequence[Any] = ()) -> Any:
        row = self.fetch_one(sql, params)
        if row is None:
            return None
        return next(iter(row.values()))

    def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        with self._require_connection().cursor() as cursor:
            return cursor.execute(sql, params)

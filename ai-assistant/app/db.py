from __future__ import annotations

import asyncio
from decimal import Decimal
from typing import Any, Sequence

import pymysql
from pymysql.cursors import DictCursor

from app.config import Settings
from app.errors import DatabaseUnavailable


def _escape_like(value: str) -> str:
    return value.replace("!", "!!").replace("%", "!%").replace("_", "!_")


class Database:
    """Read-only MySQL access for the AI service.

    Every operation opens its own short-lived connection and runs in a worker
    thread, so a slow query never blocks the FastAPI event loop.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _query(self, sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
        try:
            connection = pymysql.connect(
                host=self._settings.db_host,
                port=self._settings.db_port,
                user=self._settings.db_user,
                password=self._settings.db_password,
                database=self._settings.db_name,
                charset="utf8mb4",
                cursorclass=DictCursor,
                autocommit=True,
                connect_timeout=5,
                read_timeout=10,
            )
            try:
                with connection.cursor() as cursor:
                    cursor.execute(sql, tuple(params))
                    return list(cursor.fetchall())
            finally:
                connection.close()
        except pymysql.MySQLError as exc:
            raise DatabaseUnavailable("数据库暂不可用") from exc

    async def _fetch(self, sql: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
        return await asyncio.to_thread(self._query, sql, params)

    async def fetch_sensitive_words(self) -> list[str]:
        rows = await self._fetch("SELECT word FROM sensitive_word ORDER BY id")
        return [str(row["word"]) for row in rows if row.get("word")]

    async def fetch_categories(self) -> list[dict[str, Any]]:
        return await self._fetch("SELECT id, name FROM category ORDER BY sort, id")

    async def fetch_category(self, category_id: int) -> dict[str, Any] | None:
        rows = await self._fetch(
            "SELECT id, name FROM category WHERE id = %s",
            (category_id,),
        )
        return rows[0] if rows else None

    async def search_products(
        self,
        *,
        category_id: int | None,
        condition: str | None,
        max_price: Decimal | None,
        keywords: Sequence[str],
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        sql = (
            "SELECT p.id, p.title, p.description, p.price, p.item_condition, "
            "c.name AS category_name "
            "FROM product p JOIN category c ON c.id = p.category_id "
            "WHERE p.status = 'ON_SALE' AND p.deleted = 0"
        )
        params: list[Any] = []
        if category_id is not None:
            sql += " AND p.category_id = %s"
            params.append(category_id)
        if condition is not None:
            sql += " AND p.item_condition = %s"
            params.append(condition)
        if max_price is not None:
            sql += " AND p.price <= %s"
            params.append(max_price)
        if keywords:
            patterns: list[str] = []
            for keyword in keywords[:3]:
                pattern = f"%{_escape_like(keyword)}%"
                patterns.append(
                    "(p.title LIKE %s ESCAPE '!' OR p.description LIKE %s ESCAPE '!')"
                )
                params.extend((pattern, pattern))
            sql += " AND (" + " OR ".join(patterns) + ")"
        sql += " ORDER BY p.created_at DESC, p.id DESC LIMIT %s"
        params.append(limit)
        return await self._fetch(sql, params)

    async def fetch_product(self, product_id: int) -> dict[str, Any] | None:
        rows = await self._fetch(
            "SELECT p.id, p.user_id, p.title, p.description, p.price, "
            "p.item_condition, p.category_id, p.status, p.deleted, "
            "c.name AS category_name "
            "FROM product p JOIN category c ON c.id = p.category_id "
            "WHERE p.id = %s",
            (product_id,),
        )
        return rows[0] if rows else None

    async def fetch_price_samples(
        self,
        *,
        category_id: int | None,
        condition: str | None,
        limit: int = 500,
    ) -> list[Decimal]:
        sql = (
            "SELECT price FROM product "
            "WHERE status = 'ON_SALE' AND deleted = 0 AND price > 0"
        )
        params: list[Any] = []
        if category_id is not None:
            sql += " AND category_id = %s"
            params.append(category_id)
        if condition is not None:
            sql += " AND item_condition = %s"
            params.append(condition)
        sql += " ORDER BY created_at DESC, id DESC LIMIT %s"
        params.append(limit)
        rows = await self._fetch(sql, params)
        return [row["price"] for row in rows if row.get("price") is not None]

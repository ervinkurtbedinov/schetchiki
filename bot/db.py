from __future__ import annotations

from pathlib import Path
from typing import Any

import asyncpg


ROOT_DIR = Path(__file__).resolve().parents[1]
INIT_SQL_PATH = ROOT_DIR / "db" / "init.sql"

HOUSES = [
    "Дом 1",
    "Дом 2",
    "Дом 3",
    "Дом 4",
    "Дом 5",
]

DEVICES = [
    "Прибор 1",
    "Прибор 2",
    "Прибор 3",
]


class Database:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        try:
            self._pool = await asyncpg.create_pool(self._database_url)
            await self.init_schema()
            await self.seed_reference_data()
        except Exception:
            self._pool = None

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    @property
    def pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise RuntimeError("Database pool is not initialized")
        return self._pool

    @property
    def is_available(self) -> bool:
        return self._pool is not None

    async def init_schema(self) -> None:
        sql = INIT_SQL_PATH.read_text(encoding="utf-8")
        async with self.pool.acquire() as conn:
            await conn.execute(sql)

    async def seed_reference_data(self) -> None:
        async with self.pool.acquire() as conn:
            for house_name in HOUSES:
                await conn.execute(
                    "INSERT INTO houses (name) VALUES ($1) ON CONFLICT (name) DO NOTHING",
                    house_name,
                )
            for device_name in DEVICES:
                await conn.execute(
                    "INSERT INTO devices (name) VALUES ($1) ON CONFLICT (name) DO NOTHING",
                    device_name,
                )

    async def get_houses(self) -> list[dict[str, Any] | asyncpg.Record]:
        if self._pool is None:
            return [{"id": index + 1, "name": name} for index, name in enumerate(HOUSES)]

        query = "SELECT id, name FROM houses ORDER BY id"
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(query)
        return list(rows)

    async def get_devices(self) -> list[dict[str, Any] | asyncpg.Record]:
        if self._pool is None:
            return [{"id": index + 1, "name": name} for index, name in enumerate(DEVICES)]

        query = "SELECT id, name FROM devices ORDER BY id"
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(query)
        return list(rows)

    async def create_reading(self, payload: dict[str, Any]) -> None:
        if self._pool is None:
            raise RuntimeError("Database is unavailable. Configure DATABASE_URL first.")

        query = """
        INSERT INTO readings (
            telegram_user_id,
            house_id,
            device_id,
            supply,
            return_value,
            flow,
            operating_time,
            energy
        ) VALUES (
            $1, $2, $3, $4, $5, $6, $7, $8
        )
        """
        async with self.pool.acquire() as conn:
            await conn.execute(
                query,
                payload["telegram_user_id"],
                payload["house_id"],
                payload["device_id"],
                payload["supply"],
                payload["return_value"],
                payload["flow"],
                payload["operating_time"],
                payload["energy"],
            )

import os

import aiosqlite
from dotenv import load_dotenv

load_dotenv()
DB = os.getenv("DB_PATH", "shop.db")

async def q(sql, args=()):
    async with aiosqlite.connect(DB) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(sql, args)
        rows = [dict(r) for r in await cur.fetchall()]
        await db.commit()
        return rows or ([] if sql.lstrip().upper().startswith("SELECT") else cur.lastrowid)

async def init():
    await q("""CREATE TABLE IF NOT EXISTS ads(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, cat TEXT,
        photos TEXT, info TEXT, price INTEGER, status TEXT DEFAULT 'kutilmoqda')""")

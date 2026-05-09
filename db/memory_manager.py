import aiosqlite
import json
import datetime

class MemoryManager:
    def __init__(self, db_path: str):
        self.db_path = db_path

    async def init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            with open("db/schema.sql", "r") as f:
                await db.executescript(f.read())
            await db.commit()

    async def save_task(self, task_id, status, mode, task_text):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO tasks (id, status, mode, task_text, created_at) VALUES (?, ?, ?, ?, ?)",
                (task_id, status, mode, task_text, datetime.datetime.utcnow().isoformat())
            )
            await db.commit()

    async def update_task_result(self, task_id, result_json):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE tasks SET status = 'complete', result_json = ?, completed_at = ? WHERE id = ?",
                (json.dumps(result_json), datetime.datetime.utcnow().isoformat(), task_id)
            )
            await db.commit()

    async def get_task(self, task_id):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_history(self, limit=50):
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
            
    async def delete_task(self, task_id: str):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            await db.commit()

    # Other memory management methods would be implemented here

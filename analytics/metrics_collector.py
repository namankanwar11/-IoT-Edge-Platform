import sqlite3
import datetime
import json
import os
import psutil
from typing import Dict, Any, List, Tuple

class MetricsCollector:
    def __init__(self, db_path: str = "db/memory.db"):
        self.db_path = db_path
        self.current_tasks = {}
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT,
                    metric_group TEXT,
                    metric_name TEXT,
                    value REAL,
                    unit TEXT,
                    timestamp TEXT
                )
            """)

    def start_task(self, task_id: str):
        self.current_tasks[task_id] = {
            "start_time": datetime.datetime.utcnow()
        }

    def stop_task(self, task_id: str):
        if task_id in self.current_tasks:
            end_time = datetime.datetime.utcnow()
            duration = (end_time - self.current_tasks[task_id]["start_time"]).total_seconds() * 1000
            self.record(task_id, "inference", "total_pipeline_ms", duration, "ms")
            del self.current_tasks[task_id]

    def record(self, task_id: str, group: str, name: str, value: float, unit: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO analytics_events (task_id, metric_group, metric_name, value, unit, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                (task_id, group, name, value, unit, datetime.datetime.utcnow().isoformat())
            )

    def sample_system_metrics(self, task_id: str):
        proc = psutil.Process(os.getpid())
        ram_info = psutil.virtual_memory()
        
        self.record(task_id, "system", "cpu_percent", psutil.cpu_percent(interval=None), "%")
        self.record(task_id, "system", "ram_used_mb", ram_info.used / (1024*1024), "MB")
        self.record(task_id, "system", "ram_free_mb", ram_info.free / (1024*1024), "MB")
        self.record(task_id, "system", "process_threads", proc.num_threads(), "count")
        
        try:
            self.record(task_id, "system", "open_file_handles", len(proc.open_files()), "count")
        except psutil.AccessDenied:
            pass

    def get_task_summary(self, task_id: str) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT metric_group, metric_name, value, unit FROM analytics_events WHERE task_id = ?", (task_id,))
            rows = cursor.fetchall()
            
        summary = {}
        for group, name, value, unit in rows:
            if group not in summary:
                summary[group] = {}
            summary[group][name] = {"value": value, "unit": unit}
        return summary

    def get_historical(self, metric_name: str, last_n: int = 50) -> List[Tuple[str, float]]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT timestamp, value FROM analytics_events WHERE metric_name = ? ORDER BY timestamp DESC LIMIT ?", 
                (metric_name, last_n)
            )
            rows = cursor.fetchall()
        return [(r[0], r[1]) for r in rows][::-1]

    def export_csv(self, task_id: str) -> str:
        summary = self.get_task_summary(task_id)
        # Flatten and export
        lines = ["metric_group,metric_name,value,unit"]
        for group, metrics in summary.items():
            for name, data in metrics.items():
                lines.append(f"{group},{name},{data['value']},{data['unit']}")
        return "\n".join(lines)

    def export_json(self, task_id: str) -> Dict[str, Any]:
        return self.get_task_summary(task_id)

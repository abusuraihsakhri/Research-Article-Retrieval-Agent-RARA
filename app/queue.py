from datetime import datetime, timezone
from .database import Database

class ManualQueue:
    def __init__(self, db: Database):
        self.db = db

    def add(self, doi, url, reason, publisher=None):
        return self.db.add_manual_task(doi, url, reason, publisher)

    def pending(self):
        return self.db.pending_manual_tasks()

    def resolve(self, task_id, status="resolved", notes=None):
        return self.db.resolve_manual_task(task_id, status, notes)

    def retryable(self):
        return [x for x in self.pending() if x["status"] == "pending"]

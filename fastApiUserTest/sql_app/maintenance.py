"""Outbox and read-notification retention."""
import os

from sqlalchemy import text

from .database import SessionLocal
from .events import prune


def cleanup_interval():
    try:
        value = int(os.getenv('RETENTION_CLEANUP_INTERVAL_SECONDS', '3600'))
        if value == 0 or value >= 60:
            return value
    except ValueError:
        pass
    raise RuntimeError('RETENTION_CLEANUP_INTERVAL_SECONDS 必须为 0 或至少 60 秒')


def run_cleanup():
    with SessionLocal() as db:
        db.execute(text('BEGIN IMMEDIATE'))
        return prune(db)


if __name__ == '__main__':
    events_deleted, notices_deleted = run_cleanup()
    print(f'已清理 {events_deleted} 条过期事件和 {notices_deleted} 条已读通知')

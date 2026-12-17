"""Transactional events and bounded SQLite-backed SSE replay."""
import asyncio
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from uuid import uuid4

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from .models import Notification, OutboxCheckpoint, OutboxEvent

_connections = Counter()


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def retention_days(key, default):
    try:
        days = int(os.getenv(key, str(default)))
        if 0 < days <= 3650:
            return days
    except ValueError:
        pass
    raise RuntimeError(f'{key} 必须是 1 到 3650 之间的整数')


def record_event(db, topic, scope, aggregate_id, **payload):
    now = utcnow()
    event = OutboxEvent(
        event_id=uuid4().hex, topic=topic, scope=scope, aggregate_id=str(aggregate_id),
        payload_json=json.dumps(payload, ensure_ascii=False), created_at=now,
        expires_at=now + timedelta(days=retention_days('OUTBOX_RETENTION_DAYS', 7)),
    )
    db.add(event)
    return event.event_id


def notify(db, event_key, topic, recipient, actor, title, item_id=None, comment_id=None):
    if not recipient or recipient == actor:
        return
    statement = insert(Notification).values(
        dedupe_key=f'{event_key}:{recipient}', event_type=topic, recipient_id=recipient,
        actor_id=actor, title=title, item_id=item_id, comment_id=comment_id,
        created_at=utcnow(),
    ).on_conflict_do_nothing(index_elements=['dedupe_key'])
    if db.execute(statement).rowcount:
        record_event(db, 'notification.changed', 'user', recipient)


def prune(db):
    now = utcnow()
    expired = db.query(OutboxEvent).filter(OutboxEvent.expires_at <= now)
    highest = expired.with_entities(func.max(OutboxEvent.id)).scalar()
    if highest is not None:
        checkpoint = db.get(OutboxCheckpoint, 1)
        if checkpoint is None:
            db.add(OutboxCheckpoint(id=1, expired_through=highest))
        else:
            checkpoint.expired_through = max(checkpoint.expired_through, highest)
    events_deleted = expired.delete(synchronize_session=False)
    cutoff = now - timedelta(days=retention_days('READ_NOTIFICATION_RETENTION_DAYS', 180))
    notices_deleted = db.query(Notification).filter(Notification.read_at <= cutoff).delete(synchronize_session=False)
    db.commit()
    return events_deleted, notices_deleted


def replay(bind, scope, aggregate_id, after):
    with Session(bind) as db:
        checkpoint = db.get(OutboxCheckpoint, 1)
        expired = db.query(func.max(OutboxEvent.id)).filter(OutboxEvent.expires_at <= utcnow()).scalar()
        floor = max(checkpoint.expired_through if checkpoint else 0, expired or 0)
        head = max(floor, db.query(func.max(OutboxEvent.id)).scalar() or 0)
        if after is None:
            return head, 'cursor', []
        if after < floor or after > head:
            return head, 'resync_required', []
        rows = db.query(OutboxEvent).filter(
            OutboxEvent.scope == scope, OutboxEvent.aggregate_id == str(aggregate_id),
            OutboxEvent.id > after, OutboxEvent.id <= head, OutboxEvent.expires_at > utcnow(),
        ).order_by(OutboxEvent.id).limit(100).all()
        return head, None, [(row.id, row.topic, row.payload_json) for row in rows]


def _frame(cursor, topic, payload='{}'):
    return f'id: {cursor}\nevent: {topic}\ndata: {payload}\n\n'


def stream(db, scope, aggregate_id, actor, after):
    limits = {('actor', actor): 6, (scope, aggregate_id): 40, ('global', 'sse'): 100}
    if any(_connections[key] >= limit for key, limit in limits.items()):
        raise HTTPException(429, '订阅连接过多，请稍后重试')
    bind = db.get_bind()
    initial_cursor = replay(bind, scope, aggregate_id, None)[0] if after is None else after
    for key in limits:
        _connections[key] += 1

    async def events():
        cursor = initial_cursor
        idle = 0
        try:
            yield ': connected\n\n'
            if after is None:
                yield _frame(cursor, 'cursor')
            while True:
                head, control, rows = await asyncio.to_thread(replay, bind, scope, aggregate_id, cursor)
                if control:
                    cursor = head
                    yield _frame(cursor, control)
                for cursor, topic, payload in rows:
                    yield _frame(cursor, topic, payload)
                    if topic == 'item.deleted' or (
                        topic == 'item.moderation_changed' and json.loads(payload).get('hidden')
                    ):
                        return
                if len(rows) == 100:
                    continue
                if cursor < head:
                    cursor = head
                    yield _frame(cursor, 'cursor')
                idle = 0 if rows or control else idle + 1
                if idle >= 15:
                    yield ': heartbeat\n\n'
                    idle = 0
                await asyncio.sleep(1)
        finally:
            for key in limits:
                _connections[key] -= 1
                if not _connections[key]:
                    del _connections[key]

    db.close()
    return StreamingResponse(
        events(), media_type='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )


def parse_cursor(after_id, last_event_id):
    if after_id is not None:
        return after_id
    if last_event_id is not None:
        try:
            value = int(last_event_id)
            if 0 <= value <= 2**63 - 1:
                return value
        except ValueError:
            pass
        return -1
    return None

"""Authenticated notification, reporting and moderation endpoints."""
import os
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth.users import current_active_user
from . import crud, models
from .crud import get_db
from .events import notify, parse_cursor, record_event, stream, utcnow

app = APIRouter(tags=['community'])
TargetType = Literal['item', 'comment']


class ReportInput(BaseModel):
    target_type: TargetType
    target_id: int = Field(gt=0, le=2**63 - 1)
    reason: Literal['spam', 'privacy', 'abuse', 'other']
    description: str = Field(default='', max_length=1000)


class ResolutionInput(BaseModel):
    action: Literal['hide', 'dismiss', 'false_report']
    note: str = Field(min_length=1, max_length=1000, pattern=r'\S')


class VisibilityInput(BaseModel):
    hidden: bool
    reason: str = Field(min_length=1, max_length=1000, pattern=r'\S')


def is_admin(user):
    allowlist = {value.strip().lower() for value in os.getenv('ADMIN_USER_IDS', '').split(',')}
    return str(user.id).lower() in allowlist


def require_admin(user=Depends(current_active_user)):
    if not is_admin(user):
        raise HTTPException(403, '当前账号没有管理权限')
    return user


@app.get('/admin/access')
def admin_access(user=Depends(current_active_user)):
    return {'allowed': is_admin(user)}


def notice_query(db, user_id):
    return db.query(models.Notification).filter_by(recipient_id=user_id)


def unseen(db, user_id):
    return notice_query(db, user_id).filter_by(read_at=None)


@app.get('/notifications/')
def list_notifications(
    unread_only: bool = False, skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), user=Depends(current_active_user),
):
    user_id = str(user.id)
    query = unseen(db, user_id) if unread_only else notice_query(db, user_id)
    rows = query.order_by(models.Notification.id.desc()).offset(skip).limit(limit + 1).all()
    items = []
    for row in rows[:limit]:
        item = crud.get_items_by_id(db, row.item_id) if row.item_id and not row.invalidated else None
        available = not row.invalidated and (
            (row.item_id is None or item is not None)
            and (row.comment_id is None or crud.get_comment_byid(db, row.comment_id) is not None)
        )
        items.append({
            'id': row.id, 'event_type': row.event_type, 'title': row.title,
            'body': '' if available else '关联内容已不可用',
            'item_id': row.item_id if available else None,
            'item_title': item.title if available and item else None,
            'comment_id': row.comment_id if available else None,
            'created_at': row.created_at.isoformat() + 'Z',
            'read_at': row.read_at.isoformat() + 'Z' if row.read_at else None,
            'available': available,
        })
    return {'items': items, 'skip': skip, 'limit': limit, 'has_more': len(rows) > limit,
            'unread_count': unseen(db, user_id).count()}


@app.get('/notifications/unread-count')
def unread_count(db: Session = Depends(get_db), user=Depends(current_active_user)):
    return {'unread_count': unseen(db, str(user.id)).count()}


@app.get('/notifications/stream')
async def notification_stream(
    last_event_id: str | None = Header(default=None, alias='Last-Event-ID'),
    after_id: int | None = Query(default=None, ge=0, le=2**63 - 1),
    db: Session = Depends(get_db), user=Depends(current_active_user),
):
    user_id = str(user.id)
    return stream(db, 'user', user_id, user_id, parse_cursor(after_id, last_event_id))


@app.post('/notifications/read-all')
def read_all(db: Session = Depends(get_db), user=Depends(current_active_user)):
    user_id = str(user.id)
    if unseen(db, user_id).update({models.Notification.read_at: utcnow()}):
        record_event(db, 'notification.changed', 'user', user_id)
    db.commit()
    return {'unread_count': unseen(db, user_id).count()}


@app.post('/notifications/{notification_id}/read')
def read_notification(notification_id: int, db: Session = Depends(get_db), user=Depends(current_active_user)):
    user_id = str(user.id)
    query = notice_query(db, user_id).filter_by(id=notification_id)
    if query.filter_by(read_at=None).update({models.Notification.read_at: utcnow()}):
        record_event(db, 'notification.changed', 'user', user_id)
    elif not query.first():
        raise HTTPException(404, '通知不存在')
    db.commit()
    return {'unread_count': unseen(db, user_id).count()}


def get_target(db, target_type, target_id, visible_only=False):
    if target_type == 'item':
        return crud.get_items_by_id(db, target_id) if visible_only else db.get(models.Item, target_id)
    return crud.get_comment_byid(db, target_id) if visible_only else db.get(models.Comment, target_id)


@app.post('/reports/', status_code=201)
def report_content(payload: ReportInput, db: Session = Depends(get_db), user=Depends(current_active_user)):
    db.execute(text('BEGIN IMMEDIATE'))
    target = get_target(db, payload.target_type, payload.target_id, visible_only=True)
    if target is None:
        raise HTTPException(404, '关联内容已不可用')
    reporter = str(user.id)
    now = utcnow()
    own_reports = db.query(models.Report).filter_by(reporter_id=reporter)
    duplicate = own_reports.filter_by(
        target_type=payload.target_type, target_id=payload.target_id, target_deleted=False,
    ).filter(
        (models.Report.status == 'open') | (models.Report.created_at >= now - timedelta(hours=24)),
    ).first()
    if duplicate:
        raise HTTPException(409, '这条内容已举报，请等待处理')
    if own_reports.filter(models.Report.created_at >= now - timedelta(hours=1)).count() >= 10:
        raise HTTPException(429, '举报次数过多，请稍后再试')
    row = models.Report(**payload.model_dump(), reporter_id=reporter, status='open', created_at=now)
    db.add(row)
    db.flush()
    result = {'id': row.id, 'status': 'open'}
    db.commit()
    return result


@app.get('/admin/reports/')
def review_queue(
    status: Literal['open', 'resolved'] = 'open', skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), admin=Depends(require_admin),
):
    rows = db.query(models.Report).filter_by(status=status).order_by(models.Report.id.desc()).offset(skip).limit(limit + 1).all()
    items = []
    for row in rows[:limit]:
        target = None if row.target_deleted else get_target(db, row.target_type, row.target_id)
        items.append({
            'id': row.id, 'target_type': row.target_type, 'target_id': row.target_id,
            'reason': row.reason, 'description': row.description, 'status': row.status,
            'resolution': row.resolution, 'note': row.note, 'created_at': row.created_at.isoformat() + 'Z',
            'target': {'label': (target.title if row.target_type == 'item' else target.content),
                       'hidden': target.hidden} if target else None,
        })
    return {'items': items, 'has_more': len(rows) > limit}


def audit(db, actor, target_type, target_id, action, reason, report_id=None):
    db.add(models.ModerationAudit(
        actor_id=actor, target_type=target_type, target_id=target_id, action=action,
        reason=reason, report_id=report_id, created_at=utcnow(),
    ))


def set_visibility(db, target_type, target, hidden, actor, reason, report_id=None):
    if target.hidden == hidden:
        return
    target.hidden = hidden
    item_id = target.id if target_type == 'item' else target.item_id
    comment_id = target.id if target_type == 'comment' else None
    topic = f'{target_type}.moderation_changed'
    key = record_event(db, topic, 'item', item_id, item_id=item_id, id=target.id, hidden=hidden)
    audit(db, actor, target_type, target.id, 'hide' if hidden else 'restore', reason, report_id)
    title = '你发布的内容已隐藏' if hidden else '你发布的内容已恢复'
    notify(db, key, topic, target.owner_id, actor, title, item_id, comment_id)


@app.post('/admin/reports/{report_id}/resolve')
def resolve_report(report_id: int, payload: ResolutionInput, db: Session = Depends(get_db), admin=Depends(require_admin)):
    db.execute(text('BEGIN IMMEDIATE'))
    row = db.get(models.Report, report_id)
    if row is None:
        raise HTTPException(404, '举报不存在')
    if row.status != 'open':
        raise HTTPException(409, '举报已处理')
    actor = str(admin.id)
    if payload.action == 'hide':
        target = None if row.target_deleted else get_target(db, row.target_type, row.target_id)
        if target is None:
            raise HTTPException(404, '举报对象已删除，可记录驳回结论')
        set_visibility(db, row.target_type, target, True, actor, payload.note, row.id)
    row.status = 'resolved'
    row.processed_by = actor
    row.processed_at = utcnow()
    row.resolution = payload.action
    row.note = payload.note
    audit(db, actor, row.target_type, row.target_id, f'report.{payload.action}', payload.note, row.id)
    db.commit()
    return {'status': 'resolved'}


@app.post('/admin/{collection}/{target_id}/visibility')
def moderate_target(
    collection: Literal['items', 'comments'], target_id: int, payload: VisibilityInput,
    db: Session = Depends(get_db), admin=Depends(require_admin),
):
    db.execute(text('BEGIN IMMEDIATE'))
    target_type = 'item' if collection == 'items' else 'comment'
    target = get_target(db, target_type, target_id)
    if target is None:
        raise HTTPException(404, '关联内容已删除')
    set_visibility(db, target_type, target, payload.hidden, str(admin.id), payload.reason)
    db.commit()
    return {'hidden': payload.hidden}


@app.get('/moderation/contact')
def moderation_contact():
    return {'email': os.getenv('MODERATION_CONTACT_EMAIL', '').strip(),
            'message': '如需申诉，请提供线索或留言编号并联系校园失物招领维护人员。'}

import asyncio
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from auth.users import current_active_user
from sql_app import community, evaluation, item_router, models, user_router
from sql_app.crud import get_db
from sql_app.events import notify, prune, record_event, replay, utcnow


class PhaseThreeTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        url = 'sqlite:///' + Path(folder, 'business.db').as_posix()
        self.enterContext(patch.dict('os.environ', {
            'BUSINESS_DATABASE_URL': url, 'ADMIN_USER_IDS': 'reviewer', 'APP_ENV': 'development',
            'IMAGE_DIRECTORY': folder, 'EVALUATION_IMAGE_DIRECTORY': '',
        }))
        command.upgrade(Config('alembic.ini'), 'head')
        self.engine = create_engine(url)
        self.addCleanup(self.engine.dispose)
        with Session(self.engine) as db:
            db.add_all([
                models.User(uuid=name, name=name, email=f'{name}@example.invalid')
                for name in ('owner', 'visitor', 'reviewer', 'stranger')
            ])
            db.commit()
        self.identity = 'owner'
        app = FastAPI()
        for router in (item_router.app, user_router.app, community.app, evaluation.app):
            app.include_router(router)

        def database():
            with Session(self.engine) as db:
                yield db

        def user():
            if self.identity is None:
                raise HTTPException(401)
            return SimpleNamespace(id=self.identity, is_superuser=False)

        app.dependency_overrides[get_db] = database
        app.dependency_overrides[current_active_user] = user
        self.client = self.enterContext(TestClient(app))

    def item(self, **fields):
        return self.client.post('/items/', json={'title': '蓝色校园卡', 'type': 1, **fields}).json()['id']

    def comment(self, item):
        return self.client.post(f'/comments/{item}', json={'content': '<b>校园卡</b>'}).json()[0]['id']

    def submit_report(self, target_type, target_id):
        return self.client.post('/reports/', json={
            'target_type': target_type, 'target_id': target_id, 'reason': 'privacy', 'description': '<script>文本</script>',
        })

    def test_notification_recipient_read_state_and_deleted_reference(self):
        item = self.item()
        self.identity = 'visitor'
        comment = self.comment(item)
        self.assertEqual(self.client.get('/notifications/').json()['unread_count'], 0)
        self.identity = 'owner'
        result = self.client.get('/notifications/').json()
        self.assertEqual(result['unread_count'], 1)
        notice = result['items'][0]
        self.assertEqual(notice['comment_id'], comment)
        self.assertNotIn('<b>', str(notice))
        self.identity = 'stranger'
        self.assertEqual(self.client.post(f"/notifications/{notice['id']}/read").status_code, 404)
        self.identity = None
        self.assertEqual(self.client.get('/notifications/').status_code, 401)
        self.identity = 'owner'
        for _ in range(2):
            self.assertEqual(self.client.post(f"/notifications/{notice['id']}/read").json()['unread_count'], 0)
        self.assertEqual(self.client.get('/notifications/?unread_only=true').json()['items'], [])
        self.identity = 'visitor'
        self.assertEqual(self.client.delete(f'/delete-comment/{comment}').status_code, 200)
        self.comment(item)
        self.identity = 'owner'
        rows = self.client.get('/notifications/').json()['items']
        self.assertTrue(rows[0]['available'])
        self.assertFalse(rows[-1]['available'])
        self.assertIsNone(rows[-1]['item_id'])
        self.assertEqual(self.client.post('/notifications/read-all').json(), {'unread_count': 0})

    def test_report_authorization_hide_restore_and_public_paths(self):
        item = self.item()
        self.comment(item)
        self.identity = 'visitor'
        submitted = self.submit_report('item', item)
        self.assertEqual(submitted.status_code, 201, submitted.text)
        report = submitted.json()['id']
        self.assertEqual(self.submit_report('item', item).status_code, 409)
        self.assertEqual(self.client.get('/admin/reports/').status_code, 403)
        self.assertEqual(self.client.post(f'/admin/items/{item}/visibility', json={'hidden': True, 'reason': 'test'}).status_code, 403)
        self.identity = 'reviewer'
        with patch.dict('os.environ', {'ADMIN_USER_IDS': ''}):
            self.assertEqual(self.client.get('/admin/reports/').status_code, 403)
        self.assertEqual(self.client.post(f'/admin/reports/{report}/resolve', json={'action': 'hide', 'note': '审核理由'}).status_code, 200)
        self.assertEqual(self.client.get(f'/items/{item}').status_code, 404)
        self.assertEqual(self.client.get(f'/comments/by-itemid/{item}').status_code, 404)
        self.assertEqual(self.client.get('/items/?type=1').json(), [])
        self.assertEqual(self.client.get('/users/items/owner').json()['items'], [])
        self.assertEqual(self.client.get('/users/items/owner').json()['comments'], [])
        self.assertEqual(self.client.post('/matches/', json={'query_type': 0, 'description': '校园卡'}).json()['candidates'], [])
        self.assertEqual(self.client.post(f'/admin/items/{item}/visibility', json={'hidden': False, 'reason': '核实恢复'}).status_code, 200)
        self.assertEqual(self.client.get(f'/items/{item}').json()['status'], 0)
        self.assertEqual(len(self.client.get(f'/comments/by-itemid/{item}').json()), 1)
        with Session(self.engine) as db:
            self.assertEqual(db.query(models.ModerationAudit).count(), 3)

    def test_hidden_comment_and_deleted_report_target(self):
        item = self.item()
        comment = self.comment(item)
        self.identity = 'visitor'
        first = self.submit_report('comment', comment).json()['id']
        self.identity = 'reviewer'
        self.assertEqual(self.client.post(f'/admin/reports/{first}/resolve', json={'action': 'hide', 'note': '核对'}).status_code, 200)
        detail = self.client.get(f'/items/{item}').json()
        self.assertEqual(detail['comments'], [])
        self.assertEqual(detail['comment_count'], 0)
        self.identity = 'owner'
        self.assertEqual(self.client.get('/comments/mine/').json(), [])
        self.assertEqual(self.client.delete(f'/deleteitem-byid/{item}').status_code, 200)
        self.item()
        self.identity = 'reviewer'
        self.assertIsNone(self.client.get('/admin/reports/?status=resolved').json()['items'][0]['target'])

    def test_durable_event_rollback_scoping_and_retention(self):
        with Session(self.engine) as db:
            record_event(db, 'discarded', 'item', 42)
            db.rollback()
            self.assertEqual(db.query(models.OutboxEvent).count(), 0)
            key = record_event(db, 'comment.created', 'item', 42, id=7)
            notify(db, key, 'comment.created', 'owner', 'visitor', '新留言', 42)
            notify(db, key, 'comment.created', 'owner', 'visitor', '新留言', 42)
            record_event(db, 'comment.created', 'item', 43, id=8)
            db.commit()
            self.assertEqual(db.query(models.Notification).count(), 1)
        _, _, events = replay(self.engine, 'item', 42, 0)
        self.assertEqual([(row[1], row[2]) for row in events], [('comment.created', '{"id": 7}')])
        self.assertEqual(replay(self.engine, 'user', 'visitor', 0)[2], [])
        with Session(self.engine) as db:
            db.query(models.OutboxEvent).update({models.OutboxEvent.expires_at: utcnow() - timedelta(days=1)})
            db.commit()
            self.assertEqual(prune(db), (3, 0))
            self.assertEqual(prune(db), (0, 0))
            db.query(models.Notification).first().read_at = utcnow() - timedelta(days=181)
            db.commit()
            self.assertEqual(prune(db), (0, 1))
            record_event(db, 'comment.created', 'item', 42, id=10)
            db.commit()
            self.assertGreater(db.query(models.OutboxEvent).first().id, events[0][0])
        self.assertEqual(replay(self.engine, 'item', 42, 0)[1], 'resync_required')

    def test_fixed_metrics_and_controlled_evaluation_access(self):
        self.assertEqual(evaluation.metrics_at([9, 5, 7], {5, 7}, 2), (0.5, 0.5, 0.5))
        rules = asyncio.run(evaluation.evaluate())
        fallback = asyncio.run(evaluation.evaluate('hybrid'))
        self.assertEqual(rules['dataset_version'], 'campus-zh-fixtures-v1')
        self.assertEqual(rules['sample_count'], 9)
        self.assertEqual(rules['mrr'], fallback['mrr'])
        self.assertEqual(fallback['fallback_rate'], 1)
        self.assertEqual(self.client.get('/admin/matching/evaluation').status_code, 403)
        self.identity = 'reviewer'
        self.assertEqual(self.client.post('/admin/matching/evaluation/run').status_code, 200)
        self.assertEqual(len(self.client.get('/admin/matching/evaluation').json()['reports']), 1)
        with patch.dict('os.environ', {'APP_ENV': 'production'}):
            self.assertEqual(self.client.post('/admin/matching/evaluation/run').status_code, 403)

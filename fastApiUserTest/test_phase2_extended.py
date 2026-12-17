import asyncio
import base64
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, patch
from alembic import command
from alembic.config import Config
from test_phase2 import PhaseTwoTests
from sql_app import models
from sql_app.matching import vision_scores

PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aXO0AAAAASUVORK5CYII=')

class PhaseTwoExtendedTests(PhaseTwoTests):
    def setUp(self):
        super().setUp()
        self.temp=tempfile.TemporaryDirectory()
        self.environment=patch.dict(os.environ,{'IMAGE_DIRECTORY':self.temp.name})
        self.environment.start()
    def tearDown(self):
        self.environment.stop();self.temp.cleanup();super().tearDown()
    def create(self,**values):
        response=self.client.post('/items/',json={'title':'蓝色校园卡','type':1,'category':'id_card',**values})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()
    def test_images_permissions_and_comment_lifecycle(self):
        item=self.create(); item_id=item['id']
        ids=[]
        for _ in range(5):
            response=self.client.post(f'/items/{item_id}/images',files={'file':('card.png',PNG,'image/png')})
            self.assertEqual(response.status_code,200,response.text);ids.append(response.json()['id'])
        self.assertEqual(self.client.post(f'/items/{item_id}/images',files={'file':('card.png',PNG,'image/png')}).status_code,422)
        self.assertEqual(len(self.client.get(f'/items/{item_id}').json()['images']),5)
        self.assertEqual(self.client.delete(f'/items/{item_id}/images/{ids[0]}').status_code,200)
        comment=self.client.post(f'/comments/{item_id}',json={'content':''}).json()[0]
        for _ in range(3):
            response=self.client.post(f"/comments/{comment['id']}/images",files={'file':('card.png',PNG,'image/png')})
            self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.client.post(f"/comments/{comment['id']}/images",files={'file':('card.png',PNG,'image/png')}).status_code,422)
        self.identity.id='stranger'
        self.assertEqual(self.client.delete(f"/delete-comment/{comment['id']}").status_code,403)
        self.identity.id='owner'
        self.assertEqual(self.client.delete(f"/delete-comment/{comment['id']}").status_code,200)
        self.assertEqual(self.db.query(models.CommentImage).count(),0)
        self.assertTrue(list(Path(self.temp.name).glob('*.png')))
    def test_rules_hybrid_and_feedback(self):
        item=self.create()
        solved=self.create(title='已解决校园卡')
        self.client.post(f"/items/{solved['id']}/status",json={'status':2})
        response=self.client.post('/matches/',data={'query_type':'0','description':'蓝色校园卡'},files={'images':('query.png',PNG,'image/png')})
        self.assertEqual(response.status_code,200,response.text)
        result=response.json();self.assertEqual(result['engine'],'rules')
        self.assertEqual(len(result['candidates']),1)
        self.assertEqual(result['candidates'][0]['item']['id'],item['id'])
        self.assertGreater(result['candidates'][0]['score'],0)
        candidate=result['candidates'][0]
        feedback={'candidate_id':candidate['candidate_id'],'feedback':'same'}
        self.assertEqual(self.client.post(f"/matches/{result['session_id']}/feedback",json=feedback).status_code,200)
        feedback['feedback']='not_same'
        self.assertEqual(self.client.post(f"/matches/{result['session_id']}/feedback",json=feedback).status_code,200)
        self.assertEqual(self.db.query(models.MatchFeedback).count(),1)
        self.identity.id='stranger'
        self.assertEqual(self.client.post(f"/matches/{result['session_id']}/feedback",json=feedback).status_code,404)
        self.identity.id='owner'
        with patch('sql_app.item_router.vision_scores',new=AsyncMock(return_value={item['id']:0.9})):
            hybrid=self.client.post('/matches/',json={'query_type':0,'description':'校园卡'}).json()
        self.assertEqual(hybrid['engine'],'hybrid')
        self.assertIn('image',hybrid['candidates'][0]['components'])
    def test_provider_failures(self):
        item=self.create(src='/images/card.png')
        Path(self.temp.name,'card.png').write_bytes(PNG)
        row=self.db.get(models.Item,item['id'])
        import httpx
        for failure in (httpx.ReadTimeout('timeout'), ValueError('invalid json')):
            with patch.dict(os.environ,{'AI_BASE_URL':'https://example.invalid/v1','AI_API_KEY':'test-only','AI_MODEL':'test'}), patch('sql_app.matching.httpx.AsyncClient.post',new=AsyncMock(side_effect=failure)):
                self.assertIsNone(asyncio.run(vision_scores('卡',[('image/png',PNG)],[row])))
    def test_location_validation_clear_and_paging(self):
        item=self.create(latitude=30,longitude=120)
        self.assertEqual(self.client.post(f"/items/put/{item['id']}",json={'latitude':None}).status_code,422)
        response=self.client.post(f"/items/put/{item['id']}",json={'latitude':None,'longitude':None})
        self.assertEqual(response.status_code,200,response.text);self.assertIsNone(response.json()['latitude'])
        self.assertEqual(self.client.get('/comments/mine/',params={'skip':-1}).status_code,422)
        self.assertEqual(self.client.post('/matches/',json={'query_type':0,'description':'校园卡','latitude':30}).status_code,422)

class MigrationTests(__import__('unittest').TestCase):
    def test_old_data_retained_and_idempotent(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder,'old.db');config=Config('alembic.ini')
            with patch.dict(os.environ,{'BUSINESS_DATABASE_URL':'sqlite:///'+db.as_posix()}):
                command.upgrade(config,'phase1_base')
                with __import__('contextlib').closing(sqlite3.connect(db)) as conn, conn:
                    conn.execute("INSERT INTO users(id,uuid,name,email) VALUES(1,'old','旧用户','old@example.com')")
                    conn.execute("INSERT INTO items(id,title,owner_id,type) VALUES(1,'旧钥匙','old',0)")
                    conn.execute("INSERT INTO images(id,url,item_id,owner_id) VALUES(1,'/images/old.png',1,'old')")
                    conn.execute("INSERT INTO comments(id,content,item_id,owner_id) VALUES(1,'旧留言',1,'old')")
                    conn.execute('DROP TABLE alembic_version')
                command.upgrade(config,'head');command.upgrade(config,'head')
                with __import__('contextlib').closing(sqlite3.connect(db)) as conn, conn:
                    self.assertEqual(conn.execute('SELECT title,category,status,latitude,longitude FROM items').fetchone(),('旧钥匙','other',0,None,None))
                    for table in ('users','items','images','comments'):self.assertEqual(conn.execute('SELECT count(*) FROM '+table).fetchone()[0],1)
                    self.assertEqual(conn.execute('SELECT version_num FROM alembic_version').fetchone()[0],'phase3_001')

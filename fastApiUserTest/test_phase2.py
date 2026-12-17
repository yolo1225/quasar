import unittest
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sql_app import models
from sql_app.item_router import app as router
from sql_app.crud import get_db
from auth.users import current_active_user

class PhaseTwoTests(unittest.TestCase):
    def setUp(self):
        self.engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
        models.Base.metadata.create_all(self.engine)
        self.db=sessionmaker(bind=self.engine)()
        self.db.add(models.User(uuid='owner',name='测试用户',email='test@example.com'))
        self.db.commit()
        app=FastAPI(); app.include_router(router)
        app.dependency_overrides[get_db]=lambda:self.db
        self.identity=SimpleNamespace(id='owner',is_superuser=False)
        app.dependency_overrides[current_active_user]=lambda:self.identity
        self.client=TestClient(app)
    def tearDown(self):
        self.db.close(); self.engine.dispose()
    def test_item_lifecycle_and_permissions(self):
        response=self.client.post('/items/',json={'title':'校园卡','type':0,'status':2})
        self.assertEqual(response.status_code,200,response.text)
        item=response.json(); self.assertEqual(item['status'],0)
        item_id=item['id']
        self.assertEqual(self.client.get(f'/items/{item_id}').status_code,200)
        self.assertEqual(len(self.client.get('/items/users/owner').json()),1)
        self.assertEqual(self.client.post(f'/items/{item_id}/status',json={'status':1}).json()['status'],1)
        self.assertEqual(self.client.post(f'/items/put/{item_id}',json={'title':'蓝色校园卡'}).json()['status'],1)
        self.identity.id='other'
        self.assertEqual(self.client.post(f'/items/{item_id}/status',json={'status':2}).status_code,403)
        self.assertEqual(self.client.get('/items/users/owner').status_code,403)
    def test_comments_and_filters(self):
        item=self.client.post('/items/',json={'title':'钥匙','type':1,'latitude':30,'longitude':120}).json()
        response=self.client.post(f"/comments/{item['id']}",json={'content':'请联系我','order':0,'hint':''})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(int(response.headers['X-Comment-ID']),response.json()[0]['id'])
        self.assertEqual(response.json()[0]['images'],[])
        self.assertEqual(len(self.client.get('/items/',params={'type':1,'latitude':30,'longitude':120,'radius_km':1}).json()),1)
        self.assertEqual(self.client.get('/items/',params={'latitude':100,'longitude':120}).status_code,422)

if __name__=='__main__': unittest.main()

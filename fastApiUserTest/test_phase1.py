"""阶段一接口回归。启动前切换到临时目录，不读取真实 SQLite 文件。"""
import asyncio
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run_checks():
    from fastapi.testclient import TestClient
    from main import app
    from auth.db import engine as auth_engine
    from sql_app.database import engine as business_engine
    with TestClient(app) as client:
        def account(email, name):
            response = client.post('/auth/register', json={'email': email, 'password': 'secret123', 'name': name})
            assert response.status_code == 201, response.text
            response = client.post('/auth/jwt/login', data={'username': email, 'password': 'secret123'})
            assert response.status_code == 200, response.text
            return {'Authorization': 'Bearer ' + response.json()['access_token']}
        owner = account('one@example.com', 'first-user')
        other = account('two@example.com', 'second-user')
        profile = client.get('/users/brief-mine/', headers=owner)
        assert profile.status_code == 200, profile.text
        assert profile.json()['name'] == 'first-user'
        user_uuid = profile.json()['uuid']
        assert client.post('/auth/register', json={'email': 'one@example.com', 'password': 'secret123'}).status_code == 400
        assert client.post('/auth/register', json={'email': 'short@example.com', 'password': '123'}).status_code == 400
        assert client.post('/auth/jwt/login', data={'username': 'one@example.com', 'password': 'wrong'}).status_code == 400
        assert client.get('/users/brief-mine/').status_code == 401
        assert client.post('/users/rename/', headers=owner, json={'name': 'renamed', 'avatar': ''}).status_code == 200
        assert client.get(f'/items/users/{user_uuid}').json() == []
        png = bytes.fromhex('89504e470d0a1a0a')
        response = client.post('/uploadimage/', headers=owner, files={'file': ('cover.png', png, 'image/png')})
        assert response.status_code == 200, response.text
        src = response.json()['src']
        assert client.get(src).content == png
        assert client.post('/uploadimage/', headers=owner, files={'file': ('test.txt', b'test', 'text/plain')}).status_code == 422
        assert client.post('/uploadimage/', headers=owner, files={'file': ('large.png', b'x' * (5 * 1024 * 1024 + 1), 'image/png')}).status_code == 413
        ids = []
        for item_type in [0, 1]:
            response = client.post('/items/', headers=owner, json={'title': 'wallet', 'description': 'library', 'content': 'black', 'type': item_type, 'src': src})
            assert response.status_code == 200, response.text
            ids.append(response.json()['id'])
        for item_type in [0, 1]:
            for keyword in ['wallet', 'library', 'black']:
                response = client.get('/items/', params={'type': item_type, 'keyword': keyword})
                assert response.status_code == 200, response.text
                assert len(response.json()) == 1 and response.json()[0]['type'] == item_type
            assert len(client.get(f'/items/users/{user_uuid}', params={'type': item_type, 'keyword': 'black'}).json()) == 1
        assert client.get('/items/', params={'keyword': 'no-match'}).json() == []
        item = ids[0]
        assert client.get(f'/items/{item}').status_code == 200
        assert client.get('/items/999999').status_code == 404
        assert client.post(f'/items/put/{item}', headers=other, json={'title': 'bad'}).status_code in (403, 404)
        assert client.delete(f'/deleteitem-byid/{item}', headers=other).status_code in (403, 404)
        assert client.post(f'/items/put/addstar/{item}').status_code == 401
        assert client.post(f'/items/put/addstar/{item}', headers=owner).json()['star'] == 1
        assert client.post(f'/items/put/{item}', headers=owner, json={'title': 'edited'}).status_code == 200
        assert client.get(f'/items/{item}').json()['title'] == 'edited'
        for item in ids:
            response = client.delete(f'/deleteitem-byid/{item}', headers=owner)
            assert response.status_code == 200, response.text
        assert client.post('/auth/jwt/logout', headers=owner).status_code == 204
        assert client.get('/openapi.json').status_code == 200
    business_engine.dispose()
    asyncio.run(auth_engine.dispose())
    print('PASS: phase-one HTTP checks (isolated SQLite databases)')


if __name__ == '__main__':
    if '--isolated' in sys.argv:
        run_checks()
    else:
        source = Path(__file__).resolve()
        with tempfile.TemporaryDirectory(prefix='lost-found-phase1-') as folder:
            result = subprocess.run([sys.executable, str(source), '--isolated'], cwd=folder)
        raise SystemExit(result.returncode)

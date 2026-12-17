"""Exercise real sign-in, SSE restart/replay, and restore in isolated storage."""
import asyncio
import argparse
import base64
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

import httpx

PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aXO0AAAAASUVORK5CYII='
)


def local_settings(folder):
    return {
        **os.environ,
        'APP_ENV': 'development', 'JWT_SECRET': uuid4().hex, 'CORS_ORIGINS': 'http://localhost:9000',
        'BUSINESS_DATABASE_URL': 'sqlite:///' + (folder / 'business.db').as_posix(),
        'AUTH_DATABASE_URL': 'sqlite+aiosqlite:///' + (folder / 'auth.db').as_posix(),
        'IMAGE_DIRECTORY': str(folder / 'images'),
        'ADMIN_USER_IDS': '', 'RETENTION_CLEANUP_INTERVAL_SECONDS': '0',
        'AI_BASE_URL': '', 'AI_API_KEY': '', 'AI_MODEL': '',
    }


def available_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


async def wait_ready(client, process):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError('isolated server exited during startup')
        try:
            response = await client.get('/health/ready')
            if response.status_code == 200:
                return response.json()
        except httpx.TransportError:
            pass
        await asyncio.sleep(0.1)
    raise RuntimeError('isolated server did not become ready')


@contextmanager
def server(settings, port):
    process = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'main:app', '--host', '127.0.0.1',
         '--port', str(port), '--log-level', 'warning'],
        env=settings,
    )
    try:
        yield process
    finally:
        process.terminate()
        process.wait(timeout=10)


async def account(client, role):
    email = f'{role}@example.com'
    password = uuid4().hex
    registration = await client.post('/auth/register', json={'email': email, 'password': password, 'name': role})
    registration.raise_for_status()
    login = await client.post('/auth/jwt/login', data={'username': email, 'password': password})
    login.raise_for_status()
    return registration.json()['id'], {'Authorization': 'Bearer ' + login.json()['access_token']}


async def event(lines, expected):
    async def read():
        data = {}
        async for line in lines:
            if not line:
                if data.get('event') == expected:
                    return int(data['id']), json.loads(data['data'])
                data = {}
            elif ': ' in line and not line.startswith(':'):
                key, value = line.split(': ', 1)
                data[key] = value
        raise AssertionError(f'SSE closed before receiving {expected}')

    return await asyncio.wait_for(read(), 12)


async def exercise(root):
    original = root / 'original'
    original.mkdir()
    settings = local_settings(original)
    subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], env=settings, check=True)
    port = available_port()
    base = f'http://127.0.0.1:{port}'
    async with httpx.AsyncClient(base_url=base, timeout=15, trust_env=False) as client:
        with server(settings, port) as process:
            ready = await wait_ready(client, process)
            assert ready['checks']['business_schema_and_outbox']
            assert (await client.get('/health/live')).json() == {'status': 'ok'}
            owner_id, owner = await account(client, 'owner')
            _, visitor = await account(client, 'visitor')
            admin_id, admin = await account(client, 'reviewer')
            item = (await client.post('/items/', json={'title': '临时测试线索', 'type': 0}, headers=owner)).raise_for_status().json()
            item_id = item['id']
            media = (await client.post(
                f'/items/{item_id}/images', files={'file': ('card.png', PNG, 'image/png')}, headers=owner,
            )).raise_for_status().json()
            url = f'/comments/stream/{item_id}'
            async with (
                client.stream('GET', url) as first,
                client.stream('GET', url) as second,
                client.stream('GET', '/notifications/stream', headers=owner) as notices,
            ):
                readers = first.aiter_lines(), second.aiter_lines(), notices.aiter_lines()
                await asyncio.gather(*(event(reader, 'cursor') for reader in readers))
                comment = (await client.post(
                    f'/comments/{item_id}', json={'content': '临时测试留言'}, headers=visitor,
                )).raise_for_status().json()[0]
                one, two, _ = await asyncio.gather(
                    event(readers[0], 'comment.created'), event(readers[1], 'comment.created'),
                    event(readers[2], 'notification.changed'),
                )
                assert one == two and one[1]['id'] == comment['id']
                await client.delete(f"/delete-comment/{comment['id']}", headers=visitor)
                deleted = await event(readers[0], 'comment.deleted')
                assert deleted[0] > one[0] and deleted[1]['id'] == comment['id']

        settings['ADMIN_USER_IDS'] = admin_id
        with server(settings, port) as process:
            await wait_ready(client, process)
            async with client.stream('GET', url, headers={'Last-Event-ID': str(one[0])}) as response:
                assert (await event(response.aiter_lines(), 'comment.deleted')) == deleted
            report = (await client.post('/reports/', json={
                'target_type': 'item', 'target_id': item_id, 'reason': 'other',
            }, headers=visitor)).raise_for_status().json()
            assert (await client.get('/admin/reports/', headers=visitor)).status_code == 403
            await client.post(f"/admin/reports/{report['id']}/resolve", json={
                'action': 'hide', 'note': '临时审核测试',
            }, headers=admin)
            assert (await client.get(f'/items/{item_id}')).status_code == 404
            assert (await client.get(media['url'])).status_code == 404
            (await client.post(f'/admin/items/{item_id}/visibility', json={
                'hidden': False, 'reason': '临时恢复测试',
            }, headers=admin)).raise_for_status()
            assert (await client.get(media['url'])).content == PNG

        snapshot = root / 'snapshot'
        recovered = root / 'recovered'
        from backup import copy_snapshot, restore

        copy_snapshot([original / 'business.db', original / 'auth.db'], original / 'images', snapshot)
        revision = restore(snapshot, recovered)
        assert revision == 'phase3_001'
        recovered_settings = local_settings(recovered) | {'JWT_SECRET': settings['JWT_SECRET']}
        with server(recovered_settings, port) as process:
            await wait_ready(client, process)
            assert (await client.get('/users/brief-mine/', headers=owner)).json()['uuid'] == owner_id
            assert (await client.get(media['url'])).content == PNG
            async with client.stream('GET', url, params={'after_id': one[0]}) as response:
                assert (await event(response.aiter_lines(), 'comment.deleted')) == deleted
            assert (await client.get('/notifications/', headers=owner)).json()['items']
        with closing(sqlite3.connect(recovered / 'business.db')) as db, db:
            db.execute("UPDATE outbox_events SET expires_at = '2000-01-01' WHERE id <= ?", (deleted[0],))
        with server(recovered_settings, port) as process:
            await wait_ready(client, process)
            async with client.stream('GET', url, params={'after_id': one[0]}) as response:
                cursor, _ = await event(response.aiter_lines(), 'resync_required')
                assert cursor >= deleted[0]


def serve_browser(root, port):
    settings = local_settings(root)
    settings['CORS_ORIGINS'] = (
        'http://localhost:9000,http://127.0.0.1:9000,'
        'http://localhost:9011,http://127.0.0.1:9011'
    )
    os.environ.update(settings)
    subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], env=settings, check=True)
    import uvicorn
    from fastapi.testclient import TestClient
    from auth.db import engine
    from main import app

    samples = (
        ('图书馆一楼遗失的蓝色校园卡', 0, '蓝色卡套，内侧有星星贴纸。', '图书馆一楼自习区', 'id_card'),
        ('体育馆外等候区的钥匙', 0, '三把钥匙，红色挂绳。', '体育馆东门', 'keys'),
        ('教学楼靠窗座位遗失的深蓝色折叠雨伞', 0, '木质把手，伞面有浅色格纹。', '第二教学楼', 'umbrella'),
        ('图书馆管理员交来一张蓝色校园卡', 1, '蓝色卡套，有星星贴纸。', '图书馆服务台', 'id_card'),
    )
    with TestClient(app) as client:
        headers = {}
        for account_name in ('campus-owner', 'campus-visitor', 'campus-reviewer'):
            email = f'{account_name}@example.com'
            password = 'test-only-UI-phase3'
            account_data = client.post('/auth/register', json={
                'email': email, 'password': password, 'name': account_name,
            }).raise_for_status().json()
            login = client.post('/auth/jwt/login', data={
                'username': email, 'password': password,
            }).raise_for_status().json()
            headers[account_name] = {'Authorization': 'Bearer ' + login['access_token']}
            if account_name == 'campus-reviewer':
                os.environ['ADMIN_USER_IDS'] = account_data['id']
        item_ids = []
        for title, item_type, description, location, category in samples:
            result = client.post('/items/', headers=headers['campus-owner'], json={
                'title': title, 'type': item_type, 'description': description,
                'location_text': location, 'category': category,
            }).raise_for_status().json()
            item_ids.append(result['id'])
        client.post(f'/comments/{item_ids[0]}', headers=headers['campus-visitor'], json={
            'content': '我在昨晚见到一张类似的卡，可以先与服务台核实。',
        }).raise_for_status()
        client.portal.call(engine.dispose)
    uvicorn.run(app, host='127.0.0.1', port=port)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--serve', action='store_true', help='启动使用隔离数据和测试账号的浏览器验收服务')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='quasar-phase3-') as folder:
        if args.serve:
            serve_browser(Path(folder), args.port)
        else:
            asyncio.run(exercise(Path(folder)))
            print('PASS: real auth, two comment streams, notification delivery, restart, moderation, backup/restore and resync')

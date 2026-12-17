import asyncio
from contextlib import asynccontextmanager, suppress
import logging
import os
from pathlib import Path
from tempfile import TemporaryFile

import uvicorn
from fastapi import FastAPI, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.cors import CORSMiddleware

from config import validate_startup_config
from auth import auth_router
from auth.db import create_db_and_tables, engine as auth_engine
from sql_app import community, evaluation, item_router, user_router
from sql_app.database import engine
from sql_app.events import retention_days
from sql_app.maintenance import cleanup_interval, run_cleanup

SCHEMA_REVISION = 'phase3_001'
logger = logging.getLogger(__name__)


def check_business_storage():
    with engine.connect() as connection:
        version = connection.execute(text('SELECT version_num FROM alembic_version')).scalar()
        connection.execute(text('SELECT id FROM outbox_events LIMIT 1'))
    return version == SCHEMA_REVISION


def check_image_storage():
    root = Path(os.getenv('IMAGE_DIRECTORY', 'images'))
    with TemporaryFile(dir=root) as probe:
        probe.write(b'1')
        probe.seek(0)
        return probe.read() == b'1'


async def cleanup_loop(app, interval):
    while True:
        try:
            counts = await asyncio.to_thread(run_cleanup)
            app.state.cleanup_ok = True
            if any(counts):
                logger.info('Retention removed events=%d read_notifications=%d', *counts)
        except (SQLAlchemyError, RuntimeError):
            app.state.cleanup_ok = False
            logger.error('Retention cleanup failed')
        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app):
    retention_days('OUTBOX_RETENTION_DAYS', 7)
    retention_days('READ_NOTIFICATION_RETENTION_DAYS', 180)
    interval = cleanup_interval()
    try:
        migrated = await asyncio.to_thread(check_business_storage)
    except SQLAlchemyError:
        migrated = False
    if not migrated:
        raise RuntimeError('业务库不可用或版本过旧，请检查数据库配置、备份并执行 python -m alembic upgrade head')
    await create_db_and_tables()
    try:
        Path(os.getenv('IMAGE_DIRECTORY', 'images')).mkdir(parents=True, exist_ok=True)
    except OSError:
        logger.error('Image storage is unavailable')
    app.state.cleanup_ok = True
    task = asyncio.create_task(cleanup_loop(app, interval)) if interval else None
    try:
        yield
    finally:
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=validate_startup_config(), allow_credentials=True,
    allow_methods=['*'], allow_headers=['*'], expose_headers=['X-Comment-ID'],
)


@app.get('/health/live')
def live():
    return {'status': 'ok'}


@app.get('/health/ready')
async def ready(response: Response):
    try:
        async with auth_engine.connect() as connection:
            await connection.execute(text('SELECT 1 FROM user LIMIT 1'))
        auth_ok = True
    except SQLAlchemyError:
        auth_ok = False
    try:
        business_ok = await asyncio.to_thread(check_business_storage)
    except SQLAlchemyError:
        business_ok = False
    try:
        images_ok = await asyncio.to_thread(check_image_storage)
    except OSError:
        images_ok = False
    checks = {
        'auth_database': auth_ok, 'business_schema_and_outbox': business_ok,
        'image_storage': images_ok, 'event_retention': app.state.cleanup_ok,
    }
    ok = all(checks.values())
    if not ok:
        response.status_code = 503
    ai_configured = all(os.getenv(key, '').strip() for key in ('AI_BASE_URL', 'AI_API_KEY', 'AI_MODEL'))
    return {'status': 'ready' if ok else 'unavailable', 'checks': checks,
            'optional_dependencies': {'ai': 'configured' if ai_configured else 'disabled', 'map': 'browser_managed'}}


for router in (auth_router.app, user_router.app, item_router.app, community.app, evaluation.app):
    app.include_router(router)


if __name__ == '__main__':
    uvicorn.run('main:app', host='0.0.0.0', port=8000, log_level='info', reload=True)

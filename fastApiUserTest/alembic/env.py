from logging.config import fileConfig
from alembic import context
from sqlalchemy import engine_from_config, pool
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from sql_app.models import Base
from sql_app.database import SQLALCHEMY_DATABASE_URL
from config import sqlite_url
from sql_app import models  # noqa: F401
config = context.config
database_url = sqlite_url('BUSINESS_DATABASE_URL', SQLALCHEMY_DATABASE_URL, ('sqlite', 'sqlite+pysqlite'))
config.set_main_option('sqlalchemy.url', database_url.replace('%', '%%'))
target_metadata = Base.metadata

def run_migrations_offline():
    context.configure(url=config.get_main_option('sqlalchemy.url'), target_metadata=target_metadata, literal_binds=True, dialect_opts={'paramstyle':'named'})
    with context.begin_transaction(): context.run_migrations()

def run_migrations_online():
    connectable=engine_from_config(config.get_section(config.config_ini_section), prefix='sqlalchemy.', poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction(): context.run_migrations()
    connectable.dispose()
if context.is_offline_mode(): run_migrations_offline()
else: run_migrations_online()

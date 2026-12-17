"""Create or restore a coordinated local snapshot while the app is stopped."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3

from sqlalchemy.engine import make_url

from auth.db import DATABASE_URL as AUTH_DATABASE_URL
from sql_app.database import SQLALCHEMY_DATABASE_URL

DATABASE_FILES = ('business.db', 'auth.db')


def db_path(url):
    path = make_url(url).database
    if not path or path == ':memory:' or path.startswith('file:'):
        raise ValueError('备份工具需要普通 SQLite 文件路径')
    return Path(path).resolve()


def copy_database(source, destination):
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as original:
        with closing(sqlite3.connect(destination)) as copy:
            original.backup(copy)
            if copy.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise ValueError('SQLite 文件完整性检查失败')


def business_revision(database):
    with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as connection:
        version = connection.execute('SELECT version_num FROM alembic_version').fetchone()
    if version is None:
        raise ValueError('业务库没有迁移版本')
    return version[0]


def ignore_links(folder, names):
    return [name for name in names if Path(folder, name).is_symlink()]


def copy_snapshot(sources, images, destination):
    destination = destination.resolve()
    images = images.resolve()
    if destination == images or images in destination.parents:
        raise ValueError('快照目录必须位于上传目录之外')
    destination.mkdir(parents=True, exist_ok=False)
    for source, filename in zip(sources, DATABASE_FILES, strict=True):
        copy_database(source, destination / filename)
    if images.is_dir():
        shutil.copytree(images, destination / 'images', ignore=ignore_links)
    else:
        (destination / 'images').mkdir()
    revision = business_revision(destination / DATABASE_FILES[0])
    (destination / 'manifest.json').write_text(
        json.dumps({'format': 1, 'business_revision': revision}, indent=2),
        encoding='utf-8',
    )
    return revision


def restore(snapshot, destination):
    snapshot = snapshot.resolve()
    manifest = json.loads((snapshot / 'manifest.json').read_text(encoding='utf-8'))
    revision = business_revision(snapshot / DATABASE_FILES[0])
    if manifest != {'format': 1, 'business_revision': revision}:
        raise ValueError('快照清单与业务库版本不一致')
    if snapshot == destination.resolve() or snapshot in destination.resolve().parents:
        raise ValueError('恢复目标必须是快照目录之外的新目录')
    return copy_snapshot([snapshot / name for name in DATABASE_FILES], snapshot / 'images', destination)


def main():
    parser = argparse.ArgumentParser(description='服务停止后备份数据，或恢复到新目录。')
    modes = parser.add_subparsers(dest='mode', required=True)
    modes.add_parser('backup').add_argument('destination', type=Path)
    restore_parser = modes.add_parser('restore')
    restore_parser.add_argument('snapshot', type=Path)
    restore_parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    try:
        if args.mode == 'backup':
            revision = copy_snapshot(
                [db_path(SQLALCHEMY_DATABASE_URL), db_path(AUTH_DATABASE_URL)],
                Path(os.getenv('IMAGE_DIRECTORY', 'images')), args.destination,
            )
        else:
            revision = restore(args.snapshot, args.destination)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f'未完成快照操作：{error}\n')
    print(f'已完成，业务库迁移版本 {revision}')


if __name__ == '__main__':
    main()

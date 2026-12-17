"""Load and validate configuration before the application initializes."""
import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

load_dotenv(Path(__file__).resolve().parent / '.env', override=False)

DEVELOPMENT_JWT_SECRET = 'local-development-secret-change-before-deployment-32chars'
DEFAULT_CORS_ORIGINS = 'http://localhost:9000,http://127.0.0.1:9000'


def sqlite_url(key, default, drivers):
    value = os.getenv(key, default).strip()
    try:
        url = make_url(value)
        if (
            url.drivername in drivers
            and not url.host
            and url.username is None
            and url.password is None
            and url.port is None
            and url.database
        ):
            return value
    except (ArgumentError, ValueError):
        pass
    raise RuntimeError(f'{key} 必须是带数据库路径的 SQLite URL')


def cors_origins():
    value = os.getenv('CORS_ORIGINS', DEFAULT_CORS_ORIGINS)
    origins = [origin.strip() for origin in value.split(',')]
    for origin in origins:
        try:
            url = urlsplit(origin)
            port = url.port
            if (
                url.scheme in ('http', 'https')
                and url.hostname
                and url.username is None
                and url.password is None
                and not url.path
                and origin == f'{url.scheme}://{url.netloc}'
                and not any(char.isspace() or char in '*\\' for char in origin)
                and (port is None or port > 0)
            ):
                continue
        except ValueError:
            pass
        raise RuntimeError('CORS_ORIGINS 必须是逗号分隔的 HTTP(S) 来源，且不含路径或通配符')
    return origins


def jwt_secret():
    value = os.getenv('JWT_SECRET', DEVELOPMENT_JWT_SECRET)
    if not value.strip():
        raise RuntimeError('JWT_SECRET 不能为空')
    if os.getenv('APP_ENV', 'development') == 'production' and (
        len(value.strip()) < 32
        or value == DEVELOPMENT_JWT_SECRET
        or value.startswith('replace-with-')
    ):
        raise RuntimeError('生产环境 JWT_SECRET 必须使用至少 32 字符的自定义密钥')
    return value


def validate_startup_config():
    environment = os.getenv('APP_ENV', 'development')
    if environment not in ('development', 'production'):
        raise RuntimeError('APP_ENV 必须为 development 或 production')
    jwt_secret()
    origins = cors_origins()
    if environment == 'production' and (
        not os.getenv('CORS_ORIGINS') or any(not origin.startswith('https://') for origin in origins)
    ):
        raise RuntimeError('生产环境必须显式配置 HTTPS CORS_ORIGINS')
    if not os.getenv('IMAGE_DIRECTORY', 'images').strip():
        raise RuntimeError('IMAGE_DIRECTORY 不能为空')
    return origins


if __name__ == '__main__':
    try:
        validate_startup_config()
        sqlite_url('BUSINESS_DATABASE_URL', 'sqlite:///./user_items.db', ('sqlite', 'sqlite+pysqlite'))
        sqlite_url('AUTH_DATABASE_URL', 'sqlite+aiosqlite:///./auth_user.db', ('sqlite+aiosqlite',))
    except RuntimeError as error:
        raise SystemExit(str(error)) from None

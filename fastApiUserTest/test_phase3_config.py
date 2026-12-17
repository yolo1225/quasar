import os
import unittest
from unittest.mock import patch

from config import DEVELOPMENT_JWT_SECRET, sqlite_url, validate_startup_config


class PhaseThreeConfigTests(unittest.TestCase):
    def test_development_defaults(self):
        with patch.dict(os.environ, clear=True):
            self.assertEqual(
                validate_startup_config(),
                ['http://localhost:9000', 'http://127.0.0.1:9000'],
            )

    def test_production_configuration(self):
        settings = {
            'APP_ENV': 'production',
            'JWT_SECRET': 'synthetic-test-value-' * 2,
            'CORS_ORIGINS': 'https://campus.example',
        }
        with patch.dict(os.environ, settings, clear=True):
            self.assertEqual(validate_startup_config(), ['https://campus.example'])

    def test_production_rejects_insecure_configuration(self):
        settings = {'APP_ENV': 'production', 'JWT_SECRET': 'synthetic-test-value-' * 2}
        cases = (
            ('JWT_SECRET', DEVELOPMENT_JWT_SECRET),
            ('JWT_SECRET', 'replace-with-a-random-secret'),
            ('CORS_ORIGINS', '*'),
            ('CORS_ORIGINS', 'http://campus.example'),
            ('CORS_ORIGINS', 'https://campus.example/discover'),
        )
        for key, value in cases:
            with self.subTest(key=key, value=value):
                with patch.dict(os.environ, {**settings, key: value}, clear=True):
                    with self.assertRaisesRegex(RuntimeError, key):
                        validate_startup_config()

    def test_database_validation_does_not_echo_connection_url(self):
        with patch.dict(os.environ, {'BUSINESS_DATABASE_URL': 'postgresql://example.invalid/db'}):
            with self.assertRaisesRegex(RuntimeError, '^BUSINESS_DATABASE_URL 必须是带数据库路径的 SQLite URL$'):
                sqlite_url('BUSINESS_DATABASE_URL', '', ('sqlite',))

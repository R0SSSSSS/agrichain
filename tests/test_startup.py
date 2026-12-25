"""Use clean subprocesses so the test-mode app cannot mask a Vercel startup failure."""
import os
import subprocess
import sys
import unittest

BASE = """
from app import app, db
app.testing = True
client = app.test_client()
home = client.get('/')
assert home.status_code == 200 and b'Local harvest' in home.data
assert client.get('/etabo-health').data == b'E-TABO/1'
assert client.get('/icons/icon-192.png').status_code == 200
assert client.get('/manifest.webmanifest').status_code == 200
assert 'SUPABASE_DATABASE_URL' not in home.text
"""
CLOSED = """
assert 'sqlalchemy' not in app.extensions
assert not app.secret_key
assert b'temporarily unavailable' in home.data
assert b'href="/login"' not in home.data
assert b'never-print-this' not in home.data
for url in ['/login','/register','/admin','/marketplace','/orders','/media/test.jpg']:
    page = client.get(url)
    assert page.status_code == 503, (url, page.status_code)
    assert b'never-print-this' not in page.data
    assert 'no-store' in page.headers['Cache-Control']
assert client.post('/register',data={'role':'buyer'}).status_code == 503
assert client.get('/does-not-exist').status_code == 404
"""
OPEN = """
from sqlalchemy.exc import OperationalError
from unittest.mock import patch
assert b'Shop produce' in home.data
with app.app_context():
    assert db.engine.dialect.name == 'postgresql'
    assert db.engine.dialect.driver == 'psycopg'
    assert db.engine.url.query['sslmode'] == 'require'
    assert 'pgbouncer' not in db.engine.url.query
    assert client.get('/login').status_code == 200
    assert client.get('/register').status_code == 200
    with patch.object(db.engine, 'connect', side_effect=OperationalError('query', {}, Exception('never-print-this'))):
        res = client.post('/login',data={'username':'tester','password':'test'})
        assert res.status_code == 503
        assert b'never-print-this' not in res.data
        assert client.get('/').status_code == 200
"""


class ColdStart(unittest.TestCase):
    def launch(self, script, **variables):
        env = {key: os.environ[key] for key in ('PATH','PYTHONPATH','SYSTEMROOT') if key in os.environ}
        env.update(VERCEL='1', VERCEL_ENV='preview', ETABO_LOCAL_TEST='1', **variables)
        cmd = [sys.executable] + (['-S'] if sys.flags.no_site else []) + ['-c',BASE+script]
        process = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=30)
        self.assertNotIn('never-print-this',process.stderr)
        self.assertEqual(process.returncode,0,process.stderr)

    def test_missing_credentials(self):
        self.launch(CLOSED)
        self.launch(CLOSED, SECRET_KEY='short', SUPABASE_DATABASE_URL='postgresql://user@db.invalid/test')
        self.launch(CLOSED, SECRET_KEY='x'*40)

    def test_invalid_configuration(self):
        for bad in ('never-print-this', 'sqlite:///:memory:', 'postgres://user@db.invalid:bad/test'):
            self.launch(CLOSED, SECRET_KEY='x'*40, SUPABASE_DATABASE_URL=bad)

    def test_postgres_initialization_and_outage(self):
        for name in ['SUPABASE_DATABASE_URL','DATABASE_URL','POSTGRES_URL']:
            self.launch(OPEN, SECRET_KEY='x'*40, **{name:'postgres://user@db.invalid:6543/test?pgbouncer=true'})

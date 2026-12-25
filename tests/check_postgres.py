"""Run only against an isolated PostgreSQL server created by this script."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import subprocess
import unittest
import psycopg
from sqlalchemy import inspect
from sqlalchemy.engine import URL

base = Path(__file__).resolve().parents[1]
sql = (base/'supabase/setup.sql').read_text()
bindir = Path(subprocess.check_output(['pg_config','--bindir'],text=True).strip())
for k in list(os.environ):
    if k.startswith(('PG','SUPABASE_','POSTGRES_','VERCEL')) or k in {'DATABASE_URL','SECRET_KEY'}:
        del os.environ[k]
os.environ.update(PYTHON_DOTENV_DISABLED='1',ETABO_LOCAL_TEST='1',ADMIN_USERNAME='reviewer',
                  ADMIN_MASTER_KEY='example-review-login')

with TemporaryDirectory(prefix='etabo-',dir='/tmp') as tmp:
    cluster = Path(tmp)/'db'
    subprocess.run([bindir/'initdb', '-D', cluster, '-U','postgres','--auth-local=trust',
                    '--auth-host=reject','--no-locale','-E','UTF8'],check=True)
    ctl = [bindir/'pg_ctl', '-D',cluster,'-w']
    subprocess.run(ctl+['-l',str(Path(tmp)/'test.log'),'-o',f"-k {tmp} -c listen_addresses=''","start"],check=True)
    try:
        with psycopg.connect(host=tmp,user='postgres',dbname='postgres',autocommit=True) as cx:
            cx.execute('CREATE ROLE anon')
            cx.execute('CREATE ROLE authenticated')
            cx.execute('ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO anon, authenticated')
            cx.execute('ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO anon, authenticated')
            cx.execute(sql)
            print("Initial schema applied to temporary PostgreSQL.")
            try:
                cx.execute(sql)
                raise AssertionError('Expected duplicate setup to abort')
            except psycopg.errors.RaiseException as err:
                assert 'E-TABO objects already exist' in str(err)
                cx.execute('ROLLBACK')
            tables = cx.execute("""SELECT relname,relrowsecurity FROM pg_class
                WHERE relnamespace='public'::regnamespace AND relkind='r'""").fetchall()
            assert len(tables)==12 and all(secure for _,secure in tables)
            for role in ('anon','authenticated'):
                for name,_ in tables:
                    table = f'public."{name}"'
                    assert not cx.execute("SELECT has_table_privilege(%s,%s,'SELECT, INSERT, UPDATE, DELETE')",(role,table)).fetchone()[0]
                    assert not cx.execute("SELECT has_sequence_privilege(%s, pg_get_serial_sequence(%s,'id'), 'USAGE, SELECT, UPDATE')",(role,table)).fetchone()[0]
            print("Verified all 12 tables, RLS, browser role restrictions and repeat-run protection.")

        import config
        uri = URL.create('postgresql+psycopg',username='postgres',database='postgres',query={'host':tmp})
        with patch.object(config,'settings',return_value=(uri,{})):
            from test_build import Marketplace,app,db
        class PostgresFlow(Marketplace):
            def setUp(self):
                app.config.update(TESTING=True)
                self.ctx=app.app_context()
                self.ctx.push()
                self.c=app.test_client()
                assert db.engine.url==uri
                inspector=inspect(db.engine)
                assert set(inspector.get_table_names())==set(db.metadata.tables)
                for name,table in db.metadata.tables.items():
                    actual = {col['name']:col for col in inspector.get_columns(name)}
                    assert set(actual)==set(table.columns.keys()),name
                    for col in table.columns:
                        assert actual[col.name]['nullable']==col.nullable, (name,col.name)
                    fks = {(fk['constrained_columns'][0],fk['referred_table']) for fk in inspector.get_foreign_keys(name)}
                    assert fks=={(fk.parent.name,fk.column.table.name) for fk in table.foreign_keys}, name
            def tearDown(self):
                db.session.remove()
                db.engine.dispose()
                self.ctx.pop()
        result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([PostgresFlow('test_round_trip')]))
        assert result.wasSuccessful()
        print("Passed the full farmer, admin, buyer and delivery test on PostgreSQL.")
    finally:
        subprocess.run(ctl+['stop','-m','fast'],check=True)

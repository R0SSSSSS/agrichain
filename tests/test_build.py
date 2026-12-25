from io import BytesIO
from unittest.mock import patch, MagicMock
import json
import os
import unittest
from PIL import Image

# Never use deployment secrets or a live database in this suite.
os.environ.pop('VERCEL', None)
os.environ.update(ETABO_LOCAL_TEST="1", ADMIN_USERNAME="reviewer",
                  ADMIN_MASTER_KEY="example-review-login", SUPABASE_URL="",
                  SUPABASE_SERVICE_ROLE_KEY="", PYTHON_DOTENV_DISABLED="1")
from app import app, db, Order, Product, OrderDelivery, DeliveryProof
from config import settings

class Marketplace(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.ctx = app.app_context()
        self.ctx.push()
        self.assertEqual(str(db.engine.url), 'sqlite:///:memory:')
        db.create_all()
        self.c = app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def page(self, route):
        with self.c.get(route) as response:
            self.assertEqual(response.status_code, 200, route)
            return response.data

    def login(self, name):
        self.c.get('/logout')
        r = self.c.post('/login',data=dict(username=name, password='example-review-login'))
        self.assertEqual(r.status_code,302,name)

    def test_config(self):
        with patch.dict(os.environ, VERCEL='1', SECRET_KEY='z'*40, SUPABASE_DATABASE_URL='', DATABASE_URL=''):
            with self.assertRaises(RuntimeError):
                settings()
            os.environ['SUPABASE_DATABASE_URL']='postgresql://user@db.invalid:6543/test'
            url, opts = settings()
            self.assertEqual(url.drivername, 'postgresql+psycopg')
            self.assertEqual(url.query['sslmode'], 'require')
            self.assertIsNone(opts['connect_args']['prepare_threshold'])

    def test_install(self):
        for name in app.jinja_env.list_templates():
            app.jinja_env.get_template(name)
        self.assertIn(b'E-TABO', self.page('/'))
        self.assertEqual(self.page('/etabo-health'), b'E-TABO/1')
        for url in ['/login','/register?role=farmer','/register?role=buyer','/']:
            self.assertIn(b'manifest.webmanifest',self.page(url))
        manifest=json.loads(self.page('/manifest.webmanifest'))
        self.assertEqual(manifest['display'],'standalone')
        for icon in manifest['icons']:
            with Image.open(BytesIO(self.page(icon['src']))) as img:
                self.assertEqual('%dx%d'%img.size,icon['sizes'])
        for url in ['/static/etabo.css','/static/style.css','/static/harvest.svg','/static/mark.svg','/static/install.js','/sw.js','/offline.html']:
            self.assertGreater(len(self.page(url)),100)
        self.assertEqual(self.c.get('/media/no.jpg').status_code,302)
        self.assertEqual(self.c.post('/login',headers={'Origin':'https://unrelated.invalid'}).status_code,403)

    def test_round_trip(self):
        for name in ('farmer','buyer','other'):
            role = 'buyer' if name=='other' else name
            r=self.c.post('/register',data=dict(username=name, role=role, location='Lianga', password='example-review-login'))
            self.assertEqual(r.status_code,302)
        self.login('farmer')
        self.page('/dashboard')
        self.page('/add_product')
        sample = BytesIO()
        Image.new('RGB', (48,48), 'orange').save(sample, 'PNG')
        sample.seek(0)
        with patch.dict(os.environ,SUPABASE_URL='https://example.invalid',SUPABASE_SERVICE_ROLE_KEY='fake'),patch('storage.requests.post') as upload:
            upload.return_value.status_code=200
            self.c.post('/add_product',data=dict(name='Mango',price='80',quantity='20',unit='piece',image=(sample,'crop.png')))
            self.assertTrue(upload.called)
            self.assertTrue(upload.call_args.kwargs['data'].startswith(b'\xff\xd8'))
        self.assertEqual(Product.query.one().review.status,'Pending')
        self.page('/dashboard')
        self.login('buyer')
        self.assertNotIn(b'Mango', self.page('/marketplace'))
        self.login('reviewer')
        self.page('/admin')
        self.c.post('/admin/products/1/review', data={'action':'approve'})
        self.assertEqual(Product.query.one().review.status,'Approved')
        self.login('buyer')
        self.assertIn(b'Mango',self.page('/marketplace'))
        self.page('/order/1')
        self.c.post('/order/1',data=dict(quantity='3',shipping_address='Market road',contact_number='000'))
        self.assertEqual(Order.query.one().total_price,240)
        self.assertEqual(OrderDelivery.query.one().shipping_address,'Market road')
        self.page('/orders')
        self.page('/order_detail/1')
        self.login('farmer')
        for url in ['/farmer_orders','/analytics','/market_insights','/notifications','/dashboard','/complaints']:
            self.page(url)
        self.c.post('/approve_order/1')
        self.assertEqual(Order.query.one().status,'Approved')
        self.assertEqual(Product.query.one().quantity,17)
        self.page('/order_detail/1')
        self.assertEqual(self.c.get('/orders/1/receipt').status_code,302)
        self.c.post('/order_detail/1', data=dict(action='update_delivery',delivery_status='Out for Delivery'))
        self.assertEqual(OrderDelivery.query.one().status, 'Out for Delivery')
        proof = BytesIO()
        Image.new('RGB', (48,48), 'yellow').save(proof, 'PNG')
        proof.seek(0)
        with patch.dict(os.environ,SUPABASE_URL='https://example.invalid',SUPABASE_SERVICE_ROLE_KEY='fake'),patch('storage.requests.post') as upload:
            upload.return_value.status_code=200
            self.c.post('/order_detail/1', data=dict(action='update_delivery',delivery_status='Delivered',proof_image=(proof,'delivery.png')))
            self.assertTrue(upload.called)
        self.assertEqual(OrderDelivery.query.one().status, 'Delivered')
        path = '/media/' + DeliveryProof.query.one().image
        self.page('/orders/1/receipt')
        self.login('buyer')
        self.page('/orders/1/receipt')
        with patch('storage.download',return_value='authorized proof') as download:
            self.assertEqual(self.page(path),b'authorized proof')
            self.login('other')
            self.assertEqual(self.c.get(path).status_code,404)
            download.assert_called_once()
        self.login('reviewer')
        self.page('/admin')
        self.page('/admin/reports/download')
        self.page('/admin/reports/training-data/download')

"""Exercise installed-shell behavior using the runner's local Chrome and an isolated app."""
import os
import threading
os.environ['ETABO_LOCAL_TEST']='1'
os.environ['PYTHON_DOTENV_DISABLED']='1'
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from app import app
from models import db

with app.app_context():
    assert str(db.engine.url) == 'sqlite:///:memory:'
    db.create_all()

server = make_server("127.0.0.1",0,app,threaded=True)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
base='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as playwright:
    browser=playwright.chromium.launch(channel='chrome',headless=True)
    context=browser.new_context()
    page=context.new_page()
    page.set_default_timeout(10000)
    page.route('https://**/*',lambda r:r.abort())
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    for width in (360,390,768,1366):
        page.set_viewport_size({'width':width,'height':840})
        page.goto(base,wait_until='domcontentloaded')
        assert page.locator('h1').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        page.get_by_text("Shop produce",exact=False).first.click()
        assert page.locator('input[value=buyer]').is_checked()
    page.goto(base)
    page.wait_for_function("!!navigator.serviceWorker.controller")
    assert page.evaluate("navigator.serviceWorker.ready.then(r=>!!r.active)")
    assert page.evaluate("caches.keys().then(k=>k.includes('etabo-shell-v1'))")
    # Chrome's worker can still reach localhost in simulated offline mode.
    # Stop the HTTP listener to exercise a real network failure.
    server.shutdown()
    server.server_close()
    page.goto(base+'/orders')
    assert 'offline' in page.locator('h1').inner_text().lower()
    assert not errors, errors
    print('Chrome verified responsive layout, role selection, installation assets and offline navigation.')
    browser.close()

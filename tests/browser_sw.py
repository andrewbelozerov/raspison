"""Real Chromium ServiceWorker/CacheStorage lifecycle; local secure-context HTTP.
Fixtures are immutable public release assets; API calls never reach production.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
import shutil, json, hashlib, re, time
from playwright.sync_api import sync_playwright

P=Path(__file__).resolve().parents[1]
INFO=json.loads((P/'build-info.json').read_text())
BASE=INFO['baseline_release']; NEW=INFO['release']
checks=[]
def ok(s): checks.append(s);print('PASS',s,flush=True)
class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def log_message(self,*args):pass
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ship(root,html,sw,release):
    target=root/'releases'/release/'payload.html'
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(html,target)
    shutil.copyfile(html,root/'index.html')
    (root/'sw.next').write_bytes(sw.read_bytes());(root/'sw.next').replace(root/'sw.js')
STATUS="""async ()=>{const m=new MessageChannel();return await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('status timeout')),5000);m.port1.onmessage=e=>{clearTimeout(timer);resolve(e.data)};navigator.serviceWorker.controller.postMessage({type:'status'},[m.port2])})}"""
with TemporaryDirectory() as tmp, sync_playwright() as pw:
    root=Path(tmp)
    # Main's fixed assets and baseline hashes must match before any test is run.
    assets=json.loads(re.search(r'ASSETS=(\[.*?\]), BASE=',(P/'baseline/sw.js').read_text()).group(1))
    for a in assets[1:]:
        src=P/'qa-fixtures'/a['path'];assert sha(src)==a['sha256'],a['path']
        dest=root/a['path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
    assert sha(P/'baseline/index.html')==INFO['baseline_html_sha256']
    assert sha(P/'deploy/index.html')==INFO['html_sha256']
    ship(root,P/'baseline/index.html',P/'baseline/sw.js',BASE)
    http=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
    Thread(target=http.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{http.server_port}/'
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    c=b.new_context(service_workers='allow')
    c.route('https://**/*',lambda r:r.abort())
    p=c.new_page();p.goto(url,wait_until='domcontentloaded')
    p.wait_for_function('!!navigator.serviceWorker.controller',timeout=20000)
    assert p.evaluate(STATUS)=={'release':BASE,'ready':True};ok('baseline installs and verifies all cached assets')
    assert p.evaluate('typeof MatthewP2ReF')=='undefined'
    ship(root,P/'deploy/index.html',P/'deploy/sw.js',NEW)
    p.evaluate('navigator.serviceWorker.getRegistration().then(r=>r.update()).then(()=>true)')
    p.wait_for_function('navigator.serviceWorker.getRegistration().then(r=>!!r.waiting)',timeout=20000)
    assert p.evaluate(STATUS)=={'release':BASE,'ready':True};ok('new release waits without replacing active baseline')
    caches=p.evaluate('caches.keys()');assert any(BASE in x for x in caches) and any(NEW in x for x in caches)
    p.close()
    # Allow browser's asynchronous client removal and natural waiting-worker activation.
    # No skipWaiting, unregister, stopping workers or artificial cache changes.
    time.sleep(2)
    for attempt in range(5):
        p=c.new_page()
        try:
            resp=p.goto(url,wait_until='domcontentloaded',timeout=15000)
            p.wait_for_function('!!navigator.serviceWorker.controller',timeout=10000)
            status=p.evaluate(STATUS)
            print('activation probe',attempt,status,'from_sw',resp.from_service_worker,flush=True)
            if status=={'release':NEW,'ready':True}:break
        except Exception as exc: print('activation probe exception',attempt,repr(exc),flush=True)
        p.close();time.sleep(2)
    else:raise AssertionError('new controller not active after closing all app clients')
    ok('browser naturally activates the new release after old client closes')
    c.set_offline(True)
    resp=p.reload(wait_until='domcontentloaded',timeout=15000)
    p.wait_for_function('!!navigator.serviceWorker.controller',timeout=10000)
    assert p.evaluate(STATUS)=={'release':NEW,'ready':True}
    assert resp.from_service_worker
    assert hashlib.sha256(resp.body()).hexdigest()==INFO['html_sha256']
    assert p.evaluate('typeof MatthewP2ReF')=='object';ok('candidate starts offline from exact verified cached HTML')
    p.wait_for_function('caches.keys().then(keys=>keys.some(k=>k.includes('+json.dumps(NEW)+'))&&!keys.some(k=>k.includes('+json.dumps(BASE)+')))')
    ok('old release cache removed only after new activation')
    c.close();b.close();http.shutdown()
(P/'evidence').mkdir(exist_ok=True)
(P/'evidence/browser-sw-results.json').write_text(json.dumps({'status':'PASS','count':len(checks),'checks':checks,'scope':'real Chromium SW and CacheStorage; loopback secure context; fixed public assets; external API blocked'},ensure_ascii=False,indent=2))

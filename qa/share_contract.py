import hashlib,json,re,shutil,tempfile,threading,functools,pathlib
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
OLD=ROOT/'old-baseline'
OUT=ROOT/'share-evidence';OUT.mkdir(exist_ok=True)
results=[]
def record(name): results.append(name); print('PASS',name,flush=True)
def manifest(root):
    sw=(root/'sw.js').read_text()
    release=re.search(r'const RELEASE="([^"]+)"',sw)[1]
    assets=json.loads(re.search(r'ASSETS=(\[.*?\]), BASE=',sw)[1])
    for a in assets:
        f=root/a['path']
        assert hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256'],a['path']
    return release,assets[0]['path']
release,payload=manifest(ROOT)
assert (ROOT/'index.html').read_bytes()==(ROOT/payload).read_bytes()
assert release=='SCHOOL-UI-05-R5.30-T142-RC5'
source=(ROOT/'index.html').read_text()
assert not re.search(r'(?:https?://(?:t\.me|wa\.me|(?:www\.)?whatsapp\.com|(?:www\.)?facebook\.com/sharer|(?:www\.)?messenger\.com)|function fallbackLinks)',source,re.I)
record('immutable payload: byte identity, all asset hashes, no known direct share routes')
def init(ctx,mode):
    ctx.add_init_script("""window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();e.stopImmediatePropagation()},true);Object.defineProperty(navigator,'install',{value:undefined,configurable:true});localStorage.setItem('raspison.school.install.seen.v1','1');""")
    ctx.add_init_script("""(()=>{const mode=MODE;window.shareCalls=[];Object.defineProperty(navigator,'share',{configurable:true,value:mode==='unavailable'?undefined:async d=>{window.shareCalls.push(d);if(mode==='reject')throw new DOMException('Test rejection','NotAllowedError');if(mode==='abort')throw new DOMException('Test cancel','AbortError')}});Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>mode!=='unavailable'})})()""".replace('MODE',json.dumps(mode)))
def intro(page):
    d=page.locator('[data-menu04=intro]')
    if d.is_visible():
        d.locator('[data-field=role]').select_option('parent')
        d.locator('[data-field=duration]').select_option('30')
        d.get_by_role('button',name='К расписанию',exact=True).click()
        d.wait_for(state='hidden')
def share(page):
    intro(page)
    page.locator('[data-action=settings]').click()
    page.locator('[data-menu-key=share]').click()
    d=page.locator('[data-menu04=share]');d.wait_for();return d
def neutral(d):
    assert d.locator('a[href],form[action],iframe,object,embed').count()==0
    # Allowlist the actual share actions, rather than banning just two providers.
    names=d.locator('button').evaluate_all("(bs)=>bs.map(b=>({text:b.textContent.trim(),title:b.getAttribute('aria-label')}))")
    assert all(n['text'] in ('Отправить ссылку','Копировать','QR-код','Показать адрес','Скрыть адрес','Скрыть','Показать ссылку','Скрыть ссылку','') for n in names),names
    assert all(n['text'] or n['title'] in ('Закрыть','Назад') for n in names),names
    assert d.get_by_role('button',name='Копировать',exact=True).is_visible()
    assert d.get_by_role('button',name='QR-код',exact=True).is_visible()
def status(page):
    return page.evaluate("""async()=>{const c=navigator.serviceWorker.controller;if(!c)return null;return await new Promise((resolve,reject)=>{const m=new MessageChannel();m.port1.onmessage=e=>resolve(e.data);c.postMessage({type:'status'},[m.port2]);setTimeout(()=>resolve(null),2000)})}""")
def controlled(page,expected):
    page.wait_for_function("!!navigator.serviceWorker.controller",timeout=15000)
    for i in range(12):
        s=status(page)
        if s and s['release']==expected and s['ready']:return
        page.wait_for_timeout(250)
    raise AssertionError(f'wrong shell {s}, expected {expected}')
class MigrationHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        # The test swaps files within the same second. Never return a false 304
        # for a worker script based on checkout timestamps.
        if self.path.split('?')[0].endswith('/sw.js'):
            for key in ('If-Modified-Since','If-None-Match'):
                if key in self.headers:del self.headers[key]
        super().do_GET()
    def end_headers(self):
        if self.path.split('?')[0].endswith('/sw.js'):
            self.send_header('Cache-Control','no-store')
        super().end_headers()
def serve(root):
    h=functools.partial(MigrationHandler,directory=str(root))
    server=ThreadingHTTPServer(('127.0.0.1',0),h)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server,'http://127.0.0.1:'+str(server.server_port)
def setup_page(ctx,url):
    page=ctx.new_page();page.set_default_timeout(10000);page.goto(url+'/index.html',wait_until='domcontentloaded');intro(page);return page
with sync_playwright() as p:
    browser=p.chromium.launch()
    srv,url=serve(ROOT)
    try:
        for mode in ('native','unavailable','reject','abort'):
            for theme in ('light','dark'):
                ctx=browser.new_context(viewport={'width':390,'height':950},device_scale_factor=1,is_mobile=True,has_touch=True,color_scheme=theme,locale='ru-RU',timezone_id='Asia/Tbilisi',permissions=['clipboard-read','clipboard-write'],user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36')
                init(ctx,mode)
                page=setup_page(ctx,url)
                d=share(page);neutral(d)
                page.screenshot(path=str(OUT/f'{mode}-{theme}.png'))
                send=d.get_by_role('button',name='Отправить ссылку',exact=True)
                if mode=='unavailable':assert send.count()==0
                else:
                    send.click()
                    assert page.evaluate('window.shareCalls.length')==1
                    assert page.evaluate('!!window.shareCalls[0].url')
                    if mode=='native':
                        d.wait_for(state='hidden')
                        d=share(page)
                    elif mode=='reject':
                        d.wait_for();assert send.count()==0;neutral(d)
                    else:
                        d.wait_for();assert send.is_visible();neutral(d)
                d.get_by_role('button',name='Копировать',exact=True).click()
                assert page.evaluate("navigator.clipboard.readText()")
                d.get_by_role('button',name='QR-код',exact=True).click()
                assert d.locator('.m-qr svg').is_visible()
                neutral(d)
                page.keyboard.press('Escape');d.wait_for(state='hidden')
                page.locator('[data-action=settings]').click()
                page.locator('[data-menu-key=install]').click()
                inst=page.locator('[data-menu04=install]');inst.wait_for()
                assert inst.locator('details,summary').count()==0
                assert not inst.get_by_text('Не получается?',exact=True).count()
                record(mode+'-'+theme)
                ctx.close()
    finally:srv.shutdown()
    # Real migration on same origin from R5.30 to the candidate, without skipWaiting.
    old_release,old_payload=manifest(OLD)
    with tempfile.TemporaryDirectory() as tmp:
        live=pathlib.Path(tmp)
        for path in ('index.html','sw.js','manifest.webmanifest','weather-source.html','icons','releases'):
            src=OLD/path
            if src.is_dir():shutil.copytree(src,live/path)
            else:shutil.copy2(src,live/path)
        srv,url=serve(live)
        ctx=browser.new_context(viewport={'width':390,'height':950},locale='ru-RU',permissions=['clipboard-read','clipboard-write'])
        init(ctx,'unavailable')
        try:
            page=setup_page(ctx,url);page.evaluate('navigator.serviceWorker.ready');page.reload(wait_until='domcontentloaded')
            controlled(page,old_release)
            d=share(page);assert d.locator('a[href]').count()>0
            record('baseline old fallback reproduced under real service worker')
            for path in ('index.html','sw.js',payload):
                dest=live/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/path).read_bytes())
            import urllib.request
            with urllib.request.urlopen(url+'/sw.js') as response:
                assert response.status==200
                assert response.read()==(ROOT/'sw.js').read_bytes()
            page.evaluate('async()=>{const r=await navigator.serviceWorker.ready;await r.update()}')
            page.wait_for_function('navigator.serviceWorker.getRegistration().then(r=>!!r.waiting)',timeout=20000)
            # Observe real activation without introducing another in-scope client.
            # A new navigation while the old worker is retiring can keep it alive.
            observer=ctx.new_page()
            cdp=ctx.new_cdp_session(observer)
            versions={}
            def on_versions(event):
                for v in event['versions']:versions[v['versionId']]=v
            cdp.on('ServiceWorker.workerVersionUpdated',on_versions)
            cdp.send('ServiceWorker.enable')
            old_active={v['versionId'] for v in versions.values() if v.get('status')=='activated'}
            page.close()
            for _ in range(60):
                observer.wait_for_timeout(500)
                active=[v for v in versions.values() if v.get('scriptURL')==url+'/sw.js' and v.get('status')=='activated']
                pending=[v for v in versions.values() if v.get('scriptURL')==url+'/sw.js' and v.get('status') in ('installing','installed','activating')]
                if not pending and any(v.get('versionId') not in old_active for v in active):break
            print('SW versions after closing all scoped clients:',json.dumps(list(versions.values())),flush=True)
            page=observer
            page.goto(url+'/index.html',wait_until='domcontentloaded')
            controlled(page,release)
            assert page.locator('meta[name=schedule-release]').get_attribute('content')==release
            neutral(share(page))
            record('real service-worker upgrade R5.30 -> RC5')
            ctx.set_offline(True)
            page.reload(wait_until='domcontentloaded')
            controlled(page,release)
            assert page.locator('meta[name=schedule-release]').get_attribute('content')==release
            neutral(share(page))
            page.screenshot(path=str(OUT/'offline-after-migration.png'))
            record('offline reload: no provider fallback after migration')
        finally:ctx.close();srv.shutdown()
    browser.close()
(OUT/'results.json').write_text(json.dumps({'pass':results},ensure_ascii=False,indent=2))

"""Candidate browser acceptance using actual HTML, real IndexedDB, CDP touch input and mocked authoritative API.
No production write or live network. Installation display-mode simulated only; no real device claims.
"""
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
import json,shutil
from playwright.sync_api import sync_playwright,expect
P=Path(__file__).resolve().parents[1]; OUT=P/'evidence'; OUT.mkdir(exist_ok=True)
READER='https://andrewbelozerov.github.io/raspison/'; TEACHER='https://raspison-network-n01-lab.andrew-belozerov.workers.dev/'
DATE='2026-12-21'; checks=[]
def ok(label): checks.append(label);print('PASS',label,flush=True)
class Mount:
 def __init__(self,b,*,theme='light',lang='ru',standalone=True,teacher=False,baseline=False,viewport=(390,844)):
    self.origin=TEACHER if teacher else READER;self.teacher=teacher;self.requests=[];self.records={};self.mode='ok';self.hold=[];self.posts=[];self.errors=[]
    self.c=b.new_context(viewport=dict(zip(('width','height'),viewport)),locale=lang,timezone_id='Asia/Tbilisi',color_scheme=theme,has_touch=True,is_mobile=True,service_workers='block',device_scale_factor=1)
    self.c.add_init_script("""window.SCHEDULE_CLOCK=()=>new Date('2026-12-21T10:54:00+04:00'); const mm=window.matchMedia.bind(window); if(%s)window.matchMedia=q=>q==='(display-mode: standalone)'?{matches:true,media:q,addEventListener(){},removeEventListener(){},addListener(){},removeListener(){}}:mm(q);""" % ('true' if standalone else 'false'))
    src=P/('baseline/index.html' if baseline else 'deploy/index.html')
    def route(r):
        u=r.request.url
        if u==self.origin+'qa-seed':return r.fulfill(status=200,content_type='text/html',body='<!doctype html><title>QA</title>')
        if u==self.origin:return r.fulfill(status=200,content_type='text/html',body=src.read_bytes())
        if u.startswith(TEACHER+'api/session'):return r.fulfill(json={'teacher':self.teacher})
        if r.request.method=='POST':self.posts.append(u);return r.abort()
        if u.startswith(TEACHER+'api/day?'):
            d=parse_qs(urlsplit(u).query)['date'][0];self.requests.append(d)
            if self.mode=='hold':self.hold.append((r,d));return
            return self.reply(r,d)
        return r.abort()
    self.c.route('**/*',route);self.p=self.c.new_page();self.p.set_default_timeout(10000);self.p.on('pageerror',lambda e:self.errors.append(str(e)))
    self.p.goto(self.origin+'qa-seed')
    self.p.evaluate('''async ({theme,lang})=>new Promise((resolve,reject)=>{
      const r=indexedDB.open('raspison.school-fork.personal.v2',5);
      r.onerror=()=>reject(r.error);r.onupgradeneeded=()=>r.result.createObjectStore('document');
      r.onsuccess=()=>{const db=r.result,tx=db.transaction('document','readwrite'),s=tx.objectStore('document');
      const state={schemaVersion:5,scheduleVersions:[],dateOverrides:{},readiness:{},preferences:{departureTime:'12:45',locale:lang,theme,adultMode:false},bells:{},preparationMarks:{}};
      s.put({rev:0,raw:JSON.stringify(state)},'school-schedule.school-fork.personal.v1');s.put(true,'menu04.departureConfirmed.v1');
      tx.oncomplete=()=>{db.close();resolve()};tx.onerror=()=>reject(tx.error)};
    })''',{'theme':theme,'lang':lang})
    self.p.goto(self.origin,wait_until='domcontentloaded')
    self.p.wait_for_function('!!window.App&&!!document.querySelector("#app .schedule-content")')
    if teacher:self.p.wait_for_function('RaspisonNetwork.isTeacher()')
    self.p.wait_for_function('!document.querySelector("dialog[open]")')
    self.p.evaluate('(d)=>App.select(d)',DATE)
    self.p.wait_for_timeout(500);self.requests.clear();self.cdp=self.c.new_cdp_session(self.p)
 def reply(self,r,d):
    if self.mode=='error': return r.fulfill(status=503,body='unavailable',headers={'Access-Control-Allow-Origin':'*'})
    if self.mode=='malformed':return r.fulfill(json={'date':d,'state':{'revision':3}},headers={'Access-Control-Allow-Origin':'*'})
    return r.fulfill(json={'date':d,'state':self.records.get(d)},headers={'Access-Control-Allow-Origin':'*'})
 def release(self):
    self.mode='ok'
    for r,d in self.hold:self.reply(r,d)
    self.hold.clear()
 def run(self):return self.p.evaluate('App.manualRefresh()')['status']
 def begin(self):self.p.evaluate('void App.manualRefresh()')
 def wait_state(self,state):self.p.wait_for_function('(s)=>document.querySelector(".p2ref-indicator")?.dataset.state===s',arg=state)
 def hidden(self):self.p.wait_for_function('document.querySelector(".p2ref-indicator").hidden')
 def send_touch(self,kind,ps):self.cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[{'x':x,'y':y,'id':i} for i,(x,y) in enumerate(ps)]})
 def touch(self,points):
    # CDP touch input produces trusted mobile touch and pointer events.
    self.send_touch('touchStart',[points[0]])
    for pt in points[1:]:self.send_touch('touchMove',[pt]);self.p.wait_for_timeout(30)
    self.send_touch('touchEnd',[])
 def startpoint(self):
    # Pull from the first lesson title, not an arbitrary artificial surface.
    target=self.p.locator('.lesson-list .slot-title').first
    if not target.count():target=self.p.locator('.schedule-content').first
    box=target.bounding_box();x=max(32,min(box['x']+25,self.p.viewport_size['width']-32));y=box['y']+box['height']/2
    return x,y
 def close(self):assert not self.errors,self.errors;assert not self.posts,self.posts;self.c.close()
def record(rev=1,manual='19:00'):
 return {'date':DATE,'revision':rev,'sourceRelease':'SCHOOL-UI-05-R5.30','draft':{'operations':[],'manual':manual}}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 a=Mount(b);p=a.p
 p.screenshot(path=str(OUT/'idle-light.png'))
 assert a.run()=='unchanged' and a.requests==[DATE];a.hidden();ok('manual revalidation checks selected day once')
 a.requests.clear();a.records[DATE]=record()
 assert a.run()=='changed';assert p.locator('.net-time').first.inner_text()=='19:00';a.hidden();ok('valid update renders authoritative confirmed time')
 a.mode='error';a.requests.clear();assert a.run()=='failed';assert p.locator('.net-time').first.inner_text()=='19:00';p.screenshot(path=str(OUT/'failure-light.png'));a.hidden();ok('503 preserves last confirmed schedule and shows failure')
 a.mode='malformed';assert a.run()=='failed';assert p.locator('.net-time').first.inner_text()=='19:00';a.hidden();ok('malformed response rejected')
 a.mode='ok';a.records[DATE]=record(1,'18:50');assert a.run()=='failed';a.hidden();ok('same revision inconsistent response rejected')
 a.records[DATE]=record(2,'18:50');a.mode='hold';a.requests.clear();a.begin();a.wait_state('busy');p.wait_for_timeout(200);a.begin();p.wait_for_timeout(150);assert a.requests==[DATE],a.requests;p.screenshot(path=str(OUT/'busy-light.png'));a.release();a.wait_state('ok');assert p.locator('.net-time').first.inner_text()=='18:50';a.hidden();ok('concurrent manual calls deduplicate and show real progress')
 x,y=a.startpoint();print('target',x,y,p.evaluate('([x,y])=>document.elementFromPoint(x,y).outerHTML.slice(0,300)',[x,y]),flush=True)
 a.requests.clear();a.mode='hold';a.send_touch('touchStart',[(x,y)]);a.send_touch('touchMove',[(x,y+14)]);a.send_touch('touchMove',[(x,y+36)]);a.wait_state('pull');p.screenshot(path=str(OUT/'pull-light.png'));a.send_touch('touchMove',[(x,y+94)]);a.wait_state('ready');p.screenshot(path=str(OUT/'ready-light.png'));assert a.requests==[];a.send_touch('touchEnd',[]);a.wait_state('busy');p.wait_for_timeout(200);assert a.requests==[DATE],a.requests;a.release();a.wait_state('ok');p.screenshot(path=str(OUT/'success-light.png'));a.hidden();ok('trusted vertical CDP gesture starts exactly one revalidation only on release')
 a.requests.clear();a.touch([(x,y),(x,y+14),(x,y+32)]);p.wait_for_timeout(400);assert a.requests==[];ok('short gesture cancels')
 a.touch([(x,y),(x,y+15),(x,y+100),(x,y+20)]);p.wait_for_timeout(400);assert a.requests==[];ok('reversal below threshold cancels')
 # Navigate using a trusted horizontal swipe, verify no manual status.
 a.touch([(x,y),(x+15,y),(x+70,y),(x+115,y)]);p.wait_for_timeout(600);assert p.evaluate('App.selectedDate')=='2026-12-20',p.evaluate('App.selectedDate');assert p.locator('.p2ref-indicator').is_hidden();ok('existing horizontal day navigation survives')
 p.evaluate('(d)=>App.select(d)',DATE);p.wait_for_timeout(400);a.requests.clear()
 p.locator('[data-action=view]').click();p.wait_for_timeout(400);a.requests.clear();assert p.evaluate('App.viewMode')=='week';assert a.run() in ('changed','unchanged');assert set(a.requests)==set(['2026-12-21','2026-12-22','2026-12-23','2026-12-24','2026-12-25']),a.requests;a.hidden();ok('weekly refresh checks visible five days')
 a.close()
 # Browser mode: gesture not intercepted, explicit action routes to same coordinator.
 a=Mount(b,standalone=False,theme='dark');p=a.p;x,y=a.startpoint();a.touch([(x,y),(x,y+15),(x,y+45),(x,y+100)]);p.wait_for_timeout(500);assert a.requests==[];ok('ordinary browser does not intercept native refresh')
 p.locator('[data-action=settings]').click();p.locator('[data-menu-key=refresh]').wait_for();assert p.locator('[data-menu-key=refresh] svg').count()==1;p.screenshot(path=str(OUT/'menu-dark.png'));a.mode='hold';p.locator('[data-menu-key=refresh]').focus();p.keyboard.press('Enter');a.wait_state('busy');p.wait_for_timeout(200);assert a.requests==[DATE],a.requests;a.release();a.hidden();ok('menu action is functional and keyboard-accessible')
 a.mode='hold';a.begin();a.wait_state('busy');p.screenshot(path=str(OUT/'busy-dark.png'));a.release();a.hidden();a.close()
 # Locale and teacher roles
 for lang in ['uk','ka']:
    a=Mount(b,lang=lang);p=a.p;p.locator('[data-action=settings]').click();label=p.locator('[data-menu-key=refresh]').inner_text();assert label=={'uk':'Оновити','ka':'განახლება'}[lang],label;a.mode='hold';p.locator('[data-menu-key=refresh]').click();a.wait_state('busy');p.wait_for_timeout(200);assert a.requests==[DATE],a.requests;a.release();a.hidden();a.close();ok(lang+' localized manual command')
 a=Mount(b,teacher=True);p=a.p;assert a.run()=='unchanged';a.hidden();p.get_by_role('button',name='Изменить',exact=True).first.click();assert a.run()=='cancelled';assert not a.posts;p.screenshot(path=str(OUT/'teacher-draft.png'));a.close();ok('teacher refresh read-only, blocked while editing')
 b.close()
(OUT/'browser-results.json').write_text(json.dumps({'status':'PASS','count':len(checks),'checks':checks,'constraints':'CDP Chromium; mocked API; standalone display-mode simulated'},ensure_ascii=False,indent=2))

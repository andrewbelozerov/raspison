import json, pathlib, traceback, re, os
from playwright.sync_api import sync_playwright,expect
R=pathlib.Path('.');E=R/'android-ux01/out/evidence';E.mkdir(exist_ok=True)
old=(R/'index.html').read_text();new=(R/'android-ux01/out/public/index.html').read_text()
results=[];fails=[]
def rec(name,**data):
 results.append(dict(check=name,status='PASS',**data));print('PASS',name,flush=True)
def mount(b,source,role,theme,device,locale='ru',intro=False):
 c=b.new_context(**device,locale='ru-RU',timezone_id='Asia/Tbilisi',color_scheme=theme)
 p=c.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.evaluate("""({teacher})=>{const data={};for(const name of ['localStorage','sessionStorage'])Object.defineProperty(window,name,{value:{getItem:k=>data[k]??null,setItem:(k,v)=>{data[k]=String(v)},removeItem:k=>delete data[k],clear:()=>Object.keys(data).forEach(k=>delete data[k]),key:i=>Object.keys(data)[i]??null,get length(){return Object.keys(data).length}},configurable:true});window.qa={teacher,shares:[]};window.SCHEDULE_CLOCK=()=>new Date('2026-12-17T08:00:00Z');window.fetch=async(url,opts={})=>{const u=new URL(String(url),'https://network.test/');if(u.hostname!=='network.test')throw Error('fixture offline');if(u.pathname==='/api/session')return new Response(JSON.stringify({teacher:window.qa.teacher}));if(u.pathname==='/api/day')return new Response(JSON.stringify({date:u.searchParams.get('date'),state:null}));throw Error('external network omitted');};Object.defineProperty(navigator,'share',{value:async(d)=>window.qa.shares.push(d),configurable:true});Object.defineProperty(navigator,'canShare',{value:()=>true,configurable:true});Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.qa.copied=t}},configurable:true});}""",dict(teacher=role=='teacher'))
 anchor='scope.ScheduleStorage=create(()=>scope.localStorage,()=>Model);';assert source.count(anchor)==1
 storage="""const qaState=Model.defaults();qaState.preferences={...qaState.preferences,locale:%s,theme:%s,adultMode:%s};let qaRev=0;let qaCurrent=qaState;const qaRead=()=>({state:qaCurrent,rev:qaRev,warning:'',introPending:%s,setupComplete:%s});scope.ScheduleStorage={load:async()=>qaRead(),read:async()=>qaRead(),update:async(fn)=>{qaCurrent=fn({state:qaCurrent,rev:qaRev});qaRev++;return qaRead()},finishIntro:async()=>{}};"""%(json.dumps(locale),json.dumps(theme),'true' if role=='parent' else 'false','true' if intro else 'false','false' if intro else 'true')
 s=source.replace(anchor,anchor+storage).replace("new URL('api/'+path,new URL('./',location.href))","new URL('api/'+path,'https://network.test/')")
 s=s.replace('const teacherHost=location.origin===TEACHER_ORIGIN, readerHost=location.origin===READER_ORIGIN;', 'const teacherHost='+('true' if role=='teacher' else 'false')+', readerHost='+('false' if role=='teacher' else 'true')+';')
 s=s.replace("new URL('/api/'+path,TEACHER_ORIGIN)","new URL('/api/'+path,'https://network.test/')")
 a=s.index('const n=navigator,secure=');z=s.index(';',a)+1;s=s[:a]+"const n=navigator,secure=true,address=canonical('https://network.test/');"+s[z:]
 s=s.replace("if(secure&&'serviceWorker'in n)n.serviceWorker.register('./sw.js',{scope:'./',updateViaCache:'none'}).catch(()=>{});",'')
 p.set_content(s,wait_until='domcontentloaded',timeout=30000);p.wait_for_function('!!window.App && !!document.querySelector("#app .schedule-content")',timeout=15000)
 if role=='teacher':p.wait_for_function('RaspisonNetwork.isTeacher()',timeout=6000)
 return c,p,errors
def menu(p):
 p.evaluate('RaspisonDelivery.openMenu()');d=p.locator('dialog[data-menu04=root][open]');expect(d).to_be_visible(timeout=5000);return d
def geom(d):
 return d.locator('.m-choice').evaluate_all("""els=>els.map(e=>{let r=e.getBoundingClientRect(),s=e.querySelector('select');return {field:s.dataset.field,x:r.x,y:r.y,w:r.width,h:r.height,options:[...s.options].map(o=>[o.value,o.textContent])}})""")
def field(d,k):return d.locator('[data-android-field='+k+']')
def opened(p,d,k):
 field(d,k).tap();lst=d.locator('[data-radix-popper-content-wrapper]>[role=dialog][data-state=open]');expect(lst).to_be_visible(timeout=6000);assert lst.count()==1
 assert d.locator('select[data-field='+k+']').evaluate('(e)=>e.inert && e.tabIndex===-1')
 assert lst.evaluate('(e)=>!!e.closest("dialog[open]")')
 return lst
def choose(p,d,k,v):
 lst=opened(p,d,k);lst.locator('[data-option-id="'+v+'"]').tap();expect(p.locator('dialog[open] [data-radix-popper-content-wrapper]>[role=dialog][data-state=open]')).to_have_count(0,timeout=5000)
def shot(p,n):p.screenshot(path=str(E/(n+'.png')),timeout=15000)

# Additional acceptance only; exact final shell. No production access.
import hashlib
assert hashlib.sha256(new.encode()).hexdigest()=="6fb166a65b8ce8c0fcb9abdeff371397951adcc1306a796c0386afe3d0d5ccea"
POP='[data-radix-popper-content-wrapper]>[role=dialog][data-state=open]'
def opened(p,d,k):
 f=field(d,k);f.tap(timeout=3000);lst=d.locator(POP);expect(lst).to_be_visible(timeout=3000);return lst
def dimensions(p,lst):
 return lst.evaluate("""e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,vw:innerWidth,vh:innerHeight,scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,options:[...e.querySelectorAll('[data-option-id]')].map(o=>({id:o.dataset.optionId,h:o.getBoundingClientRect().height}))}}""")
def check(case,fn):
 try:fn();rec(case)
 except Exception as e:
  fails.append(dict(check=case,error=str(e),trace=traceback.format_exc()));print("FAIL",case,str(e),flush=True)
  try:shot(p,case+'-fail')
  except:pass
with sync_playwright() as pw:
 b=pw.webkit.launch(headless=True)
 for theme in ['light','dark']:
  for width,height,zoom in [(390,664,100),(320,568,200)]:
   tag=f'ios-{theme}-{width}-{zoom}'
   dev=dict(pw.devices['iPhone 13']);dev.pop('default_browser_type',None);dev['viewport']={'width':width,'height':height};dev['device_scale_factor']=1
   try:
    c,p,err=mount(b,new,'parent',theme,dev)
    p.evaluate('(z)=>document.documentElement.style.setProperty("font-size",z+"%","important")',zoom)
    d=menu(p)
    def geometry():
     global d
     for k in ['lang','theme','role','duration','num']:
      f=field(d,k);f.scroll_into_view_if_needed();lst=opened(p,d,k)
      m=dimensions(p,lst);print('DIM',tag,k,json.dumps(m),flush=True)
      shot(p,tag+'-'+k)
      assert m['x']>=-1 and m['y']>=-1 and m['x']+m['w']<=m['vw']+1 and m['y']+m['h']<=m['vh']+1, (k,m)
      assert m['scrollWidth']<=m['clientWidth']+1,(k,m)
      assert all(o['h']>=43 for o in m['options']),(k,m)
      p.keyboard.press('Escape');expect(d.locator(POP)).to_have_count(0,timeout=3500);expect(d).to_be_visible()
    check(tag+'-bounds-touch-targets',geometry)
    def outside():
     if d.locator(POP).count():p.keyboard.press('Escape')
     field(d,'lang').scroll_into_view_if_needed();lst=opened(p,d,'lang')
     rect=lst.bounding_box();r=d.bounding_box()
     # Tap a non-interactive label area inside the original menu, outside popup.
     pt=d.locator('.m-row-label').first.bounding_box()
     x=pt['x']+5;y=pt['y']+pt['height']/2
     assert not(rect['x']<=x<=rect['x']+rect['width'] and rect['y']<=y<=rect['y']+rect['height'])
     p.touchscreen.tap(x,y);expect(d.locator(POP)).to_have_count(0,timeout=3500);expect(d).to_be_visible()
     assert p.evaluate('App.state.preferences.locale')=='ru'
    check(tag+'-outside-dismiss',outside)
    def duration():
     if d.locator(POP).count():p.keyboard.press('Escape')
     field(d,'duration').scroll_into_view_if_needed();lst=opened(p,d,'duration')
     target=lst.locator('[data-option-id="30"]');target.scroll_into_view_if_needed();target.tap(timeout=3000)
     expect(d.locator(POP)).to_have_count(0,timeout=3500)
     p.wait_for_function('App.state.preferences.departureTime==="12:35"',timeout=3500)
    check(tag+'-duration-selection',duration)
    def themechange():
     if d.locator(POP).count():p.keyboard.press('Escape')
     field(d,'theme').scroll_into_view_if_needed();lst=opened(p,d,'theme')
     v='dark' if theme=='light' else 'light'
     lst.locator('[data-option-id="'+v+'"]').tap(timeout=3000)
     p.wait_for_function('App.state.preferences.theme==='+json.dumps(v),timeout=3500)
     expect(d).to_be_visible();assert not err,err
    check(tag+'-theme-selection',themechange)
    c.close()
   except Exception as e:
    fails.append(dict(check=tag,error=str(e),trace=traceback.format_exc()));print("FAIL",tag,str(e),flush=True)
    try:c.close()
    except:pass
 b.close()
(E/'ios-extra-results.json').write_text(json.dumps(dict(results=results,failures=fails),ensure_ascii=False,indent=2))
print('IOS EXTRA',len(results),'PASS',len(fails),'FAIL',flush=True)
if fails:raise SystemExit(1)

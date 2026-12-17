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
with sync_playwright() as pw:
 engines=[('ios-webkit',pw.webkit,dict(pw.devices['iPhone 13']))]
 for engine,bt,dev in engines:
  try:
   dev.pop('default_browser_type',None);b=bt.launch(headless=True)
  except Exception as e:
   fails.append(dict(engine=engine,error=str(e)));continue
  for theme in ['light','dark']:
   for role in ['parent','student','teacher']:
    tag=engine+'-'+theme+'-'+role
    try:
     c,p,err=mount(b,old,role,theme,dev);d=menu(p);before=geom(d)
     if role=='parent':shot(p,tag+'-before-closed')
     c.close()
     c,p,err=mount(b,new,role,theme,dev);d=menu(p);after=geom(d);assert before==after,(before,after)
     expected=['lang','theme','num'] if role=='teacher' else ['lang','theme','role','duration','num'];assert [x['field'] for x in after]==expected
     assert d.locator('[data-android-field]').count()==len(expected)
     if role=='parent':shot(p,tag+'-after-closed')
     for k in expected:
      lst=opened(p,d,k)
      opts=lst.locator('[data-option-id]').evaluate_all('es=>es.map(e=>e.dataset.optionId)')
      assert opts==[v for v,t in next(x['options'] for x in before if x['field']==k) ],(k,opts)
      if role=='parent' and k in ['lang','theme']:shot(p,tag+'-after-'+k)
      p.keyboard.press('Escape');expect(d.locator('[data-radix-popper-content-wrapper]>[role=dialog][data-state=open]')).to_have_count(0,timeout=6000);expect(d).to_be_visible()
     rec(tag+' geometry, all options, Escape',fields=expected)
     choose(p,d,'theme','dark' if theme=='light' else 'light')
     p.wait_for_function('App.state.preferences.theme === '+json.dumps('dark' if theme=='light' else 'light'))
     d=p.locator('dialog[data-menu04=root][open]');choose(p,d,'lang','uk');p.wait_for_function('App.state.preferences.locale === "uk"')
     choose(p,d,'lang','ka');p.wait_for_function('App.state.preferences.locale === "ka"')
     choose(p,d,'lang','ru');p.wait_for_function('App.state.preferences.locale === "ru"')
     choose(p,d,'num','student');p.wait_for_function('App.state.preferences.numbering === "student"')
     assert not err,err
     rec(tag+' settings transactions')
     c.close()
    except Exception as e:
     fails.append(dict(check=tag,error=str(e),trace=traceback.format_exc()))
     try:shot(p,tag+'-failure');c.close()
     except:pass
  b.close()
(E/'results.json').write_text(json.dumps(dict(results=results,failures=fails),ensure_ascii=False,indent=2))
print('QA results',len(results),'PASS',len(fails),'FAIL',flush=True)
for f in fails:print(json.dumps(f,ensure_ascii=False),flush=True)
if fails:raise SystemExit(1)

from pathlib import Path
import hashlib,re,json
P=Path(__file__).resolve().parent
base=P/'baseline'
s=(base/'index.html').read_text()
assert hashlib.sha256((base/'index.html').read_bytes()).hexdigest()=='a12f0c3ab2f2718db6b56a17f3bf34f781fa6a64c889faa9a30774e70272b7e7'
old='NETWORK-N01-RELEASE01-RC1.5-CINEMA03'
new='NETWORK-N01-RELEASE01-RC1.6-P2REF01'
def rep(a,b):
 global s
 n=s.count(a)
 assert n==1,(n,a[:140])
 s=s.replace(a,b,1)
s=s.replace(old,new)
rep('REL01 RC1.5 CINEMA03','REL01 RC1.6 P2REF01')
# Embed one independent module; no external dependency / SW asset addition.
rep('<script>(()=>{// Shared deterministic day-state engine.', '<style id="matthew-p2ref-css">'+(P/'p2ref.css').read_text()+'</style><script id="matthew-p2ref">'+(P/'p2ref.js').read_text()+'</script><script>(()=>{// Shared deterministic day-state engine.')
rep('const RaspisonIcon=(()=>{const paths=Object.freeze({', 'const RaspisonIcon=(()=>{const paths=Object.freeze({'+json.dumps('refresh-cw')+':'+json.dumps('<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M3 21v-5h5"/>')+',')
rep('"download":"download","copy":"copy"','"download":"download","refresh":"refresh-cw","copy":"copy"')
rep(" if(secure){z.append(mlink(mt(16)", """ if(app.manualRefreshAvailable()){const refresh=mlink(MatthewP2ReF.words(lang()).action,'refresh',()=>{if(!mIsOwner(c)||mLocked(c)||c.dirty)return;c.d.addEventListener('close',()=>setTimeout(()=>void app.manualRefresh(),0),{once:true});c.d.close();},'refresh','command');z.append(refresh);}
 if(secure){z.append(mlink(mt(16)""")
# Extend the existing route and request singleton, not a second client. Deadline includes JSON body.
a=s.index('async function api(path,options={})')
b=s.index('function decorate(base)',a)
s=s[:a]+'''async function api(path,options={},json=false){const reading=/^day\\?date=\\d{4}-\\d{2}-\\d{2}$/.test(path)&&(!options.method||options.method==='GET');if(!teacherHost&&(!readerHost||!reading))throw Error('network route denied');const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),4500);try{const r=await fetch(new URL('/api/'+path,TEACHER_ORIGIN),{...options,credentials:teacherHost?'same-origin':'omit',cache:'no-store',redirect:'error',signal:controller.signal});if(!json)return r;if(!r.ok)throw Error('HTTP '+r.status);return await r.json();}finally{clearTimeout(timer)}}
async function getSession(force=false){if(!teacherHost)return 'skipped';if(sessionPull)return sessionPull;if(!force&&Date.now()-lastSession<30000)return 'skipped';lastSession=Date.now();const epoch=sessionEpoch;sessionPull=(async()=>{try{const x=await api('session',{},true);if(typeof x.teacher!=='boolean')throw Error('invalid session');if(epoch!==sessionEpoch)return 'failed';online=true;const changed=x.teacher!==teacher;setSession(x.teacher);return changed?'changed':'unchanged';}catch{if(epoch===sessionEpoch)sessionUnavailable();return 'failed';}finally{sessionPull=null}})();return sessionPull;}
let baseForDate=null,volatileConfirmed=false;
function fingerprint(r){return r?JSON.stringify([r.date,r.sourceRelease,r.revision,r.updatedAt??null,r.draft?.manual,Array.isArray(r.draft?.operations)?r.draft.operations.map(op=>[op?.slot,op?.mode]):null]):'null';}
async function pull(date,force=false){if(!readerHost&&!teacherHost)return 'skipped';if(requests.has(date))return requests.get(date);if(!force&&Date.now()-(lastPull.get(date)||0)<30000)return 'skipped';lastPull.set(date,Date.now());const before=fingerprint(saved[date]);const task=(async()=>{try{
 const x=await api('day?date='+encodeURIComponent(date),{},true);if(x.date!==date||!(x.state===null||validRecord(x.state,date)))throw Error('invalid record');
 if(x.state){const base=baseForDate?.(date);if(!base)throw Error('base unavailable');project(base,x.state.draft);}
 const old=saved[date],current=fingerprint(old),incoming=fingerprint(x.state);
 if(x.state&&old&&(x.state.revision<old.revision||x.state.revision===old.revision&&current!==incoming))throw Error('stale or inconsistent revision');
 if(x.state===null&&current!==before)throw Error('concurrent state');
 online=true;if(current===incoming){if(volatileConfirmed){volatileConfirmed=!store(date,x.state);return volatileConfirmed?'partial':'unchanged';}return 'unchanged';}const durable=store(date,x.state);volatileConfirmed=!durable;rerender('confirmed');return durable?'changed':'partial';
 }catch{online=false;return 'failed';}finally{requests.delete(date)}})();requests.set(date,task);return task;}
function attach(refresh,base){rerender=refresh;baseForDate=base;void getSession(true);window.addEventListener('offline',()=>{sessionEpoch++;sessionUnavailable()});window.addEventListener('online',()=>{void getSession(true);if(selected)void pull(selected,true)});document.addEventListener('visibilitychange',()=>{if(!document.hidden){void getSession(true);if(selected)void pull(selected,true)}});window.addEventListener('storage',e=>{if(e.key===STORE){try{const v=JSON.parse(e.newValue||'{}');if(v&&typeof v==='object'&&!Array.isArray(v)){saved=v;rerender('confirmed')}}catch{}}});setInterval(()=>{if(!document.hidden){void getSession();if(selected)void pull(selected,true)}},30000);}
function observe(date,dates=[]){selected=date;for(const d of new Set([date,...dates]))void pull(d);}
async function verify(dates){if(!readerHost&&!teacherHost)return [];return Promise.all([...new Set(dates)].map(d=>pull(d,true)).concat(teacherHost?[getSession(true)]:[]));}
function hasPendingWork(){return teacherContext()&&[...pending.values()].some(x=>x.busy||x.dirty||x.editing||x.open!==null||x.question!==null);}
''' +s[b:]
rep("function store(date,r){if(r)saved[date]=r;else delete saved[date];try{localStorage.setItem(STORE,JSON.stringify(saved));}catch{}}","function store(date,r){if(r)saved[date]=r;else delete saved[date];try{localStorage.setItem(STORE,JSON.stringify(saved));return true;}catch{return false;}}")
rep("const Network={attach,observe,decorate,","const Network={attach,observe,verify,hasPendingWork,available:()=>readerHost||teacherHost,decorate,")
# Coalesce confirmed-data redraws with the presentation coordinator, including automatic responses.
rep("const operations=[];let draining=false, syncScheduled=false,pointerSettling=false,pointerEpoch=0;","const operations=[];let draining=false, syncScheduled=false,pointerSettling=false,pointerEpoch=0;let networkPresentationPending=false,manualWorking=false,readerFlight=null;")
rep("""  function scheduleSync(){
    if(!externalPending||syncScheduled||syncingState||ownsPresentation())return;
    syncScheduled=true;queueMicrotask(()=>{syncScheduled=false;void reconcileRead();});
  }""","""  function canPaintConfirmed(){return networkPresentationPending&&!manualWorking&&!globalThis.RaspisonNetwork?.hasPendingWork();}
  function scheduleSync(){
    if(syncScheduled||ownsPresentation()||(!canPaintConfirmed()&&(!externalPending||syncingState)))return;
    syncScheduled=true;queueMicrotask(()=>{syncScheduled=false;if(ownsPresentation())return;
      if(canPaintConfirmed()){networkPresentationPending=false;refresh();}
      if(externalPending&&!syncingState)void reconcileRead();
    });
  }
  function confirmedChanged(){networkPresentationPending=true;scheduleSync();}""")
rep("  async function reconcileRead(owner=null){","""  function reconcileRead(owner=null){
    if(!owner&&readerFlight)return readerFlight;
    const p=performRead(owner);
    if(!owner){readerFlight=p;void p.then(result=>{if(readerFlight===p)readerFlight=null;if(result&&externalPending)scheduleSync();},()=>{if(readerFlight===p)readerFlight=null;});}
    return p;
  }
  async function performRead(owner=null){""")
rep("globalThis.RaspisonNetwork?.attach(()=>refresh());","globalThis.RaspisonNetwork?.attach(kind=>kind==='confirmed'?confirmedChanged():refresh(),date=>resolved(date).networkBase);")
# Flush after all ordinary presentation ownership exits and after local state reconciliation.
rep("if(externalPending)scheduleSync();}","scheduleSync();}")
rep("if(!failed&&externalPending)scheduleSync();}","if(!failed)scheduleSync();}")
rep("if(externalPending||!channel)reconcileExternal();","if(externalPending||!channel)reconcileExternal();scheduleSync();")
# Manual adapter, same storage and network coordinators; no extra write authority.
rep("  function activateView() {",'''  function p2refContext(){return [selected,view(),preparationDate,Locale.current,!!globalThis.RaspisonNetwork?.isTeacherContext()].join('|');}
  function p2refAvailable(){return !!globalThis.RaspisonNetwork?.available();}
  function p2refTrack(){return p2refAvailable()&&!inactive()&&!statsContext&&!preparing()&&!Editor.contextualActive()&&!Editor.isPlanning()&&!commitBusy&&!document.querySelector('dialog[open]')&&!globalThis.RaspisonNetwork?.hasPendingWork();}
  function p2refStart(){return p2refTrack()&&!pointerActive&&!pointerSettling&&(!syncingState||!!readerFlight);}
  let versionCheckAt=-Infinity,versionCheck=null;
  function checkPwaVersion(){
    if(!navigator.serviceWorker||versionCheck||performance.now()-versionCheckAt<300000)return;
    versionCheckAt=performance.now();versionCheck=Promise.resolve().then(()=>navigator.serviceWorker.getRegistration()).then(r=>r?.update()).catch(()=>{}).finally(()=>{versionCheck=null;});
  }
  async function performManualRefresh(){
    if(!p2refStart()||manualWorking)return {status:'cancelled'};
    manualWorking=true;try{
    const context=p2refContext(),oldRev=revision;
    const dates=view()==='week'?daysInWeek(selected).map(d=>d.date):[selected];
    // Run in parallel. A network pull already started by observe/timer is joined by date.
    // Weather (including rate limits / cache) and SW version discovery are independent.
    checkPwaVersion();
      let timerId;const localResult=Promise.race([reconcileRead(),new Promise(resolve=>{timerId=setTimeout(()=>resolve(null),5000);})]).finally(()=>clearTimeout(timerId));
      const [local,remote]=await Promise.all([localResult,globalThis.RaspisonNetwork.verify(dates)]);
      if(context!==p2refContext()||!p2refTrack())return {status:'cancelled'};
      const canPaint=p2refStart();
      if(!canPaint)return {status:'cancelled'};
      {
        const scroll=document.scrollingElement,top=scroll?.scrollTop||0;
        if(networkPresentationPending){networkPresentationPending=false;refresh();if(context===p2refContext()&&scroll)scroll.scrollTop=top;}
        else refreshClock();
        weatherPulse();
      }
      const changed=revision!==oldRev||remote.includes('changed')||remote.includes('partial');
      const failed=remote.filter(x=>x==='failed').length,partial=remote.includes('partial');
      if(!remote.length||failed===remote.length)return {status:changed?'partial':'failed'};
      if(!local||local.warning||failed||partial)return {status:'partial'};
      return {status:changed?'changed':'unchanged'};
    }catch{return {status:'failed'};}finally{manualWorking=false;scheduleSync();}
  }
  function activateView() {''')
# Add adapter access, initialize after root listeners.
rep("  window.App={select:choose,refresh,invalidatePresentation:requestWeekLayout,","""  const manualRefresh=MatthewP2ReF.install({root,canStart:p2refStart,canTrack:p2refTrack,contextKey:p2refContext,refresh:performManualRefresh,allowTarget:t=>!!t.closest('.week-grid .slot button.subject'),lang:()=>Locale.current,standalone:()=>p2refAvailable()&&(matchMedia('(display-mode: standalone)').matches||navigator.standalone===true)});
  window.App={select:choose,refresh,invalidatePresentation:requestWeekLayout,manualRefresh:()=>manualRefresh.run(),manualRefreshAvailable:()=>p2refAvailable()&&!preparing()&&!globalThis.RaspisonNetwork?.hasPendingWork(),""")
rep("if(externalPending)queueMicrotask(reconcileExternal);if(e.target.id","if(externalPending)queueMicrotask(reconcileExternal);else queueMicrotask(scheduleSync);if(e.target.id")
out=P/'deploy';out.mkdir(exist_ok=True)
data=s.encode();(out/'index.html').write_bytes(data)
h=hashlib.sha256(data).hexdigest()
sw=(base/'live-sw.js').read_text().replace(old,new).replace('a12f0c3ab2f2718db6b56a17f3bf34f781fa6a64c889faa9a30774e70272b7e7',h)
(out/'sw.js').write_text(sw)
print(json.dumps({'release':new,'sha256':h,'size':len(data),'baseline':old}))

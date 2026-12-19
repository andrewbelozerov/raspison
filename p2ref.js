/* Matthew P2ReF 1.0 — product-independent touch gesture, visual states and single-flight.
 * Host supplies canStart(), contextKey(), refresh() -> {status:changed|unchanged|partial|failed|cancelled}.
 * No fetch, storage, reload, product rules or external dependencies in this module.
 */
(function(scope){
  'use strict';
  const PHRASES={
    ru:{action:'Обновить',busy:'Обновляем…',changed:'Обновлено',unchanged:'Данные актуальны',partial:'Не всё удалось обновить',failed:'Не удалось обновить. Сохранённые данные доступны.'},
    uk:{action:'Оновити',busy:'Оновлюємо…',changed:'Оновлено',unchanged:'Дані актуальні',partial:'Не все вдалося оновити',failed:'Не вдалося оновити. Збережені дані доступні.'},
    ka:{action:'განახლება',busy:'განახლება…',changed:'განახლდა',unchanged:'მონაცემები განახლებულია',partial:'ყველა მონაცემის განახლება ვერ მოხერხდა',failed:'განახლება ვერ მოხერხდა. შენახული მონაცემები ხელმისაწვდომია.'}
  };
  const words=lang=>PHRASES[lang]||PHRASES.ru;
  const icons={pull:'<path d="M12 5v14m-6-6 6 6 6-6"/>',ready:'<path d="M12 19V5m-6 6 6-6 6 6"/>',busy:'<path d="M21 12a9 9 0 1 1-9-9"/>',ok:'<path d="m5 12 4 4L19 6"/>',error:'<path d="M12 8v5m0 3h.01"/><circle cx="12" cy="12" r="9"/>'};
  function install({root,canStart,canTrack=canStart,contextKey,refresh,lang=()=>root.ownerDocument.documentElement.lang,standalone=()=>scope.matchMedia('(display-mode: standalone)').matches||scope.navigator.standalone===true,icon,labels=words,threshold=72,allowTarget=()=>false}){
    const doc=root.ownerDocument,win=doc.defaultView,ctl=new AbortController();
    const listen=(o,n,fn,opts={})=>o.addEventListener(n,fn,{...opts,signal:ctl.signal});
    const hint=doc.createElement('div'),pill=doc.createElement('div'),pic=doc.createElement('span'),message=doc.createElement('span'),live=doc.createElement('div');
    hint.className='p2ref-indicator';hint.hidden=true;hint.setAttribute('aria-hidden','true');
    pill.className='p2ref-pill';pic.className='p2ref-icon';message.className='p2ref-message';pill.append(pic,message);hint.append(pill);
    live.className='p2ref-sr';live.setAttribute('role','status');live.setAttribute('aria-live','polite');live.setAttribute('aria-atomic','true');doc.body.append(hint,live);
    let gesture=null,task=null,finishTimer=0,triggerTimer=0,suppressUntil=0,disposed=false,context=null;
    function show(state,progress=1,txt=''){
      clearTimeout(finishTimer);
      hint.hidden=false;hint.dataset.state=state;hint.style.setProperty('--p2ref-y',String(Math.min(48,12+36*progress))+'px');
      pic.innerHTML=icon?.(state)||'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" focusable="false">'+icons[state]+'</svg>';
      message.textContent=txt;message.hidden=!txt;
    }
    function hide(){clearTimeout(finishTimer);hint.hidden=true;delete hint.dataset.state;message.textContent='';}
    function cancel(){if(gesture){if(gesture.claimed)suppressUntil=win.performance.now()+400;gesture=null;if(!task)hide();}}
    function abandon(){cancel();clearTimeout(triggerTimer);if(!task)hide();}
    function atTop(target){
      if((win.visualViewport?.scale||1)>1.01||Math.abs(doc.scrollingElement?.scrollTop||0)>1)return false;
      for(let n=target;n&&n!==doc.body;n=n.parentElement){
        if(n===doc.scrollingElement)continue;
        const c=win.getComputedStyle(n);
        if(/auto|scroll|overlay/.test(c.overflowY)&&n.scrollHeight>n.clientHeight+1)return false;
        if(Math.abs(n.scrollTop)>1)return false;
      }
      return true;
    }
    function eligible(t){return t&&root.contains(t)&&(allowTarget(t)||!t.closest('a,button,input,select,textarea,[contenteditable],[role="button"],[role="switch"],[data-safe-tap],dialog,[data-p2ref-exclude],.net-swipe,.day-overflow-zone'));}
    function start(e){
      if(e.touches.length!==1){cancel();return;}if(!gesture)suppressUntil=0;if(gesture||task||!standalone()||!canTrack()||!eligible(e.target)||!atTop(e.target))return;
      const p=e.touches[0];if(p.clientX<24||p.clientX>win.innerWidth-24||p.clientY<24||p.clientY>win.innerHeight-32)return;
      gesture={id:p.identifier,x:p.clientX,y:p.clientY,key:contextKey(),claimed:false,distance:0,target:e.target};hide();
    }
    function move(e){
      const g=gesture;if(!g)return;
      if(e.touches.length!==1||!canTrack()||g.key!==contextKey()||!g.target.isConnected||!atTop(g.target)){cancel();return;}
      const p=e.touches[0];if(p.identifier!==g.id){cancel();return;}
      const dx=p.clientX-g.x,dy=p.clientY-g.y;
      if(!g.claimed){
        if(Math.hypot(dx,dy)<=8)return;
        if(dy<=0||dy<1.5*Math.abs(dx)||!e.cancelable){cancel();return;}
        g.claimed=true;
      }
      if(dy<=0||dy<Math.abs(dx)||!e.cancelable){cancel();return;}
      e.preventDefault();g.distance=dy;
      show(dy>=threshold?'ready':'pull',Math.min(1,dy/threshold));
    }
    function end(e){
      const g=gesture;if(!g)return;gesture=null;
      if(g.claimed)suppressUntil=win.performance.now()+400;
      const p=[...e.changedTouches].find(t=>t.identifier===g.id);
      const ready=g.claimed&&p&&e.touches.length===0&&p.clientY-g.y>=threshold&&p.clientY-g.y>=Math.abs(p.clientX-g.x)&&g.key===contextKey()&&canTrack();
      if(!ready){hide();return;}
      if(e.cancelable)e.preventDefault();
      // Existing host click/pointer settlement and navigation must finish first.
      triggerTimer=win.setTimeout(()=>{if(g.key===contextKey()&&canStart())void run();else hide();},0);
    }
    function run(){
      if(task)return task;
      if(disposed||!canStart()){hide();return Promise.resolve({status:'cancelled'});}
      context=contextKey();const w=labels(lang());live.textContent=w.busy;show('busy');
      task=Promise.resolve().then(refresh).catch(()=>({status:'failed'})).then(result=>{
        const status=['changed','unchanged','partial','failed','cancelled'].includes(result?.status)?result.status:'failed';
        if(!disposed&&!doc.hidden&&context===contextKey()&&canTrack()&&status!=='cancelled'){
          const t=labels(lang())[status];live.textContent=t;
          if(status==='partial'||status==='failed'){show('error',1,t);finishTimer=win.setTimeout(hide,3500);}
          else{show('ok');finishTimer=win.setTimeout(hide,550);}
        }else if(!disposed){hide();live.textContent='';}
        return {...result,status};
      }).finally(()=>{task=null;});
      return task;
    }
    // Touch listeners are scoped to this surface. Native browser refresh remains intact in tabs.
    if(standalone()){
    listen(root,'touchstart',start,{passive:true});listen(root,'touchmove',move,{passive:false});listen(win,'touchend',end,{passive:false});listen(win,'touchcancel',abandon,{passive:true});
    listen(win,'touchstart',e=>{if(e.touches.length>1)abandon();},{capture:true,passive:true});
    listen(win,'pointerdown',e=>{if(e.pointerType==='mouse')suppressUntil=0;},{capture:true,passive:true});
    listen(win,'click',e=>{if(win.performance.now()<suppressUntil&&root.contains(e.target)&&e.detail!==0){e.preventDefault();e.stopImmediatePropagation();}},{capture:true});
    listen(win,'scroll',()=>{if(gesture&&!atTop(gesture.target))cancel();},{capture:true,passive:true});
    }
    listen(win,'resize',abandon,{passive:true});listen(win,'orientationchange',abandon);listen(win,'blur',abandon);listen(doc,'visibilitychange',()=>{if(doc.hidden){abandon();hide();live.textContent='';}});
    listen(doc,'keydown',e=>{if(e.key==='Escape')abandon();});
    return Object.freeze({run,cancel:abandon,get busy(){return !!task},get tracking(){return !!gesture},destroy(){disposed=true;ctl.abort();abandon();hide();hint.remove();live.remove();}});
  }
  scope.MatthewP2ReF=Object.freeze({install,words});
})(globalThis);

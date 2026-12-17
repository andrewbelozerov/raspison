import pathlib,hashlib,json,re
R=pathlib.Path('.');out=R/'android-ux01/out';p=R/'index.html';old=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='396df622f073c10397aae471b4cc90267314d95e4bf7d40100f7b54dc4c6eca3'
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
s=once(old,'function watchMChoices(d){','function watchMChoices(d){globalThis.AndroidUX01?.bind(d);')
s=once(s,'reflowMChoice(wrap);}\nfunction reflowMChoice','reflowMChoice(wrap);globalThis.AndroidUX01?.sync(s);}\nfunction reflowMChoice')
s=once(s,'if(focusKey)d.querySelector(\'[data-field="\'+focusKey+\'"],[data-menu-key="\'+focusKey+\'"]\')?.focus({preventScroll:true});return d;','if(focusKey){const f=d.querySelector(\'[data-field="\'+focusKey+\'"],[data-menu-key="\'+focusKey+\'"]\');if(f&&!globalThis.AndroidUX01?.focus(f))f.focus({preventScroll:true});}return d;')
css=(out/'sdk-select.scoped.css').read_text()+'''
.menu04-surface .m-choice[data-android-sdk]{position:relative}
.menu04-surface .m-choice[data-android-sdk] select.m-select{pointer-events:none!important}
.menu04-surface .m-choice[data-android-sdk] .android-sdk-host{position:absolute;inset:0;display:block;z-index:1}
.menu04-surface .m-choice[data-android-sdk] .android-sdk-skin,.menu04-surface>.android-sdk-portal{display:block;position:absolute;inset:0;color-scheme:light;color:var(--m-fg);font-family:inherit;font-size:1rem;line-height:1.35;--color-surface-elevated:#fff;--color-text:var(--m-fg);--color-text-secondary:var(--m-muted);--menu-font-size:1rem;--menu-line-height:1.35;--menu-item-padding:10px 12px;--menu-radius:14px;--menu-gutter:4px;--menu-item-gap:8px;--menu-item-background-color:#f1f1f1;--color-ring:var(--m-fg)}
:root[data-theme=dark] .menu04-surface .m-choice[data-android-sdk] .android-sdk-skin,:root[data-theme=dark] .menu04-surface>.android-sdk-portal{color-scheme:dark;--color-surface-elevated:#303030;--menu-item-background-color:#454545}
.menu04-surface .m-choice[data-android-sdk] .android-sdk-trigger{position:absolute!important;inset:0!important;width:100%!important;height:100%!important;min-width:0!important;max-width:none!important;opacity:0!important;padding:0!important;border:0!important}
.menu04-surface .m-choice[data-android-sdk]:has(.android-sdk-trigger:focus-visible){outline:2px solid var(--m-fg);outline-offset:2px;border-radius:24px}
.menu04-surface .android-sdk-option{min-height:44px;box-sizing:border-box;font-family:inherit;font-size:1rem;line-height:1.35}
.menu04-surface .android-sdk-skin [data-radix-popper-content-wrapper]{z-index:20!important}
.menu04-surface .android-sdk-host:has([aria-expanded=true]){z-index:30}
.menu04-surface>.android-sdk-portal{position:absolute;inset:0;z-index:1000;pointer-events:none!important;background:transparent!important}
.menu04-surface>.android-sdk-portal [data-radix-popper-content-wrapper]{pointer-events:auto!important}
/* The SDK portal has role=dialog but is not the application's modal shell. */
.menu04-surface .android-sdk-skin [data-radix-popper-content-wrapper]>[role=dialog]{border:0!important;outline:0!important;border-radius:var(--menu-radius)!important;box-shadow:0 4px 20px #0002,0 0 0 1px #0001!important;overflow:hidden;background:var(--color-surface-elevated)!important}
:root[data-theme=dark] .menu04-surface .android-sdk-skin [data-radix-popper-content-wrapper]>[role=dialog]{box-shadow:0 4px 20px #0006,0 0 0 1px #ffffff20!important}
.menu04-surface .android-sdk-skin [id^=select-list-]:focus{outline:none!important}
.menu04-surface .android-sdk-skin [id^=select-list-]:focus-visible [data-highlight]{outline:1px solid var(--m-fg);outline-offset:-2px;border-radius:10px}

'''
js=(out/'sdk-select.js').read_text().replace('</script','<\\/script')+r"""
;(()=>{let release=null;document.addEventListener('pointerup',e=>{if(e.target.closest?.('.android-sdk-option'))release={x:e.clientX,y:e.clientY,at:performance.now()};},true);document.addEventListener('click',e=>{if(!release)return;const r=release;release=null;if(performance.now()-r.at<500&&Math.hypot(e.clientX-r.x,e.clientY-r.y)<16&&e.detail!==0){e.preventDefault();e.stopImmediatePropagation();}},true);})();
"""
s=once(s,'</script></head>\n<body>','</script><style id="android-ux01-sdk">'+css+'</style><script id="android-ux01-sdk">'+js+'</script></head>\n<body>')
s=once(s,'<span>REL01 RC1.2</span>','<span>REL01 RC1.3 UX01</span>')
release='NETWORK-N01-RELEASE01-RC1.3-ANDROID-UX01'
assert s.count('content="NETWORK-N01-RELEASE01-RC1.2"')==2
s=s.replace('content="NETWORK-N01-RELEASE01-RC1.2"','content="'+release+'"')
public=out/'public';public.mkdir(exist_ok=True)
(public/'index.html').write_text(s)
import shutil
for q in ['icons','manifest.webmanifest','weather-source.html']:
 src=R/q;dst=public/q
 if src.is_dir():shutil.copytree(src,dst,dirs_exist_ok=True)
 else:shutil.copy2(src,dst)
payload=public/'releases'/release/'payload.html';payload.parent.mkdir(parents=True,exist_ok=True);payload.write_text(s)
sw=(R/'sw.js').read_text().replace('NETWORK-N01-RELEASE01-RC1.2',release).replace('396df622f073c10397aae471b4cc90267314d95e4bf7d40100f7b54dc4c6eca3',hashlib.sha256(payload.read_bytes()).hexdigest());(public/'sw.js').write_text(sw)
(out/'build.json').write_text(json.dumps({'base_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(payload.read_bytes()).hexdigest(),'sdk':'@openai/apps-sdk-ui@0.2.2','scope':'menu select only','publication':'HOLD'},indent=2))

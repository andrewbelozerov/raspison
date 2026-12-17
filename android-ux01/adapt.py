from pathlib import Path
import hashlib
p=Path('android-ux01/out/sdk-select.js')
s=p.read_text()
def once(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a))
 s=s.replace(a,b)
once('button.android-sdk-trigger','.android-sdk-trigger',2)
once('document.getElementById(e)?.closest(".android-sdk-skin")||void 0','document.getElementById(e)?.closest("dialog")?.querySelector(":scope > .android-sdk-portal")||void 0')
once('function UE(e){for(let t of e.querySelectorAll(".m-choice select.m-select"))NE(t,e);','function UE(e){const portal=document.createElement("div");portal.className="android-sdk-skin android-sdk-portal";portal.dataset.theme=document.documentElement.dataset.theme==="dark"?"dark":"light";portal.classList.toggle("dark",portal.dataset.theme==="dark");e.append(portal);for(let t of e.querySelectorAll(".m-choice select.m-select"))NE(t,e);e._menuAbort.signal.addEventListener("abort",()=>queueMicrotask(()=>portal.remove()),{once:true});')
once('[...e.options].filter(p=>p.value!=="").map(','[...e.options].map(')
p.write_text(s)
print('SDK adapter SHA256',hashlib.sha256(p.read_bytes()).hexdigest())

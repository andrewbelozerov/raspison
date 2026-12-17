import React from "react";
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { Select } from "@openai/apps-sdk-ui/components/Select";
import "@openai/apps-sdk-ui/css";

const mounts = new WeakMap();
function mount(s, d) {
  if (mounts.has(s)) return;
  const wrap=s.parentElement, host=document.createElement("span"), rootNode=document.createElement("span");
  host.className="android-sdk-host";rootNode.className="android-sdk-skin";
  host.append(rootNode);wrap.append(host);s.inert=true;s.tabIndex=-1;s.setAttribute("aria-hidden","true");wrap.dataset.androidSdk="1";
  const root=createRoot(rootNode);let dead=false,queued=false;
  const label=wrap.previousElementSibling;
  const title=()=>label?.textContent.trim()||s.dataset.field;
  function render(){
    if(dead||!s.isConnected)return;
    const options=[...s.options].filter(o=>o.value!=="").map(o=>({value:o.value,label:o.textContent,disabled:o.disabled}));
    rootNode.dataset.theme=document.documentElement.dataset.theme==="dark"?"dark":"light";
    rootNode.classList.toggle("dark",rootNode.dataset.theme==="dark");
    flushSync(()=>root.render(React.createElement(Select,{options,value:s.value,disabled:s.disabled,placeholder:s.options[0]?.textContent||"",size:"2xl",variant:"outline",pill:true,block:true,align:"end",listMinWidth:160,listMaxWidth:Math.max(160,Math.min(320,document.documentElement.clientWidth-32)),triggerClassName:"android-sdk-trigger",optionClassName:"android-sdk-option",onChange:({value})=>{
      if(dead||s.disabled||value===s.value)return;
      queueMicrotask(()=>{if(dead||!s.isConnected||s.disabled)return;s.value=value;s.dispatchEvent(new Event("change",{bubbles:true}));schedule();});
    }})));
    const b=rootNode.querySelector("button.android-sdk-trigger")||rootNode.querySelector("button");
    if(b){b.setAttribute("aria-label",title()+": "+(s.selectedOptions[0]?.textContent||""));b.setAttribute("data-android-field",s.dataset.field);}
  }
  function schedule(){if(queued||dead)return;queued=true;queueMicrotask(()=>{queued=false;render();});}
  const obs=new MutationObserver(schedule);obs.observe(s,{attributes:true,childList:true,subtree:true,attributeFilter:["disabled","selected","value"]});
  const themeObs=new MutationObserver(schedule);themeObs.observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});
  const button=()=>rootNode.querySelector("button.android-sdk-trigger")||rootNode.querySelector("button");
  const opts={signal:d._menuAbort.signal};
  label?.addEventListener("click",e=>{queueMicrotask(()=>{if(!e.defaultPrevented&&!s.disabled&&!dead)button()?.click()})},opts);
  // Retain the existing register gesture's keyboard observation without changing its model.
  for(const type of ["keydown","keyup"])host.addEventListener(type,e=>{if(e.target===button())s.dispatchEvent(new KeyboardEvent(type,{key:e.key,repeat:e.repeat,bubbles:false}));},opts);
  mounts.set(s,{schedule,focus:()=>button()?.focus({preventScroll:true}),close:()=>{const b=button();if(b?.getAttribute("aria-expanded")==="true"){b.click();return true;}return false;}});
  s.addEventListener("change",schedule,opts);
  d._menuAbort.signal.addEventListener("abort",()=>{dead=true;obs.disconnect();themeObs.disconnect();mounts.delete(s);queueMicrotask(()=>root.unmount());},{once:true});
  render();
}
function bind(d){
  for(const s of d.querySelectorAll(".m-choice select.m-select"))mount(s,d);
  d.addEventListener("cancel",e=>{for(const s of d.querySelectorAll(".m-choice select.m-select"))if(mounts.get(s)?.close()){e.preventDefault();e.stopImmediatePropagation();return;}},{capture:true,signal:d._menuAbort.signal});
}
globalThis.AndroidUX01={bind,sync:s=>mounts.get(s)?.schedule(),focus:s=>{if(mounts.has(s)){mounts.get(s).focus();return true;}return false;}};

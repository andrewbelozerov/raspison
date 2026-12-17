import esbuild from "esbuild";
import fs from "node:fs";
import path from "node:path";
import postcss from "postcss";
import selectorParser from "postcss-selector-parser";
const out="android-ux01/out";fs.mkdirSync(out,{recursive:true});
let portalPatches=0;
await esbuild.build({entryPoints:["android-ux01/entry.jsx"],bundle:true,minify:true,format:"iife",platform:"browser",target:["chrome100","safari15.4"],outdir:out,entryNames:"sdk-select",define:{"process.env.NODE_ENV":'"production"'},loader:{".css":"css",".woff2":"dataurl",".woff":"dataurl",".ttf":"dataurl"},plugins:[{name:"dialog-portal",setup(b){b.onLoad({filter:/[\\/]Select[\\/]Select\.js$/},async args=>{if(!args.path.includes("apps-sdk-ui"))return;let s=fs.readFileSync(args.path,"utf8");const re=/(Popover\.Portal\s*,\s*\{\s*forceMount:\s*true)/g;const matches=[...s.matchAll(re)];if(matches.length!==1)throw Error("SDK portal anchor "+matches.length+" "+s.slice(s.indexOf("Popover.Portal")-40,s.indexOf("Popover.Portal")+250));s=s.replace(re,"$1, container: document.getElementById(triggerId)?.closest('.android-sdk-skin') || undefined");portalPatches++;return {contents:s,loader:"js",resolveDir:path.dirname(args.path)}})}}]});
if(portalPatches!==1)throw Error("Expected exactly one official Select portal adaptation: "+portalPatches);
const css=fs.readFileSync(out+"/sdk-select.css","utf8");
const root=postcss.parse(css);
// Scope SDK selectors so existing screens do not inherit the SDK's globals or reset.
root.walkRules(rule=>{
 if(!rule.selector||rule.parent?.type==="atrule"&&/keyframes$/i.test(rule.parent.name))return;
 rule.selector=selectorParser(sel=>{sel.each(s=>{
  let str=s.toString().trim();
  if(/^(:root|html|body)(?=$|[\s.#:\[])/.test(str)){
    const first=s.first; first.replaceWith(selectorParser.className({value:"android-sdk-skin"}));
  }else if(str.startsWith(":host")){
    s.first.replaceWith(selectorParser.className({value:"android-sdk-skin"}));
  }else{
    s.prepend(selectorParser.combinator({value:" "}));s.prepend(selectorParser.className({value:"android-sdk-skin"}));
  }
 })}).processSync(rule.selector);
});
fs.writeFileSync(out+"/sdk-select.scoped.css",root.toString());
console.log("Official SDK version",JSON.parse(fs.readFileSync("node_modules/@openai/apps-sdk-ui/package.json")).version,"portal adaptation",portalPatches);

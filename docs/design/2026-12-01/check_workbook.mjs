import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {pathToFileURL} from 'node:url';
const downloads=path.join(os.homedir(),'Downloads');
const artifact=path.join(downloads,'MAXIMUS — прототипы — 03.12.2026','MAXIMUS — C — Рабочая тетрадь — 03.12.2026.html');
const evidence=path.join(os.homedir(),'Documents/workbench/scratch/maximus-workbook-20261203');
await fs.mkdir(evidence,{recursive:true});
const endpoint='http://127.0.0.1:9477',target=await(await fetch(endpoint+'/json/new?about:blank',{method:'PUT'})).json();
const ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise(r=>ws.addEventListener('open',r));
let seq=0;const pending=new Map(),results=[],errors=[],requests=[];
ws.addEventListener('message',e=>{const m=JSON.parse(e.data),p=pending.get(m.id);if(p){pending.delete(m.id);clearTimeout(p.timer);m.error?p.fail(new Error(JSON.stringify(m.error))):p.ok(m.result)}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(m.method==='Network.requestWillBeSent'&&/^http/.test(m.params.request.url))requests.push(m.params.request.url)});
function send(method,params={}){return new Promise((ok,fail)=>{const id=++seq,timer=setTimeout(()=>fail(new Error('CDP timeout '+method)),15000);pending.set(id,{ok,fail,timer});ws.send(JSON.stringify({id,method,params}))})}
async function ev(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value}
async function check(name,expression){if(!await ev(expression))throw new Error(name);results.push({name,passed:true})}
async function click(selector){await ev(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});if(!e||e.disabled)throw new Error('Unavailable '+${JSON.stringify(selector)});e.focus();e.click()})()`)}
async function input(selector,value,type='input'){await ev(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.value=${JSON.stringify(value)};e.dispatchEvent(new Event(${JSON.stringify(type)},{bubbles:true}))})()`)}
async function shot(name){await ev('document.fonts.ready.then(()=>true)');const r=await send('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(evidence,name),Buffer.from(r.data,'base64'))}
async function size(width){await send('Emulation.setDeviceMetricsOverride',{width,height:1040,deviceScaleFactor:1,mobile:width<700})}
await send('Page.enable');await send('Runtime.enable');await send('Network.enable');await size(1440);
let passed=false;
try{
 await send('Page.navigate',{url:pathToFileURL(artifact).href});await new Promise(r=>setTimeout(r,200));await ev('document.fonts.ready.then(()=>true)');
 await check('C loaded with modular helper','!!window.maximusGuide && !!document.querySelector("main")');
 await ev('state=fresh();setupView=0;save();go("setup")');
 await click('form[data-form=setup] button[type=submit]');
 await check('Step 2 says branches','document.querySelector("main").innerText.includes("Филиалы") && !/точк[аиуое]/i.test(document.querySelector("main").innerText)');
 await click('[data-action=c-add-branch]');await click('form[data-form=setup] button[type=submit]');
 await check('Incomplete branch blocks continue','state.setup===1 && document.querySelector("#c-setup-errors").innerText.includes("город")');
 const branch=await ev('maximusWorkbook.branches().at(-1).id');
 await input(`[data-c-branch="${branch}"][data-property=name]`,'Zemun');await input(`[data-c-branch="${branch}"][data-property=city]`,'Белград');
 await shot('branches-desktop.png');await click('form[data-form=setup] button[type=submit]');
 await check('Four branches saved','state.setup===2 && maximusWorkbook.branches().length===4');
 await click('[data-action=c-add-person]');await click('form[data-form=setup] button[type=submit]');
 await check('Incomplete person blocks continue','state.setup===2 && document.querySelector("#c-setup-errors").innerText.includes("сотрудника")');
 const person=await ev('maximusWorkbook.team().at(-1).id');
 await input(`[data-c-person="${person}"][data-property=name]`,'Luka Demo');await input(`[data-c-person="${person}"][data-property=unit]`,branch,'change');
 await click('[data-action=c-paste-team]');await input('#c-names','Jovana Demo\nMarko Demo');await click('form[data-form=c-paste] button[type=submit]');
 await check('Bulk add creates separate people','maximusWorkbook.team().length===38');
 const remove=await ev('maximusWorkbook.team().at(-1).id');await click(`[data-action=c-remove-person][data-id="${remove}"]`);
 await check('Remove keeps other people','maximusWorkbook.team().length===37 && maximusWorkbook.team().some(e=>e.name==="Luka Demo")');
 await shot('team-desktop.png');await click('form[data-form=setup] button[type=submit]');
 await check('Team saved before calendar','state.setup===3 && employees.some(e=>e.name==="Luka Demo")');
 await send('Page.reload');await new Promise(r=>setTimeout(r,150));
 await check('Branches and team survive reload','maximusWorkbook.branches().length===4 && maximusWorkbook.team().length===37');
 await ev('setupView=1;go("setup")');await click(`[data-action=c-remove-branch][data-id="${branch}"]`);
 await check('Cannot orphan employees','document.querySelector("#dialog").open && maximusWorkbook.branches().length===4');await click('[data-action=close-dialog]');
 await ev('setupView=3;render()');await click('form[data-form=setup] button[type=submit]');await click('form[data-form=setup] button[type=submit]');
 await check('Final summary has real counts','document.querySelector("main").innerText.includes("37") && document.querySelector("main").innerText.includes("Zemun")');
 await ev('document.querySelector("#setup-confirm").checked=true');await click('form[data-form=setup] button[type=submit]');await ev('go("home")');
 await check('Home explains next work','state.setup===6 && document.querySelector("main h1").innerText.includes("Работа за") && document.querySelector("main").innerText.includes("Следующее действие")');
 await shot('home-desktop.png');
 await ev(`state.unit=${JSON.stringify(branch)};go('pnl')`);await check('New branch has missing-data state instead of invented profit','document.querySelector("main").innerText.includes("ещё нет данных")');
 await ev('state.unit="all";go("hire")');await input('[name=employeeName]','Maja Demo');await input('[name=unit]',branch,'change');await input('[name=rate]','500');await click('form[data-form=hire] button[type=submit]');
 await check('Employee added after onboarding appears in roster','employees.some(e=>e.name==="Maja Demo") && document.querySelector("main").innerText.includes("Maja Demo")');
 await ev('go("timesheet")');await check('New employee available in timesheet','document.querySelector("main").innerText.includes("Maja Demo")');await ev('go("home")');
 await click('[data-action=c-help]');
 await check('Help finds people workflow','maximusGuide.ask("как добавить много людей")[0]==="team-setup"');
 await shot('assistant-desktop.png');
 await ev('maximusGuide.root.querySelector(".answer button").click()');
 await check('Help opens editable team after onboarding','route==="setup" && setupView===2 && !!document.querySelector(".c-team")');
 await ev('go("settings")');await check('Settings menu retained','document.querySelectorAll(".screen-map button").length===5 && document.querySelector("main").innerText.includes("Источники данных")');
 await ev('state.role="manager";go("home")');
 await check('Role-filtered help hides access and finance','maximusGuide.search("выдать доступ").every(e=>e.route!=="access") && maximusGuide.search("ведомость").length===0');
 await ev('state.role="accountant";state.unit="all";save();go("home")');
 const productRoutes=await ev('Object.keys(screenNames).filter(r=>allowed(r))');
 for(const width of [1440,768,375]){
  await size(width);
  for(const r of ['home','setup','settings','people','timesheet','pnl','closing']){
   await ev(`go(${JSON.stringify(r)})`);
   await check(`C ${r} ${width}px fits`,'document.documentElement.scrollWidth<=innerWidth+2');
  }
  for(const step of [1,2]){await ev(`setupView=${step};state.setupEditing=true;go('setup')`);await check(`C setup step ${step+1} ${width}px fits`,'document.documentElement.scrollWidth<=innerWidth+2');if(width===375)await shot(`setup-${step}-mobile.png`)}
 }
 await size(1440);await ev('state=fresh();setupView=0;save();go("home")');
 await shot('home-fresh.png');
 const moduleTest=await ev(`(()=>{let destination='';const other=new ProductGuideAssistant({productName:'Другой проект',entries:[{id:'settings',title:'Настроить уведомления',keywords:['уведомления'],route:'preferences',summary:'Персональные уведомления',steps:['Откройте настройки.']}],getContext:()=>({role:'member',screen:'overview'}),canNavigate:()=>true,navigate:r=>destination=r});other.open();const found=other.ask('уведомления');other.root.querySelector('.answer button').click();other.destroy();return found[0]==='settings'&&destination==='preferences'})()`);
 if(!moduleTest)throw new Error('Reusable module configuration failed');results.push({name:'Same helper works with unrelated project configuration',passed:true});
 await check('Every navigable surface has help','Object.keys(screenNames).filter(r=>allowed(r)).every(r=>maximusGuide.entries.some(e=>e.route===r))');
 for(const role of ['manager','accountant','director','admin','platform']){
  await ev(`state.role=${JSON.stringify(role)};render()`);
  await check(role+' help respects route permissions','maximusGuide.entries.filter(e=>maximusGuide.available(e)).every(e=>allowed(e.route))');
  await check(role+' all accessible surfaces covered','Object.keys(screenNames).filter(r=>allowed(r)).every(r=>maximusGuide.entries.some(e=>e.route===r))');
 }
 await ev('state.role="accountant";render()');
 for(const [query,expected] of [['добавить людей','setup'],['добавить филиалы','setup'],['почему нельзя закрыть месяц','closing'],['как выгрузить ведомость','exports'],['загрузить выписку','bank'],['где контрагенты','counterparties'],['откуда сумма','trace'],['где правила страны','rules']])await check('Help intent: '+query,`maximusGuide.search(${JSON.stringify(query)})[0]?.route===${JSON.stringify(expected)}`);
 const allScreens=await ev('Object.keys(screenNames)');
 await size(1440);
 for(const r of allScreens){await ev(`state.role=${JSON.stringify(['platform','space','spaceNew'].includes(r)?'platform':['access','accessEdit'].includes(r)?'admin':'accountant')};go(${JSON.stringify(r)})`);await check('C surface '+r,'!!document.querySelector("main,.signin") && document.querySelector("main,.signin").innerText.trim().length>20')}
 await ev('state=fresh();setupView=0;save();go("home")');
 if(errors.length||requests.length)throw new Error(JSON.stringify({errors,requests}));passed=true;
 console.log(JSON.stringify({passed,checks:results.length,errors:errors.length,externalRequests:requests.length,evidence}));
}finally{
 await fs.writeFile(path.join(evidence,'checks.json'),JSON.stringify({date:new Date().toISOString(),passed,results,errors,requests},null,2));
 await fetch(endpoint+'/json/close/'+target.id).catch(()=>{});ws.close();
}
if(!passed)process.exitCode=1;

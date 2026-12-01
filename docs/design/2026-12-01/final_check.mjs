/* Recheck only the final document packaging and the refined frozen trace. */
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {pathToFileURL} from 'node:url';
const dest=path.join(os.homedir(),'Downloads','MAXIMUS — три варианта платформы');
const endpoint=process.env.DESIGN_CDP||'http://127.0.0.1:9473';
const target=await(await fetch(endpoint+'/json/new?about:blank',{method:'PUT'})).json();
const ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise(r=>ws.addEventListener('open',r));
let seq=0;const pending=new Map(),checks=[];
ws.addEventListener('message',e=>{const m=JSON.parse(e.data),p=pending.get(m.id);if(p){pending.delete(m.id);m.error?p.fail(new Error(JSON.stringify(m.error))):p.ok(m.result)}});
const send=(method,params={})=>new Promise((ok,fail)=>{let id=++seq;pending.set(id,{ok,fail});ws.send(JSON.stringify({id,method,params}))});
async function ev(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value}
async function nav(file){await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<100;i++){await new Promise(r=>setTimeout(r,30));if(await ev('document.readyState==="complete"')){await ev('document.fonts.ready.then(()=>true)');return}}throw new Error('load timeout')}
async function assert(name,expression){if(!await ev(expression))throw new Error(name);checks.push({name,result:'passed'})}
await send('Page.enable');await send('Runtime.enable');
try{
 for(const [id,folder] of [['A','A — По шагам'],['B','B — Очередь работы'],['C','C — Рабочая тетрадь']]){
  await nav(path.join(dest,folder,'Платформа.html'));
  await ev(`state=fresh();selectedEmployee=0;m().frozen={0:{amount:71800,hours:160,reason:'Уточнение'}};m().hours[0]=200;go('trace')`);
  await assert(id+' frozen trace uses saved inputs','document.querySelector(".formula").innerText.includes("160") && document.querySelector(".formula").innerText.includes("430") && pay(employees[0])===71800');
  await ev('state=fresh();setupView=0;save();go("home")');
  await nav(path.join(dest,folder,'Гайд онбординга.html'));
  await assert(id+' guide embeds actual screenshot','document.querySelector(".intro-image").naturalWidth===1440 && document.querySelector(".intro-image").src.startsWith("data:image/png")');
  await send('Emulation.setDeviceMetricsOverride',{width:375,height:880,deviceScaleFactor:1,mobile:true});
  await assert(id+' final illustrated guide responsive','document.documentElement.scrollWidth<=innerWidth+2');
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1040,deviceScaleFactor:1,mobile:false});
 }
 await nav(path.join(os.homedir(),'Downloads','MAXIMUS — три варианта.html'));
 await assert('Delivery entry links to three kits','document.querySelectorAll(".kit .primary").length===3');
 const first=await ev('document.querySelector(".kit .primary").href');
 await send('Page.navigate',{url:first});await new Promise(r=>setTimeout(r,200));
 await assert('Delivery link opens actual prototype','document.querySelector(".reviewbar").innerText.includes("По шагам")');
 console.log(JSON.stringify({passed:true,checks:checks.length}));
 await fs.writeFile(path.join(dest,'Проверка','финальная-проверка.json'),JSON.stringify({date:new Date().toISOString(),passed:true,tests:checks},null,2));
 const report=path.join(dest,'Проверка','Результат.html');let reportHtml=await fs.readFile(report,'utf8');
 const addition='<h2>Финальная проверка пакета</h2><p>'+checks.length+' дополнительных проверок после уточнения следа зафиксированной строки и добавления иллюстраций в гайды.</p><ul>'+checks.map(x=>'<li>'+x.name+' — пройдена</li>').join('')+'</ul>';
 reportHtml=reportHtml.replace(/<h2>Финальная проверка пакета<\/h2>[\s\S]*?(?=<\/html>)/,'');
 await fs.writeFile(report,reportHtml.replace('</html>',addition+'</html>'));
}finally{await fetch(endpoint+'/json/close/'+target.id).catch(()=>{});ws.close()}

/* Narrow verification of the delivered prototypes in Chrome for Testing. */
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {pathToFileURL} from 'node:url';

const dest=path.join(os.homedir(),'Downloads','MAXIMUS — три варианта платформы');
const out=path.join(dest,'Проверка');
const endpoint=process.env.DESIGN_CDP||'http://127.0.0.1:9473';
const target=await(await fetch(endpoint+'/json/new?about:blank',{method:'PUT'})).json();
const ws=new WebSocket(target.webSocketDebuggerUrl);
await new Promise((ok,fail)=>{ws.addEventListener('open',ok);ws.addEventListener('error',fail)});
let seq=0;
const pending=new Map(),runtimeErrors=[],results=[],network=[];
ws.addEventListener('message',event=>{let m=JSON.parse(event.data);if(m.id&&pending.has(m.id)){let p=pending.get(m.id);pending.delete(m.id);clearTimeout(p.timer);m.error?p.fail(new Error(JSON.stringify(m.error))):p.ok(m.result)}if(m.method==='Runtime.exceptionThrown')runtimeErrors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(m.method==='Network.requestWillBeSent'&&/^https?:/.test(m.params.request.url))network.push(m.params.request.url)});
function send(method,params={}){return new Promise((ok,fail)=>{let id=++seq;let timer=setTimeout(()=>{pending.delete(id);fail(new Error('CDP timeout: '+method))},20000);pending.set(id,{ok,fail,timer});ws.send(JSON.stringify({id,method,params}))})}
async function ev(expression){let r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value}
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function navigate(file){await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<60;i++){await pause(70);if(await ev('document.readyState==="complete"')){await ev('document.fonts.ready.then(()=>true)');return}}throw new Error('Page load timeout')}
async function click(selector){await ev(`(()=>{const el=document.querySelector(${JSON.stringify(selector)});if(!el)throw new Error('Missing: '+${JSON.stringify(selector)});if(el.disabled)throw new Error('Disabled: '+${JSON.stringify(selector)});el.focus();el.click()})()`)}
async function set(name,value){await ev(`(()=>{let x=document.querySelector('[name='+${JSON.stringify(name)}+']');if(!x)throw new Error('Missing field '+${JSON.stringify(name)});x.value=${JSON.stringify(value)};x.dispatchEvent(new Event('input',{bubbles:true}))})()`)}
async function check(name,expr){let value=await ev(expr);if(!value)throw new Error('FAIL: '+name);results.push({name,result:'passed'});}
async function action(name,fn){try{await fn();console.log('PASS '+name)}catch(error){results.push({name,result:'failed',error:error.message});console.error(error);throw error}}
async function resize(width,height=1000){await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<700});await pause(40)}
async function screenshot(name){await ev('document.fonts.ready.then(()=>true)');let r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(path.join(out,name),Buffer.from(r.data,'base64'))}
async function role(value){await ev(`(()=>{let x=document.querySelector('#preview-role');x.value=${JSON.stringify(value)};x.dispatchEvent(new Event('change',{bubbles:true}))})()`)}
async function route(r){await ev(`go(${JSON.stringify(r)})`)}
const escape=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let failed;
try{
 await send('Page.enable');await send('Runtime.enable');await send('Network.enable');
 await resize(1440,1040);
 for(let [id,folder] of [['A','A — По шагам'],['B','B — Очередь работы'],['C','C — Рабочая тетрадь']]){
  await navigate(path.join(dest,folder,'Платформа.html'));
  await ev('state=fresh();setupView=0;save();go("home")');
  await check(id+' started','document.querySelector("main h1") && document.querySelectorAll(".nav button").length===6');
  await screenshot(id+'-desktop.png');
  await action(id+' onboarding six steps',async()=>{
   await route('setup');
   for(let i=0;i<6;i++){
    if(i===5)await ev('document.querySelector("#setup-confirm").checked=true');
    await click('form[data-form=setup] button[type=submit]');
   }
   await check(id+' onboarding complete','state.setup===6 && document.querySelector("main").innerText.includes("Начните с часов")');
  });
  await action(id+' expense validation and saved row',async()=>{
   await route('expense');await click('form[data-form=expense] button[type=submit]');
   await check(id+' empty form rejected','m().expense.length===0 && document.querySelector("#expense-errors").innerText.includes("Расход не сохранён")');
   await set('amount','1 250,50');await set('description','Хозяйственные материалы');await click('form[data-form=expense] button[type=submit]');
   await check(id+' expense saved','m().expense.length===1 && m().expense[0].amount===1250.5 && document.querySelector("main").innerText.includes("Хозяйственные материалы")');
  });
  await action(id+' import preview and hours',async()=>{
   await route('import');await click('[data-action=import-preview]');
   await check(id+' import no premature mutation','m().hours[0]===undefined && document.querySelector("main").innerText.includes("Alex Demo")');
   await click('[data-action=import-commit]');
   await check(id+' import known row only','m().hours[0]===168 && !m().calculated && employees.length===35');
   await ev('let x=document.querySelector("[data-hour]");x.value="-1";x.dispatchEvent(new Event("change",{bubbles:true}))');
   await check(id+' bad hours rejected','m().hours[0]===168 && document.querySelector("[data-hour]").getAttribute("aria-invalid")==="true"');
   await ev('let y=document.querySelector("[data-hour]");y.value="168";y.dispatchEvent(new Event("change",{bubbles:true}))');
   await screenshot(id+'-timesheet.png');
  });
  await action(id+' documents and independent reviewer',async()=>{
   for(let doc of [1,2,3]){
    await ev(`selectedDoc=${doc};go('document')`);
    await click('form[data-form=classify-doc] button[type=submit]');
    await check(id+' document '+doc+' empty choices rejected',`!m().docs[${doc}] && document.querySelector('#classify-error').innerText.includes('Выберите')`);
    await set('article','Уборка');await set('unit',doc===1?'BG1':doc===2?'BG2':'NS1');
    await click('form[data-form=classify-doc] button[type=submit]');
    await check(id+' document '+doc+' author cannot confirm',`m().docs[${doc}].status==='classified' && !document.querySelector('form[data-form=confirm-doc]')`);
   }
   await role('director');
   for(let doc of [1,2,3]){
    await ev(`selectedDoc=${doc};go('document')`);
    await ev('document.querySelector("#checked-doc").checked=true');
    await click('form[data-form=confirm-doc] button[type=submit]');
   }
   await check(id+' independent confirmation stored','docTemplates.every(d=>m().docs[d.id].status==="confirmed")');
   await role('accountant');
  });
  await action(id+' close whole month with filtered unit',async()=>{
   await route('closing');
   await check(id+' closing disabled when incomplete','document.querySelector("[data-action=approve]").disabled');
   for(let i=0;i<3;i++){
    await route('timesheet');await click('[data-action=close-unit]');await set('reason','Часы проверены по сменам');await click('form[data-form=close-unit] button[type=submit]');
   }
   await route('bank');await click('[data-action=bank-match]');
   await route('payroll');await click('[data-action=calculate]');await click('[data-action=calculate-confirm]');
   await check(id+' calculate saved','m().calculated===true');
   await click('[data-action=trace][data-id="0"]');
   await check(id+' trace exact formula','document.querySelector(".formula").innerText.includes("168") && pay(employees[0])===168*430+3000');
   await screenshot(id+'-trace.png');
   await ev('state.unit="BG1";m().docs[3].status="classified";save();go("closing")');
   await check(id+' out-of-filter document blocks whole month','document.querySelector("[data-action=approve]").disabled');
   await ev('m().docs[3].status="confirmed";save();render()');
   await click('[data-action=approve]');await click('[data-action=approve-confirm]');
   await check(id+' whole month closed','m().approved===true');
   await route('timesheet');
   await check(id+' closed hours read-only','!document.querySelector(".tablewrap [data-hour]")');
   await route('closing');await click('[data-action=reopen]');
   await click('form[data-form=reopen] button[type=submit]');
   await check(id+' reason required','m().approved===true && document.querySelector("#dialog").open');
   await set('reason','Получена пропущенная накладная');await click('form[data-form=reopen] button[type=submit]');
   await check(id+' reopen recorded','m().approved===false && m().history.at(-1).reason==="Получена пропущенная накладная"');
   await screenshot(id+'-closing.png');
  });
  await action(id+' period isolation and persistence',async()=>{
   await ev('state.month="2026-05";save();go("timesheet")');
   await check(id+' month data isolated','m().approved===true && m().expense.length===0');
   await ev('state.month="2026-06";state.unit="all";save();go("home")');
   await send('Page.reload');await pause(180);await ev('document.fonts.ready.then(()=>true)');
   await check(id+' persisted','state.setup===6 && m().expense.length===1 && m().history.length>0');
  });
  await action(id+' all screen layouts desktop/tablet/phone',async()=>{
   const screens=await ev('Object.keys(screenNames)');
   for(let width of [1440,768,375]){
    await resize(width,width===375?880:1040);
    for(let r of screens){
     if(['platform','space','spaceNew'].includes(r)){await ev('state.role="platform";save()')}
     else if(['access','accessEdit'].includes(r)){await ev('state.role="admin";save()')}
     else await ev('state.role="accountant";state.unit="all";save()');
     await route(r);
     let data=await ev(`(()=>{const q=document.querySelector('main')||document.querySelector('.signin');return {body:document.documentElement.scrollWidth,viewport:innerWidth,hasContent:!!q&&q.innerText.trim().length>20,blankButtons:[...document.querySelectorAll('button')].filter(x=>!x.disabled&&!x.getAttribute('aria-label')&&!x.innerText.trim()).length}})()`);
     if(data.body>data.viewport+2)throw new Error(`${id} ${r} ${width}px overflows: ${data.body}`);
     if(!data.hasContent||data.blankButtons)throw new Error(`${id} ${r} content/label failure: ${JSON.stringify(data)}`);
    }
    results.push({name:`${id} ${screens.length} screens at ${width}px: content, labels, root width`,result:'passed'});
   }
   await resize(1440,1040);await ev('state=fresh();setupView=0;save();go("home")');
  });
  await action(id+' manager phone and financial refusal',async()=>{
   await role('manager');await resize(375,880);await route('home');
   await check(id+' manager concise home','document.querySelector(".quick-actions").innerText.includes("Добавить расход") && document.querySelectorAll(".bottomnav button").length===4');
   await screenshot(id+'-mobile.png');await route('timesheet');
   await check(id+' manager phone cards','getComputedStyle(document.querySelector(".mobile-cards")).display==="grid" && visibleEmployees().every(e=>e.unit==="BG1")');
   await screenshot(id+'-mobile-hours.png');
   await route('payroll');
   await check(id+' manager direct financial route refused','document.querySelector("main h1").innerText.includes("недоступен") && !document.querySelector("table")');
   await route('expense');await screenshot(id+'-mobile-expense.png');
   await role('platform');await route('pnl');
   await check(id+' platform lacks automatic finance membership','document.querySelector("main h1").innerText.includes("недоступен")');
   await resize(1440,1040);await ev('state=fresh();setupView=0;save();go("home")');
  });
  await action(id+' light/dark semantic contrast',async()=>{
   let pairs=await ev(`(()=>{let res=[];for(let theme of ['light','dark']){document.documentElement.dataset.theme=theme;let s=getComputedStyle(document.documentElement);for(let [f,b] of [['--ink','--surface'],['--muted','--canvas'],['--muted','--surface'],['--accent','--accent-soft'],['--ok','--ok-soft'],['--bad','--bad-soft'],['--warn','--warn-soft']])res.push({theme,f,b,fg:s.getPropertyValue(f).trim(),bg:s.getPropertyValue(b).trim()})}return res})()`);
   const luminance=hex=>{let rgb=hex.replace('#','').match(/../g).map(x=>parseInt(x,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722};
   for(let p of pairs){let a=luminance(p.fg),b=luminance(p.bg),ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(ratio<4.5)throw new Error(`${id} ${p.theme} contrast ${p.f}/${p.b}=${ratio}`);results.push({name:`${id} ${p.theme} ${p.f}/${p.b}`,result:'passed',contrast:Math.round(ratio*100)/100})}
   await ev('state.theme="dark";save();render()');await screenshot(id+'-dark.png');
   await ev('state=fresh();setupView=0;save();go("home")');
  });
  await action(id+' secondary workflows and access boundaries',async()=>{
   await route('retro');await set('reason','Уточнены часы за закрытый месяц');await click('form[data-form=retro] button[type=submit]');
   await check(id+' retro adds once','m().adjustments[0]===3440 && !document.querySelector("form[data-form=retro]") && state.months["2026-05"].approved');
   await route('trace');
   await check(id+' retro visible in trace','document.querySelector("main").innerText.includes("Поправка за май") && pay(employees[0])===160*430+3000+3440');
   await route('frozen');await set('reason','Уточняется премия');await click('form[data-form=freeze] button[type=submit]');
   const amount=await ev('pay(employees[0])');
   await ev('m().hours[0]=200;save()');
   await check(id+' frozen row stable',`pay(employees[0])===${amount} && m().frozen[0].reason==='Уточняется премия'`);
   await route('frozen');await click('[data-action=unfreeze]');
   await check(id+' unfreeze uses current hours','!m().frozen[0] && pay(employees[0])===200*430+3000+3440');
   await route('access');await check(id+' accountant cannot manage access','document.querySelector("main h1").innerText.includes("недоступен")');
   await role('admin');await route('access');await check(id+' partner admin access visible','document.querySelector("main h1").innerText.includes("Люди и доступы")');
   await ev('state=fresh();setupView=0;save();go("home")');
   if(id==='B'){
    await check('B first queue item is setup','document.querySelector(".queue-detail h2").innerText.includes("Настройте")');
    await check('B sidebar setup button readable','getComputedStyle(document.querySelector(".sidebar .partner button")).color!==getComputedStyle(document.querySelector(".sidebar .partner button")).backgroundColor');
   }
  });
  await action(id+' keyboard dialog, focus and guide links',async()=>{
   await click('[data-action=search]');
   await check(id+' dialog modal and named','document.querySelector("#dialog").open && document.querySelector("#dialog-title").innerText.includes("Найти")');
   await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});await pause(20);
   await check(id+' Escape restores search focus','!document.querySelector("#dialog").open && document.activeElement.dataset.action==="search"');
   await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
   await check(id+' visible keyboard focus','document.activeElement.matches(":focus-visible") && parseFloat(getComputedStyle(document.activeElement).outlineWidth)>=2');
   await route('guide');await screenshot(id+'-guide.png');
   await check(id+' guide core steps','document.querySelectorAll(".guide-step").length===7 && document.querySelector("main").innerText.includes("Готово")');
  });
  await action(id+' standalone docs and guide',async()=>{
   for(let f of ['Комплект.html','Гайд онбординга.html']){
    await navigate(path.join(dest,folder,f));await resize(375,880);
    await check(id+' '+f+' responsive','document.documentElement.scrollWidth<=innerWidth+2 && document.querySelector("h1").innerText.length>0');
   }
   await resize(1440,1040);
  });
 }
 await action('source inventory search',async()=>{
  await navigate(path.join(dest,'Все элементы.html'));
  await check('inventory complete','document.querySelectorAll("#inventory-rows tr").length===430');
  await ev('document.querySelector("#q").value="button";document.querySelector("#q").dispatchEvent(new Event("input"))');
  await check('inventory search filters','document.querySelectorAll("#inventory-rows tr:not([hidden])").length>0 && document.querySelectorAll("#inventory-rows tr[hidden]").length>0');
 });
 await check('no runtime errors',JSON.stringify(runtimeErrors.length===0));
 if(network.length)throw new Error('Unexpected external prototype requests: '+network.join(', '));
 results.push({name:'No external HTTP requests from offline prototypes',result:'passed'});
}catch(error){failed=error;console.error('Verification failed:',error.message)}
finally{
 const version=await send('Browser.getVersion');
 const report={date:new Date().toISOString(),browser:version.product,tests:results,runtimeErrors,externalRequests:network,passed:!failed,error:failed?.message||null};
 await fs.writeFile(path.join(out,'результат.json'),JSON.stringify(report,null,2));
 const body=`<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Проверка макетов MAXIMUS</title><style>body{font:16px/1.6 Arial;color:#1b2028;background:#f7f9fb;max-width:1100px;padding:25px;margin:auto}h1{font-size:36px}table{width:100%;border-collapse:collapse;background:white}td,th{padding:9px 13px;text-align:left;border:1px solid #dce1e7;font-size:13px}.ok{color:#17633e}.bad{color:#ab2939}a{color:#1f4e9c}img{max-width:100%;border:1px solid #dce1e7}figure{margin:25px 0}@media(max-width:600px){body{padding:16px}h1{font-size:28px}td,th{padding:7px}}</style><a href="../index.html">К трём вариантам</a><h1 class="${failed?'bad':'ok'}">${failed?'Проверка обнаружила проблему':'Проверка макетов пройдена'}</h1><p>${escape(version.product)} · ${escape(report.date)}</p><p>Проверены только подготовленные автономные макеты. Рабочий сервис, серверные права и полный расчёт зарплаты этим прогоном не проверялись.</p><p>Фактические проверки: сценарий первого входа; ошибка и сохранение расхода; предпросмотр импорта; часы; независимая проверка документов; банк; расчёт; запрет закрытия при незавершённой проверке вне фильтра; закрытие и открытие с причиной; месяцы; все экраны на 1440/768/375 px; управляющий на телефоне; клавиатурный фокус; 14 семантических цветовых пар на вариант; руководство; поиск по реестру.</p>${failed?`<p class="bad">${escape(failed.message)}</p>`:''}<p>Успешных проверок: ${results.filter(x=>x.result==='passed').length}. Ошибок JavaScript: ${runtimeErrors.length}. Внешних HTTP-запросов: ${network.length}.</p><p>Контраст проверен расчётом ключевых пар, а не полным аудитом каждого пикселя. Скринридеры, реальные файлы Excel, API и сетевые гонки не проверялись.</p><table><thead><tr><th>Проверка</th><th>Результат</th><th>Данные</th></tr></thead><tbody>${results.map(x=>`<tr><td>${escape(x.name)}</td><td class="${x.result==='passed'?'ok':'bad'}">${x.result==='passed'?'Пройдена':'Ошибка'}</td><td>${x.contrast?x.contrast+':1':escape(x.error||'')}</td></tr>`).join('')}</tbody></table><h2>Снимки фактических макетов</h2>${['A','B','C'].map(id=>`<figure><figcaption>${id}: десктоп</figcaption><img src="${id}-desktop.png" alt="${id} десктоп"></figure><figure><figcaption>${id}: телефон управляющего</figcaption><img style="max-width:375px" src="${id}-mobile.png" alt="${id} телефон"></figure>`).join('')}</html>`;
 await fs.writeFile(path.join(out,'Результат.html'),body);
 console.log(JSON.stringify({passed:!failed,checks:results.filter(x=>x.result==='passed').length,runtimeErrors:runtimeErrors.length,externalRequests:network.length,report:path.join(out,'Результат.html')}));
 await fetch(endpoint+'/json/close/'+target.id).catch(()=>{});ws.close();
}
if(failed)process.exitCode=1;

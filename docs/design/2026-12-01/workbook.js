/* Selected onboarding and local help adapter for prototype C. */
if (kit.id === 'C') {
  const seedPeople=employees.map(e=>({...e}));
  const seedBranches=[{id:'BG1',name:'Vračar',city:'Белград'},{id:'BG2',name:'Novi Beograd',city:'Белград'},{id:'NS1',name:'Centar',city:'Нови-Сад'}];
  const data=()=>state.setupData;
  const branches=()=>data().branches||(data().branches=seedBranches.map(x=>({...x})));
  const team=()=>data().team||(data().team=seedPeople.map(x=>({...x,effective:'2026-06-01'})));
  const branchLabel=id=>branches().find(b=>b.id===id)?.name||'Выберите филиал';
  const countBranches=()=>{const n=branches().length;return `${n} ${n%10===1&&n%100!==11?'филиал':n%10>=2&&n%10<=4&&!(n%100>=12&&n%100<=14)?'филиала':'филиалов'}`};
  const pendingCash=()=>m().expense.filter(e=>e.status!=='confirmed');
  function syncConfiguration(){
    const bs=branches().filter(b=>b.name.trim()&&b.city.trim());
    for(const key of Object.keys(units))if(key!=='all')delete units[key];
    units.all=`Все филиалы (${bs.length})`;
    for(const b of bs)units[b.id]=esc(`${b.city} · ${b.name}`);
    if(!units[state.unit])state.unit='all';
    const valid=team().filter(e=>e.name.trim()&&bs.some(b=>b.id===e.unit));
    employees.splice(0,employees.length,...valid.map(e=>({...e,name:esc(e.name),rate:Number(e.rate)||0,hours:Number(e.hours)||0,bonus:Number(e.bonus)||0})));
  }
  screenNames.home='Главная';
  const oldSetupFields=setupFields;
  setupFields=function(n){
    if(n===0)return oldSetupFields(n)+field('Юридическое лицо','legalEntity',data().legalEntity||'Dodo Serbia DOO','text','Организация, к которой относятся филиалы.');
    if(n===1)return `<div id="c-setup-errors" role="alert"></div><p class="muted">Добавьте все филиалы, с которых будете собирать часы и расходы. Позже список можно дополнить в настройках.</p><div class="toolbar">${act('+ Добавить филиал','c-add-branch','primary')}${tag('Филиалов: '+branches().length,'blue')}</div><div class="c-branches">${branches().map((b,i)=>`<section class="c-branch" data-branch-row="${esc(b.id)}"><div class="section-title"><h3>Филиал ${i+1}</h3>${act('Удалить','c-remove-branch','small quiet',`data-id="${esc(b.id)}" aria-label="Удалить филиал ${esc(b.name||String(i+1))}" ${branches().length===1?'disabled':''}`)}</div><div class="formgrid"><div class="field"><label for="branch-name-${esc(b.id)}">Название филиала</label><input id="branch-name-${esc(b.id)}" value="${esc(b.name)}" data-c-branch="${esc(b.id)}" data-property="name" required placeholder="Например, Vračar"></div><div class="field"><label for="branch-city-${esc(b.id)}">Город</label><input id="branch-city-${esc(b.id)}" value="${esc(b.city)}" data-c-branch="${esc(b.id)}" data-property="city" required placeholder="Например, Белград"></div></div></section>`).join('')}</div><div class="actions">${act('+ Добавить филиал','c-add-branch')}${tag(`Филиалов: ${branches().length}`,'blue')}</div>`;
    if(n===2)return `<div id="c-setup-errors" role="alert"></div><p class="muted">Добавьте сотрудников и укажите филиал каждого. Это кадровый список; доступ в платформу выдаётся отдельно.</p><div class="toolbar">${act('+ Добавить сотрудника','c-add-person','primary')}${act('Добавить списком','c-paste-team')}${tag(`В команде: ${team().length}`,'blue')}</div><div class="c-team" role="region" tabindex="0" aria-label="Редактирование команды">${team().map((e,i)=>`<section class="c-person" data-person-row="${e.id}"><div class="c-person-title"><strong>Сотрудник ${i+1}</strong>${act('Удалить','c-remove-person','small quiet',`data-id="${e.id}" aria-label="Удалить сотрудника ${esc(e.name||String(i+1))}" ${team().length===1?'disabled':''}`)}</div><div class="c-person-fields"><label>Имя и фамилия<input value="${esc(e.name)}" data-c-person="${e.id}" data-property="name" required placeholder="Имя сотрудника"></label><label>Филиал<select data-c-person="${e.id}" data-property="unit" required><option value="">Выберите филиал</option>${branches().map(b=>`<option value="${esc(b.id)}" ${e.unit===b.id?'selected':''}>${esc(b.name)} · ${esc(b.city)}</option>`).join('')}</select></label><label>Должность<select data-c-person="${e.id}" data-property="role">${['Пиццамейкер','Кассир','Курьер'].map(r=>`<option ${e.role===r?'selected':''}>${r}</option>`).join('')}</select></label><label>Ставка, RSD/ч<input type="number" min="0.01" step="0.01" inputmode="decimal" value="${esc(e.rate)}" data-c-person="${e.id}" data-property="rate" required></label><label>Условия с<input type="date" value="${esc(e.effective||'2026-06-01')}" data-c-person="${e.id}" data-property="effective" required></label></div></section>`).join('')}</div><div class="actions" style="margin-top:16px">${act('+ Добавить ещё сотрудника','c-add-person')}${tag(`Сотрудников: ${team().length}`)}</div>`;
    if(n===4)return oldSetupFields(n)+`<div class="c-source-grid"><div><strong>Документы и наличные расходы</strong><p class="muted smalltext">Управляющие передают фото и вносят расходы из своего кабинета. Статьи проверяет бухгалтер.</p></div><div><strong>Банк и выручка</strong><p class="muted smalltext">Банковская выписка загружается файлом. Без источника выручки итог P&L показывается как неполный.</p></div></div>${note('Перед началом работы','Проверьте статьи, роли, календарь и правила. Помощник объяснит каждый раздел и откроет его.')}<div class="actions">${act('Что ещё проверить?','c-help')}${btn('Люди и доступы','access','quiet')}${btn('Статьи расходов','articles','quiet')}</div>`;
    if(n===5)return `<div class="review-summary"><div class="moneyline"><span>Партнёр</span><strong>${esc(data().partner||'Dodo Serbia')}</strong></div><div class="moneyline"><span>Юридическое лицо</span><strong>${esc(data().legalEntity||'Dodo Serbia DOO')}</strong></div><div class="moneyline"><span>Месяц</span><strong>${months[state.month]}</strong></div><div class="moneyline"><span>Филиалы</span><strong>${branches().length}</strong></div><div class="moneyline"><span>Сотрудники с условиями</span><strong>${team().length}</strong></div></div><ul class="listplain">${branches().map(b=>`<li><strong>${esc(b.name)} · ${esc(b.city)}</strong><span>Сотрудников: ${team().filter(e=>e.unit===b.id).length}</span></li>`).join('')}</ul><div class="checkline"><input type="checkbox" id="setup-confirm" name="confirm" required><label for="setup-confirm">Партнёр, филиалы, команда и первый месяц выбраны верно</label></div>${note('Настройки можно уточнить позже','Первый месяц: часы → документы и деньги → расчёт → проверка → закрытие. Справочники и помощь доступны с любого экрана.')}`;
    return oldSetupFields(n);
  };
  function nextWork(){
    if(!sheetReady())return {title:'Проверьте часы филиалов',description:`Подтверждено ${m().closedUnits.length} из ${branches().length}. Начните с табеля — там список людей и источники часов.`,route:'timesheet',button:'Проверить часы'};
    if(pendingDocs().length)return {title:'Разберите документы',description:`Ожидают обработки: ${pendingDocs().length}. Выберите статью и филиал, затем передайте другому человеку на проверку.`,route:'documents',button:'Разобрать документы'};
    if(pendingCash().length)return {title:'Проверьте наличные расходы',description:`Без статьи: ${pendingCash().length}. Они сохранены и ждут разнесения бухгалтером.`,route:'expenses',button:'Проверить расходы'};
    if(!m().bankMatched)return {title:'Сопоставьте платежи',description:'Свяжите оплату из выписки с соответствующим документом.',route:'bank',button:'Открыть выписку'};
    if(!m().calculated)return {title:'Рассчитайте зарплату',description:'Все исходные данные собраны. После расчёта можно открыть и проверить сумму каждого сотрудника.',route:'payroll',button:'Рассчитать зарплату'};
    return {title:m().approved?'Месяц закрыт':'Проверьте итог и закройте месяц',description:m().approved?'Данные доступны для просмотра. Откройте результат или выберите другой месяц.':'Контрольный лист покажет, всё ли готово. Каждая проблема ведёт к месту исправления.',route:m().approved?'pnl':'closing',button:m().approved?'Посмотреть результат':'Проверить готовность'};
  }
  workbookHome=function(){
    if(state.setup<6)return head('Подготовим первый месяц','Настройте партнёра один раз. После этого главная будет показывать текущую работу за месяц.')+`<div class="grid2"><section class="next-action"><div class="topline">Начало работы · готово ${state.setup} из 6 шагов</div><h2>${setupSteps[Math.min(state.setup,5)][0]}</h2><p>Сведения об организации, филиалы, команда, календарь и источники. Заполнение сохраняется — можно вернуться позже.</p><div class="actions">${btn(state.setup?'Продолжить настройку':'Начать настройку','setup','primary')}${act('Помогите разобраться','c-help')}</div></section><aside class="panel"><h3>Как будет устроен месяц</h3><ol class="c-work-order"><li>Собрать часы, документы и расходы.</li><li>Проверить и рассчитать зарплату.</li><li>Закрыть месяц и посмотреть результат.</li></ol></aside></div>`;
    const next=nextWork();
    return head('Работа за '+months[state.month].toLowerCase(),'Здесь видно, что уже собрано и что нужно сделать следующим.',act('Спросить помощника','c-help'))+`<div class="grid2"><section><div class="next-action"><div class="topline">${m().approved?'Работа завершена':'Следующее действие'}</div><h2>${next.title}</h2><p>${next.description}</p><div class="actions">${btn(next.button,next.route,'primary')}</div></div><section class="section"><h2>Данные за месяц</h2><div class="taskrows" style="margin-top:17px">${[['Часы команды',`${employees.length} сотрудников · ${branches().length} филиала`,'timesheet',sheetReady()],['Документы',`${pendingDocs().length} ждут обработки`,'documents',!pendingDocs().length],['Наличные расходы',`${m().expense.length} внесено`,'expenses',!pendingCash().length],['Банковская выписка',m().bankMatched?'Платёж сопоставлен':'Нужно сопоставить платёж','bank',m().bankMatched]].map(([t,d,r,done])=>`<div class="taskrow"><span class="stepnum ${done?'done':''}">${done?'✓':'·'}</span><div><h3>${t}</h3><p>${d}</p></div>${btn(done?'Посмотреть':'Открыть',r,'small')}</div>`).join('')}</div></section></section><aside><section class="panel"><h3>Быстрое действие</h3><div class="c-quick">${btn('Добавить расход','expense','','wallet')}${btn('Передать документ','documents','','doc')}${btn('Добавить сотрудника','hire','','people')}</div></section><section class="panel section"><h3>Итог месяца</h3><p class="muted" style="margin-top:12px">${m().approved?'Закрыт. Данные защищены от правок.':'Пока предварительный. Отчёт надёжен после проверки всех источников.'}</p>${btn('Прибыль и убытки','pnl')}${btn('Закрытие месяца','closing','quiet')}</section></aside></div>`;
  };
  renderers.home=home;
  const originalClosing=closing,originalTimesheet=timesheet,originalPnl=pnl,originalGuide=guide;
  renderers.closing=()=>originalClosing().replaceAll('из 3','из '+branches().length).replace('<strong>3</strong>',`<strong>${branches().length}</strong>`).replace('<strong>35</strong>',`<strong>${employees.length}</strong>`);
  renderers.timesheet=()=>originalTimesheet().replaceAll('из 3','из '+branches().length);
  renderers.pnl=()=>state.unit!=='all'&&!seedBranches.some(b=>b.id===state.unit)?head('Прибыль и убытки',branchLabel(state.unit))+note('По этому филиалу ещё нет данных','Филиал добавлен в настройке. Сначала внесите первичные данные и загрузите источник выручки. Отсутствующие данные не считаются нулевой прибылью.')+btn('Источники данных','integration','primary'):originalPnl();
  renderers.guide=()=>note('Филиалы, команда и помощник','В настройке можно добавить несколько филиалов и сотрудников. Для длинного списка людей используйте «Добавить списком». Помощник объяснит текущий экран и откроет нужный раздел. '+act('Открыть помощника','c-help','small'))+originalGuide();
  const previousRender=render;
  render=function(focus=false){
    syncConfiguration();previousRender(focus);
    const first=$('.sidebar .nav button[data-go=home] span');if(first)first.textContent='Главная';
    const partner=$('.sidebar > .partner > span');if(partner&&!isPlatform())partner.textContent=isManager()?branchLabel(managerUnit()):countBranches()+' · Сербия · RSD';
    const help=$('.side-bottom > button[data-go=guide]');if(help){help.removeAttribute('data-go');help.dataset.action='c-help';help.innerHTML=ico('help')+'Помощник'}
    const topHelp=$('.context-tools button[aria-label="Открыть гайд"]');if(topHelp){topHelp.removeAttribute('data-go');topHelp.dataset.action='c-help';topHelp.setAttribute('aria-label','Открыть помощника')}
    if(route==='setup'){if([1,2].includes(setupView))$('.setup-form > form')?.setAttribute('novalidate','');if(setupView===2){const region=$('.c-team');if(region)region.scrollTop=Number(state.teamScroll||0)}}
    if(route==='setup'&&innerWidth<=900){const list=$('.setup-list'),active=$('.setup-list [aria-current=step]');if(list&&active){const l=list.getBoundingClientRect(),a=active.getBoundingClientRect();list.scrollLeft+=a.left-l.left-(l.width-a.width)/2}}
    if(route==='setup'&&state.setup===6&&!state.setupEditing){const panel=$('.setup-form');panel?.insertAdjacentHTML('beforeend',`<div class="actions section">${act('Изменить филиалы','c-edit-branches')}${act('Изменить команду','c-edit-team')}</div>`)}
    if(route==='setup'&&setupView===5&&$('.setup-form form')){$('.setup-form .review-summary')?.insertAdjacentHTML('afterend',`<section class="c-final-checks"><h3>Перед передачей команде</h3><p class="muted smalltext" style="margin-top:9px">Проверьте статьи, правила оплаты и источники. Назначение ролей выполняет администратор партнёра.</p><div class="actions">${btn('Статьи расходов','articles','small')}${btn('Правила оплаты','rules','small')}${btn('Источники данных','integration','small')}${allowed('access')?btn('Люди и доступы','access','small'):tag('Доступы проверяет администратор')}</div></section>`)}
    if(route==='hire'){const select=$('form [name=unit]');if(select){select.replaceChildren();for(const b of branches()){const option=document.createElement('option');option.value=b.id;option.textContent=b.name+' · '+b.city;select.append(option)}}}
  };
  document.addEventListener('input',event=>{
    const el=event.target;
    if(el.dataset.cBranch){const row=branches().find(b=>b.id===el.dataset.cBranch);if(row)row[el.dataset.property]=el.value;save()}
    if(el.dataset.cPerson!==undefined){const row=team().find(p=>p.id===Number(el.dataset.cPerson));if(row)row[el.dataset.property]=el.value;state.teamScroll=$('.c-team')?.scrollTop||0;save()}
  });
  document.addEventListener('change',event=>{
    const el=event.target;
    if(el.dataset.cPerson!==undefined){const row=team().find(p=>p.id===Number(el.dataset.cPerson));if(row)row[el.dataset.property]=el.value;save()}
  });
  document.addEventListener('click',event=>{
    const el=event.target.closest('[data-action]');if(!el)return;
    const action=el.dataset.action;
    if(action==='c-edit-branches'||action==='c-edit-team'){state.setupEditing=true;setupView=action==='c-edit-branches'?1:2;save();go('setup');return}
    if(action==='setup-pick'&&state.setup===6){state.setupEditing=true;setupView=Number(el.dataset.step);save();render();return}
    if(action==='c-help'){window.maximusGuide.open();return}
    if(action==='c-add-branch'){branches().push({id:'BR'+Date.now(),name:'',city:''});save();render();$('.c-branch:last-child input')?.focus();return}
    if(action==='c-remove-branch'){
      if(branches().length<2)return;
      const attached=team().filter(e=>e.unit===el.dataset.id);
      if(attached.length){modal('Сначала перенесите сотрудников',`<p>К филиалу привязано сотрудников: ${attached.length}. Измените их филиал в шаге «Команда», затем удалите филиал.</p>`,act('Понятно','close-dialog','primary'));return}
      data().branches=branches().filter(b=>b.id!==el.dataset.id);save();render();return;
    }
    if(action==='c-add-person'){const id=Math.max(-1,...team().map(e=>e.id))+1;team().push({id,name:'',unit:branches()[0]?.id||'',role:'Пиццамейкер',rate:430,hours:0,bonus:0,effective:'2026-06-01'});state.teamScroll=1e7;save();render();$('.c-person:last-child input')?.focus();return}
    if(action==='c-remove-person'){if(team().length<2)return;data().team=team().filter(p=>p.id!==Number(el.dataset.id));save();render();return}
    if(action==='c-paste-team')modal('Добавить сотрудников списком',`<form data-form="c-paste"><label for="c-names">Каждое имя — с новой строки</label><textarea id="c-names" name="names" required placeholder="Petar Petrović&#10;Milica Jovanović"></textarea>${selectField('Филиал для этого списка','branch',branches().map(b=>[b.id,b.name+' · '+b.city]))}<p class="muted smalltext">После добавления проверьте должность, ставку и дату условий в списке команды.</p><div class="modal-footer"><button type="submit" class="primary">Добавить в команду</button>${act('Отменить','close-dialog')}</div></form>`);
  });
  document.addEventListener('click',event=>{
    if(event.target.closest('[data-action=import-commit]')&&!team().some(e=>e.id===0)){event.preventDefault();event.stopImmediatePropagation();toast('Сотрудника учебного файла нет в команде. Изменения не записаны.');}
  },true);
  document.addEventListener('submit',event=>{
    const form=event.target;
    if(form.dataset.form==='hire'){
      event.preventDefault();event.stopImmediatePropagation();const d=Object.fromEntries(new FormData(form));
      const id=Math.max(-1,...team().map(e=>e.id))+1;team().push({id,name:d.employeeName,unit:d.unit,role:d.position,rate:Number(d.rate),hours:0,bonus:0,effective:d.effective});
      m().closedUnits=m().closedUnits.filter(unit=>unit!==d.unit);m().calculated=false;save();log('Добавлен сотрудник',d.employeeName);go('people');toast('Сотрудник добавлен в команду и доступен в табеле');return;
    }
    if(form.dataset.form==='c-paste'){
      event.preventDefault();event.stopImmediatePropagation();const values=new FormData(form),names=String(values.get('names')).split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
      if(names.length>200){toast('Добавляйте до 200 сотрудников за один раз.');return}
      let id=Math.max(-1,...team().map(e=>e.id))+1;for(const name of names)team().push({id:id++,name,unit:String(values.get('branch')),role:'Пиццамейкер',rate:430,hours:0,bonus:0,effective:'2026-06-01'});
      closeModal();save();render();toast(`Добавлено сотрудников: ${names.length}`);return;
    }
    if(form.dataset.form!=='setup')return;
    const step=Number(form.dataset.step);if(![1,2,5].includes(step))return;
    event.preventDefault();event.stopImmediatePropagation();let error='';
    if(step===1){if(branches().some(b=>!b.name.trim()||!b.city.trim()))error='Укажите название и город каждого филиала.';const keys=branches().map(b=>(b.name.trim()+'|'+b.city.trim()).toLowerCase());if(new Set(keys).size!==keys.length)error='Филиал с таким названием в этом городе уже добавлен.'}
    if(step===2&&team().some(e=>!e.name.trim()||!branches().some(b=>b.id===e.unit)||!(Number(e.rate)>0)||!/^\d{4}-\d{2}-\d{2}$/.test(e.effective||'')))error='У каждого сотрудника укажите имя, филиал, ставку больше нуля и дату начала условий.';
    if(step===5&&!$('#setup-confirm').checked){$('#setup-confirm').focus();return}
    if(error){$('#toast').hidden=true;$('#c-setup-errors').innerHTML=note('Шаг не сохранён',error,'bad');$('#c-setup-errors').scrollIntoView({block:'center'});return}
    state.setup=Math.max(state.setup,step+1);setupView=Math.min(step+1,5);if(step===5)state.setupEditing=false;save();render(true);toast(step===5?'Настройка завершена':'Шаг сохранён');
  },true);
  const baseEntries=Object.entries(screenNames).map(([id,title])=>({id,title,route:id,summary:MAXIMUS_HELP_DETAILS[id]?.[0]||`Раздел «${title}» открывается в выбранном рабочем месяце.`,steps:MAXIMUS_HELP_DETAILS[id]?.[1]||['Откройте раздел кнопкой ниже.','Проверьте месяц и филиал в верхней панели.'],keywords:[title,...(MAXIMUS_HELP_ALIASES[id]||[])],screens:[id]}));
  const entries=[
    {id:'partner-setup',title:'Настроить партнёра и юридическое лицо',route:'setup',setupStep:0,summary:'Партнёр определяет пространство учёта; юридическое лицо объединяет филиалы.',steps:['Укажите название партнёра, страну и валюту.','Проверьте юридическое лицо и первый месяц учёта.','Сохраните шаг и переходите к филиалам.'],keywords:['организация','партнер','юрлицо','юридическое','валюта','страна'],screens:['setup-0']},
    {id:'calendar-setup',title:'Проверить календарь первого месяца',route:'setup',setupStep:3,summary:'Норма часов должна относиться к выбранной стране и месяцу.',steps:['Выберите месяц календаря.','Проверьте норму часов. Учебные значения не заменяют реестр правил страны.','Сохраните шаг.'],keywords:['календарь','норма','часы','праздник'],screens:['setup-3']},
    {id:'branches-setup',title:'Добавить несколько филиалов',route:'setup',setupStep:1,summary:'В шаге «Филиалы» можно заполнить несколько филиалов за один раз.',steps:['Нажмите «Добавить филиал».','Укажите название и город. Повторите для остальных филиалов.','Нажмите «Сохранить и продолжить».'],keywords:['филиал','точка','пиццерия','несколько','второй','настроить филиалы'],screens:['setup-1','home'],featured:true},
    {id:'team-setup',title:'Добавить людей в команду',route:'setup',setupStep:2,summary:'В шаге «Команда» сотрудники добавляются по одному или списком.',steps:['Нажмите «Добавить сотрудника» или «Добавить списком».','Укажите филиал, должность, ставку и дату условий.','Сохраните шаг; список останется после возврата.'],keywords:['команда','люди','людей','сотрудники','человек','много','массово'],screens:['setup-2','people'],featured:true},
    {id:'month-flow',title:'С чего начать работу за месяц',route:'home',summary:'Начните с первичных данных. Главная подсказывает ближайшее незавершённое действие.',steps:['Проверьте часы филиалов.','Разберите документы и платежи.','Рассчитайте зарплату, проверьте результат и закройте месяц.'],keywords:['начало','порядок','что делать','месяц','непонятно'],screens:['home','setup-5'],featured:true},
    {id:'sources',title:'Какие источники нужны для отчёта',route:'integration',summary:'Часы, документы, расходы, банковские платежи и выручка нужны для полного результата.',steps:['Для часов начните с таблицы или ручного ввода.','Документы передают управляющие, выписку загружает бухгалтер.','Dodo IS подключается отдельно; недостающий источник должен быть явно отмечен.'],keywords:['источник','интеграция','додо','подключить','выручка'],screens:['setup-4','integration','pnl']},
    {id:'close-month',title:'Почему нельзя закрыть месяц',route:'closing',summary:'На странице закрытия показаны обязательные проверки и ссылки к исправлению.',steps:['Откройте «Закрытие месяца».','Нажмите «Исправить» у незавершённого пункта.','После завершения всех обязательных проверок подтвердите закрытие.'],keywords:['закрытие','закрыть','проверки','блокировка','утвердить'],screens:['closing'],featured:true},
    {id:'change-access',title:'Выдать доступ человеку',route:'access',roles:['admin','platform'],summary:'Сотрудник учёта и пользователь платформы — разные записи.',steps:['Укажите человека и одну роль.','Проверьте филиалы и срок доступа.','Посмотрите изменения перед подтверждением.'],keywords:['права','доступ','пригласить','роль','пользователь'],screens:['settings','access']},
    {id:'rule-read',title:'Понять и проверить правила расчёта',route:'rules',summary:'Правила открываются отдельно от ведомости. Изменение формулы требует права администратора.',steps:['Откройте правило и дату его действия.','Посмотрите формулу и источник значения.','Для изменения формулы обратитесь к администратору партнёра.'],keywords:['правила','формула','ставки','настройки','расчёт','страны'],screens:['settings','rules','trace']},
  ];
  const ids=new Set(entries.map(e=>e.route));
  window.maximusGuide=new ProductGuideAssistant({productName:'MAXIMUS',title:'Помощник MAXIMUS',entries:entries.concat(baseEntries.filter(e=>!ids.has(e.route))),getContext:()=>({screen:route==='setup'?'setup-'+setupView:route,screenTitle:screenNames[route],role:state.role,monthTitle:months[state.month]}),canNavigate:allowed,navigate:(target,entry)=>{if(target==='setup'&&entry.setupStep!==undefined){if(entry.setupStep>state.setup){go('setup');toast('Сначала завершите предыдущие шаги настройки.');return}if(state.setup===6)state.setupEditing=true;setupView=entry.setupStep}go(target)}});
  window.maximusWorkbook={branches,team,sync:syncConfiguration};
}

/* Product Guide: standalone, local, read-only help. Configuration contains no secrets. */
(function (global) {
  'use strict';
  class ProductGuide {
    constructor(config) {
      if (!config || typeof config.navigate !== 'function' || typeof config.getContext !== 'function') throw new TypeError('navigate and getContext are required');
      this.config = config;
      this.entries = config.entries || [];
      this.host = document.createElement('div');
      this.root = this.host.attachShadow({mode:'open'});
      this.root.innerHTML = `<style>
        :host{font:15px/1.5 var(--font,system-ui,sans-serif);color:var(--ink,#1b2028)}*{box-sizing:border-box}dialog{margin:0 0 0 auto;height:100dvh;max-height:100dvh;width:480px;max-width:100vw;border:0;border-left:1px solid var(--line,#dce1e7);padding:0;background:var(--surface,#fff);color:inherit;box-shadow:-16px 0 60px #182b4526}dialog::backdrop{background:#101e344d}.layout{height:100%;display:flex;flex-direction:column}header{padding:23px;border-bottom:1px solid var(--line,#dce1e7);display:flex;justify-content:space-between;gap:15px}h2{font-size:23px;line-height:1.2;margin:0 0 7px;letter-spacing:-.03em}p{margin:0 0 12px}small,.muted{color:var(--muted,#536071);font-size:13px}.body{flex:1;overflow:auto;padding:22px}.suggestions{display:grid;gap:8px;margin-bottom:24px}button{font:inherit;font-size:14px;color:var(--accent,#1f4e9c);border:1px solid var(--line,#dce1e7);background:var(--surface,#fff);border-radius:8px;min-height:44px;padding:10px 13px;text-align:left;cursor:pointer}button:hover{background:var(--accent-soft,#edf3fd)}button:focus-visible,input:focus-visible{outline:3px solid var(--accent,#1f4e9c);outline-offset:3px}.question{background:var(--accent-soft,#edf3fd);padding:12px 15px;border-radius:10px;margin:18px 0 14px}.answer{padding:4px 0 20px;border-bottom:1px solid var(--line,#dce1e7);margin-bottom:20px}.answer strong{font-size:17px;display:block;margin:0 0 10px}.answer ol{padding-left:22px;margin:12px 0}.answer li{margin:7px 0}.answer button{margin-top:8px;font-weight:600}.candidate{display:block;width:100%;margin-top:9px}form{padding:18px 22px;border-top:1px solid var(--line,#dce1e7)}label{display:block;font-size:13px;margin-bottom:7px}input{font:inherit;font-size:15px;width:100%;min-height:46px;padding:11px 12px;border:1px solid var(--muted,#536071);border-radius:8px;background:var(--surface,#fff);color:inherit}form button{background:var(--accent,#1f4e9c);color:var(--ink-inverse,#fff);width:100%;text-align:center;margin-top:10px}footer{font-size:12px;color:var(--muted,#536071);margin-top:10px}.context{margin-bottom:17px;font-size:13px;color:var(--muted,#536071)}@media(max-width:600px){header,.body,form{padding:18px}dialog{width:100vw}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
      </style><dialog aria-labelledby="help-title"><div class="layout"><header><div><h2 id="help-title"></h2><small>Подскажу, где находится нужное действие</small></div><button type="button" aria-label="Закрыть помощника">✕</button></header><section class="body"><div class="context"></div><div class="suggestions" aria-label="Подсказки для текущего экрана"></div><div class="messages" role="log" aria-live="polite" aria-relevant="additions"></div></section><form><label for="help-question">Что хотите сделать?</label><input id="help-question" name="question" placeholder="Например: добавить ещё один филиал" maxlength="500" autocomplete="off" required><button type="submit">Найти и подсказать</button><footer>Ответы из справки проекта. Помощник не меняет данные и права доступа.</footer></form></div></dialog>`;
      document.body.append(this.host);
      this.dialog = this.root.querySelector('dialog');
      this.messages = this.root.querySelector('.messages');
      this.input = this.root.querySelector('input');
      this.root.querySelector('header button').addEventListener('click',()=>this.dialog.close());
      this.dialog.addEventListener('close',()=>this.returnFocus?.focus());
      this.root.querySelector('form').addEventListener('submit',event=>{event.preventDefault();const q=this.input.value.trim();if(q){this.ask(q);this.input.value=''}});
    }
    normalize(value) {
      const common=new Set(['где','как','мне','надо','хочу','найти','добавить','много','нужно','можно','еще','чтобы','это','что','для','открыть']);
      return String(value).toLocaleLowerCase('ru').replaceAll('ё','е').replace(/[^\p{L}\p{N}\s]/gu,' ').split(/\s+/).filter(x=>x.length>2&&!common.has(x));
    }
    available(entry) {
      const context=this.config.getContext();
      return (!entry.roles || entry.roles.includes(context.role)) && (!this.config.canNavigate || this.config.canNavigate(entry.route));
    }
    search(query) {
      const words=this.normalize(query);
      if (!words.length) return [];
      return this.entries.filter(entry=>this.available(entry)).map(entry=>{
        const title=this.normalize(entry.title),keywords=this.normalize((entry.keywords||[]).join(' '));
        const matches=(terms,word)=>terms.some(term=>term.startsWith(word.slice(0,Math.min(word.length,5)))||word.startsWith(term));
        const score=words.reduce((total,word)=>total+(matches(title,word)?3:matches(keywords,word)?2:0),0);
        return {entry,score};
      }).filter(x=>x.score>0).sort((a,b)=>b.score-a.score).map(x=>x.entry).slice(0,4);
    }
    element(tag,text,cls) {const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node}
    showAnswer(entry) {
      if(!this.available(entry))return;
      const block=this.element('article',undefined,'answer');
      block.append(this.element('strong',entry.title),this.element('p',entry.summary));
      if(entry.steps?.length){const list=this.element('ol');entry.steps.forEach(step=>list.append(this.element('li',step)));block.append(list)}
      const action=this.element('button',entry.action||'Открыть нужный раздел');action.type='button';
      action.addEventListener('click',()=>{if(!this.available(entry))return;this.dialog.close();this.config.navigate(entry.route,entry)});block.append(action);
      this.messages.append(block);block.scrollIntoView({block:'nearest'});
    }
    ask(query) {
      this.messages.append(this.element('p',query,'question'));
      const found=this.search(query);
      if(!found.length){this.messages.append(this.element('p','Не нашёл точного ответа. Попробуйте название действия или выберите подсказку выше. Доступные разделы зависят от вашей роли.','answer'));return []}
      this.showAnswer(found[0]);
      if(found.length>1){const choices=this.element('div');choices.append(this.element('small','Также может подойти:'));found.slice(1).forEach(entry=>{const b=this.element('button',entry.title,'candidate');b.type='button';b.addEventListener('click',()=>this.showAnswer(entry));choices.append(b)});this.messages.append(choices)}
      return found.map(x=>x.id);
    }
    open() {
      this.returnFocus=document.activeElement;
      const context=this.config.getContext();
      const key=String(context.scopeKey||context.role||'');
      if(this.contextKey!==key)this.messages.replaceChildren();
      this.contextKey=key;
      this.root.querySelector('h2').textContent=this.config.title||'Помощник';
      this.root.querySelector('.context').textContent=[this.config.productName,context.screenTitle,context.monthTitle].filter(Boolean).join(' / ');
      const suggestions=this.root.querySelector('.suggestions');suggestions.replaceChildren();
      const preferred=this.entries.filter(e=>this.available(e)&&(e.screens||[]).includes(context.screen));
      const entries=preferred.length?preferred:this.entries.filter(e=>this.available(e)&&e.featured);
      entries.slice(0,4).forEach(entry=>{const b=this.element('button',entry.title);b.type='button';b.addEventListener('click',()=>this.showAnswer(entry));suggestions.append(b)});
      if(!this.dialog.open)this.dialog.showModal();this.input.focus();
    }
    destroy(){if(this.dialog.open)this.dialog.close();this.host.remove()}
  }
  global.ProductGuideAssistant=ProductGuide;
})(globalThis);

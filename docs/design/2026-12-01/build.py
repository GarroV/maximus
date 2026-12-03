"""Build an offline review package. No service, dependency install or deployment."""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import subprocess
import zipfile
from collections import Counter
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOWNLOADS = Path.home() / 'Downloads'
DEST = DOWNLOADS / 'MAXIMUS — три варианта платформы'
PROTOTYPES = DOWNLOADS / 'MAXIMUS — прототипы — 03.12.2026'
WORKBOOK_EVIDENCE = Path.home() / 'Documents/workbench/scratch/maximus-workbook-20261203'
FORMA = Path.home() / 'Documents/projects/forma'
KITS = [
    dict(id='A', name='По шагам', folder='A — По шагам',
         short='Один следующий шаг и видимый маршрут месяца.',
         audience='Новый партнёр, небольшая команда, бухгалтер после Excel.',
         metaphor='Маршрут месяца',
         guide='На главной показан один следующий шаг. Полоса «Данные → Зарплата → Закрытие → Результат» позволяет перейти в соседний этап. Настройка партнёра — отдельный маршрут из шести шагов; повторять его каждый месяц не нужно.',
         strength='Минимум решений на старте. Система объясняет, что делать сейчас и что будет дальше.',
         tradeoff='Опытный бухгалтер чаще проходит через обзор. Прямые переходы к разделам оставлены, чтобы маршрут не стал обязательным ритуалом.',
         onboarding='Пошаговая настройка → первая задача → полный маршрут месяца.',
         daily='Один следующий шаг, завершённые этапы остаются доступными для просмотра.',
         closure='Одна страница проверок, каждая ведёт к конкретному исправлению.',
         layout='Светлая левая панель, широкий рабочий лист, спокойная боковая памятка. Воздух вокруг следующего действия, компактные таблицы внутри этапа.'),
    dict(id='B', name='Очередь работы', folder='B — Очередь работы',
         short='Не искать раздел, а решить следующий рабочий вопрос.',
         audience='Бухгалтер и директор, у которых много документов и точек.',
         metaphor='Очередь решений',
         guide='Работа начинается с «Моей очереди». Слева вопросы, справа подробности выбранного. После выполнения вопрос исчезает из очереди. Разделы остаются доступными напрямую: очередь не заменяет реестры и не скрывает документы.',
         strength='Первичка и блокировки видны сразу. Разбор идёт по одному вопросу с сохранением контекста.',
         tradeoff='Качество зависит от правильной сборки очереди. Нужны понятные критерии приоритета и отсутствие дублирующих задач; автоматический произвольный приоритет не вводится.',
         onboarding='Короткая настройка → первая учебная задача → объяснение очереди на результате.',
         daily='Очередь слева, подробности справа; фильтр по вопросам перед расчётом.',
         closure='Нерешённые обязательные вопросы видны в очереди и на общей странице проверок.',
         layout='Тёмно-синяя навигация отделяет постоянный каркас от светлого рабочего пространства. Основной экран — список и подробности, без россыпи показателей.'),
    dict(id='C', name='Рабочая тетрадь', folder='C — Рабочая тетрадь',
         short='Знакомые реестры, связанные одним месяцем и источниками чисел.',
         audience='Опытный бухгалтер, регулярная работа с большими таблицами.',
         metaphor='Тетрадь учёта за месяц',
         guide='Сначала пройдите шесть шагов настройки: организация, филиалы, команда, календарь, источники и проверка. Филиалы и люди добавляются списками. После настройки главная показывает ближайшее действие за месяц. Помощник объясняет экран и находит нужную настройку; выбранные месяц и филиал сохраняются при переходах.',
         strength='Короткий доступ к реестрам и сверке. Уместная плотность, общий контекст и постоянная связь с источником.',
         tradeoff='Главная отдаёт приоритет ближайшему действию; редкие настройки открываются через отдельный раздел или помощника. Плотность реестров не переносится на телефон управляющего.',
         onboarding='Шесть шагов → несколько филиалов → команда по одному или списком → первый месяц.',
         daily='Главная показывает следующее действие и полноту данных. Реестры доступны из меню, настройки — отдельными карточками.',
         closure='Контрольный лист доступен рядом с рабочими разделами, итог связан с первичкой.',
         layout='Узкая светлая панель, рабочая полоса этапов, компактные реестры и контрольный лист. Внешний вид напоминает рабочий документ, а не копирует Excel.'),
]


def h(value: object) -> str:
    return html.escape(str(value), quote=True)


def revision(path: Path) -> str:
    return subprocess.run(['git', '-C', str(path), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()


def font_css() -> str:
    result = []
    for part, ranges in [
        ('latin', 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD'),
        ('latin-ext', 'U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF'),
        ('cyrillic', 'U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116'),
    ]:
        data = base64.b64encode((ROOT / f'src/web/static/web/fonts/golos-text-{part}.woff2').read_bytes()).decode()
        result.append(f"@font-face{{font-family:'Golos Text';font-style:normal;font-weight:400 900;font-display:swap;src:url(data:font/woff2;base64,{data}) format('woff2');unicode-range:{ranges}}}")
    return '\n'.join(result)


DOC_STYLE = """
:root{--canvas:#f7f9fb;--surface:#fff;--ink:#1b2028;--muted:#536071;--line:#dce1e7;--accent:#1f4e9c;--accent-soft:#edf3fd;--ok:#17633e;--warn:#845016;--bad:#ab2939}*{box-sizing:border-box}body{font:16px/1.65 'Golos Text',Arial,sans-serif;background:var(--canvas);color:var(--ink);margin:0;font-variant-numeric:tabular-nums}a{color:var(--accent);text-underline-offset:4px}button,input,select{font:inherit;min-height:44px;padding:9px 14px;border:1px solid var(--line);border-radius:7px;background:var(--surface);color:var(--ink)}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:4px}nav.top{border-bottom:1px solid var(--line);background:var(--surface);padding:15px 4vw;display:flex;justify-content:space-between;gap:20px;font-size:14px;align-items:center}nav.top div{display:flex;gap:18px;flex-wrap:wrap}.brand{display:flex;align-items:center;gap:10px;letter-spacing:.04em;font-weight:700}.brand img{width:30px;height:30px;border-radius:7px}main{max-width:1280px;padding:50px 32px 85px;margin:auto}h1,h2,h3{line-height:1.18;letter-spacing:-.035em;font-weight:600;margin:0}h1{font-size:50px;max-width:20ch;margin-bottom:22px}h2{font-size:30px;margin:0 0 20px}h3{font-size:21px;margin-bottom:13px}p{max-width:80ch;margin:0 0 18px}.lead{font-size:20px;color:var(--muted);max-width:65ch}.muted{color:var(--muted)}.small{font-size:13px}.section{margin-top:50px}.hero{padding:15px 0 40px;border-bottom:1px solid var(--line)}.hero .date{font-size:14px;color:var(--muted);margin-bottom:24px}.pill{display:inline-block;background:var(--accent-soft);color:var(--accent);padding:5px 10px;font-size:13px;border-radius:5px;font-weight:550}.callout{padding:20px 24px;border:1px solid #bdd0ef;background:var(--accent-soft);border-radius:9px;margin:24px 0;font-size:15px}.callout.warn{background:#fff4df;border-color:#d5b077;color:var(--warn)}.kits{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin-top:30px}.kit{background:var(--surface);border:1px solid var(--line);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}.kit-body{padding:25px;display:flex;flex-direction:column;flex:1}.kit-body h2{font-size:29px;margin:12px 0}.kit p{font-size:14px;color:var(--muted)}.kit .links{margin-top:auto;padding-top:18px;display:grid;gap:12px;font-size:14px}.kit .primary{display:inline-block;text-align:center;background:var(--accent);color:#fff;border-radius:7px;padding:12px 17px;text-decoration:none;font-weight:550}.kit .letter{font-size:13px;color:var(--accent);font-weight:600}.kit figure{margin:0;border-bottom:1px solid var(--line);background:#e9eff7;aspect-ratio:1.6;display:grid;place-items:center;overflow:hidden}.kit figure img{width:100%;height:100%;object-fit:cover;object-position:top left}.mini{width:90%;height:83%;background:white;border:1px solid #c4cfe0;border-radius:6px;display:flex;overflow:hidden;box-shadow:0 5px 15px #14274710}.mini .rail{width:20%;background:#eef2f7;border-right:1px solid #dce1e7;padding:12px 6px}.mini .rail i{display:block;height:5px;background:#acbad0;margin:12px 0;width:80%}.mini .rail i:first-child{background:#1f4e9c;height:12px;width:40%;margin:0 0 22px}.mini .work{padding:15px 10px;flex:1}.mini .work b{height:8px;display:block;background:#425a7e;width:62%;margin-bottom:13px}.mini .line{height:5px;background:#dae2ed;margin:10px 0}.mini .mainbox{height:45%;background:#edf3fd;padding:12px;margin-bottom:15px;border:1px solid #c6d6ee}.mini.B .rail{background:#172a46}.mini.B .work{display:grid;grid-template-columns:36% 64%;gap:5px}.mini.B .mainbox{height:100%;background:#f4f6fa}.mini.C .mainbox{height:70%;background:repeating-linear-gradient(0deg,#fff,#fff 18px,#dce1e7 19px,#dce1e7 20px)}.tablewrap{overflow:auto;border:1px solid var(--line);border-radius:9px;background:var(--surface)}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:14px 17px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{font-size:13px;background:#edf1f7;color:#3c4c63;font-weight:600}tr:last-child td{border-bottom:0}td code{font-size:12px;word-break:break-word;white-space:normal}code{font-size:13px;background:#edf1f7;padding:2px 5px;border-radius:4px}ol,ul{padding-left:22px}li{margin:8px 0}.panel{border:1px solid var(--line);border-radius:10px;background:var(--surface);padding:25px;margin-top:20px}.panel h2{font-size:25px}.cols{display:grid;grid-template-columns:1fr 1fr;gap:24px}.cols .panel{margin:0}.steps{counter-reset:step;display:grid;gap:17px}.step{padding:25px;border:1px solid var(--line);border-radius:10px;background:var(--surface);display:grid;grid-template-columns:36px minmax(0,1fr);gap:16px;break-inside:avoid}.step:before{counter-increment:step;content:counter(step);color:var(--accent);font-size:26px;line-height:1.2}.step h3{margin-bottom:10px}.step p{font-size:15px;margin-bottom:10px}.step dl{display:grid;grid-template-columns:96px 1fr;gap:7px 14px;margin:15px 0;font-size:14px}.step dt{color:var(--muted)}.step dd{margin:0}.step .jump{display:inline-block;font-size:14px;font-weight:550;margin-top:7px}.controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:20px 0}.controls input{flex:1;min-width:200px}.controls label{font-size:13px}details{border-top:1px solid var(--line);padding:15px 0}summary{cursor:pointer;font-weight:550}summary small{font-weight:400;color:var(--muted);margin-left:10px}.finding{border-top:1px solid var(--line);padding:24px 0}.finding h3{font-size:23px}.finding .severity{font-size:12px;display:inline-block;padding:3px 8px;border-radius:4px;background:#fff4df;color:#845016;margin-bottom:10px}.finding p{font-size:15px}.finding .evidence{font-size:13px;color:var(--muted)}.rule-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.rule-grid .panel{margin:0}.swatches{display:flex;gap:12px;flex-wrap:wrap}.swatch{min-width:120px;border:1px solid var(--line);border-radius:8px;overflow:hidden;background:var(--surface)}.swatch i{height:50px;display:block}.swatch span{display:block;padding:10px;font-size:13px}.badge{font-size:12px;padding:4px 8px;border-radius:4px;background:#edf1f7}.sources li{font-size:13px}.numbers{display:flex;gap:40px;margin-top:25px;flex-wrap:wrap}.numbers strong{font-size:28px;display:block;line-height:1.2}.numbers small{color:var(--muted);font-size:13px}.pagebreak{break-before:page}.sticky-tools{position:sticky;top:0;z-index:2;background:var(--canvas);padding:12px 0}.checklist{list-style:none;padding:0}.checklist li{padding:13px 0;border-bottom:1px solid var(--line)}.checklist label{display:flex;gap:12px;align-items:flex-start;cursor:pointer}.checklist input{min-height:21px;width:21px;height:21px;accent-color:var(--accent);flex-shrink:0;margin-top:3px}.checklist input:checked+span{text-decoration:line-through;color:var(--muted)}.intro-image{width:100%;border:1px solid var(--line);border-radius:9px;margin:22px 0}.coverage td:first-child{min-width:180px}.inventory{font-size:12px}.inventory th,.inventory td{padding:10px}.inventory td{max-width:300px;overflow-wrap:anywhere}.inventory td code{font-size:11px}.sticky-tools .count{font-size:13px;color:var(--muted)}footer{margin-top:50px;padding-top:25px;border-top:1px solid var(--line);color:var(--muted);font-size:13px}.inline-links{display:flex;gap:15px;flex-wrap:wrap}.inline-links a{font-size:14px}@media(max-width:850px){main{padding:30px 20px 60px}h1{font-size:36px}h2{font-size:26px}.lead{font-size:18px}.kits{grid-template-columns:1fr}.kit{display:grid;grid-template-columns:40% 60%}.kit figure{aspect-ratio:auto;border-right:1px solid var(--line);border-bottom:0}.kit-body{padding:22px}.cols,.rule-grid{grid-template-columns:1fr}.step{padding:20px;grid-template-columns:26px 1fr;gap:10px}.step dl{grid-template-columns:1fr;gap:3px}.step dd{margin-bottom:8px}nav.top{display:block}nav.top>div{margin-top:10px}.hero{padding-bottom:25px}.numbers{gap:22px}.swatch{min-width:105px}.section{margin-top:35px}.tablewrap td{min-width:150px}.controls input{min-width:100%}.mini{height:70%;width:92%}.mini .rail{width:24%}}@media(max-width:520px){.kit{display:flex}.kit figure{aspect-ratio:1.7;border-right:0;border-bottom:1px solid var(--line)}.mini{height:85%;width:90%}h1{font-size:33px}.numbers{gap:20px}.numbers strong{font-size:24px}.panel{padding:20px}.step h3{font-size:20px}th,td{padding:11px 13px}}@media print{body{background:#fff;font-size:11pt}nav.top,.no-print,.sticky-tools,button{display:none!important}main{padding:0;max-width:none}h1{font-size:28pt;max-width:none}h2{font-size:22pt}.tablewrap{overflow:visible;border:0}table{font-size:9pt}th,td{padding:7px;border:1px solid #ddd}.panel,.step,.finding,.kit{break-inside:avoid;box-shadow:none}.kits{display:block}.kit{margin-bottom:20px}.kit figure{display:none}.step p{font-size:10pt}.step dl{font-size:9pt}.section{margin-top:25px}.hero{padding:0 0 20px}a{color:#000}.tablewrap td{min-width:0}.cols{display:block}.cols .panel{margin-bottom:20px}.intro-image{max-height:340px;object-fit:contain;object-position:left top}.inline-links{display:none}}
"""


class Controls(HTMLParser):
    tags = {'a', 'button', 'input', 'select', 'textarea', 'summary', 'form'}

    def __init__(self, path: str):
        super().__init__(convert_charrefs=True)
        self.path, self.items, self.stack = path, [], []

    def handle_starttag(self, tag, attrs):
        if tag not in self.tags:
            return
        a = dict(attrs)
        if tag == 'input' and a.get('type') in {'hidden', 'submit'}:
            if a.get('type') == 'hidden':
                return
        item = dict(file=self.path, line=self.getpos()[0], tag=tag,
                    type=a.get('type', ''), name=a.get('name', ''),
                    id=a.get('id', ''), label=a.get('aria-label') or a.get('title') or a.get('placeholder') or '',
                    dynamic=False, text=[])
        self.items.append(item)
        if tag not in {'input'}:
            self.stack.append(item)

    def handle_data(self, data):
        for item in self.stack:
            if item['tag'] != 'form':
                item['text'].append(data)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]['tag'] == tag:
                self.stack.pop(i)
                break


def strip_preserve_lines(match):
    return '\n' * match.group().count('\n')


def source_inventory():
    items, files = [], []
    for path in sorted((ROOT / 'src').rglob('*.html')):
        if 'templates' not in path.parts:
            continue
        source = path.read_text()
        clean = re.sub(r'{%\s*comment\s*%}.*?{%\s*endcomment\s*%}|{#.*?#}|<!--.*?-->', strip_preserve_lines, source, flags=re.S)
        clean = re.sub(r'{%\s*(?:translate|trans)\s+([\'"])(.*?)\1[^%]*%}', lambda m: m[2] + '\n' * m[0].count('\n'), clean, flags=re.S)
        clean = re.sub(r'{%.*?%}', strip_preserve_lines, clean, flags=re.S)
        clean = re.sub(r'{{\s*(.*?)\s*}}', lambda m: '«' + m[1] + '»' + '\n' * m[0].count('\n'), clean, flags=re.S)
        rel = str(path.relative_to(ROOT))
        parser = Controls(rel)
        parser.feed(clean)
        files.append(dict(file=rel, elements=len(parser.items)))
        for item in parser.items:
            text = re.sub(r'\s+', ' ', ' '.join(item.pop('text'))).strip()
            item['label'] = item['label'] or text or item['name'] or item['id'] or 'Без статической подписи'
            item['dynamic'] = '«' in item['label'] or item['label'] == 'Без статической подписи'
            item['label'] = item['label'][:240]
            item['requirement'] = requirement(item)
            item['module'] = module_for(rel)
            item['key'] = f'C{len(items)+1:04}'
            items.append(item)
    return items, files


class DesignOutline(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.capture = None
        self.parts = []
        self.headings = []
        self.controls = 0

    def handle_starttag(self, tag, attrs):
        if tag in {'h1', 'h2', 'h3'}:
            self.capture = tag
            self.parts = []
        if tag in {'button', 'input', 'select', 'textarea', 'a', 'summary'}:
            self.controls += 1

    def handle_data(self, data):
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == self.capture:
            text = re.sub(r'\s+', ' ', ' '.join(self.parts)).strip()
            if text and text not in self.headings:
                self.headings.append(text)
            self.capture = None


def design_inventory():
    result = []
    for path in sorted((ROOT / 'Дизайн-система MAXIMUS').glob('*.html')):
        source = path.read_text()
        source = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', '', source, flags=re.S | re.I)
        parser = DesignOutline()
        parser.feed(source)
        result.append(dict(file=path.name, headings=parser.headings, controls=parser.controls))
    return result


def module_for(path):
    mapping = [('timesheet', 'Табель'), ('inbox', 'Документы'), ('papers', 'Документы'), ('supplier', 'Документы'), ('expense', 'Расходы'), ('cash', 'Касса'), ('bank', 'Банк'), ('statement', 'Банк'), ('reconcile', 'Сверка'), ('trace', 'Состав суммы'), ('payroll', 'Ведомость'), ('person_pay', 'Ведомость'), ('reports', 'Отчёты'), ('period', 'Месяц'), ('employee', 'Сотрудники'), ('people', 'Сотрудники'), ('person', 'Сотрудники'), ('rules', 'Правила'), ('roles', 'Доступы'), ('platform', 'Платформа'), ('directory', 'Справочники'), ('guide', 'Онбординг'), ('login', 'Вход'), ('google', 'Вход'), ('components', 'Общий каркас'), ('print', 'Печать')]
    return next((v for k, v in mapping if k in path), 'Общие страницы')


def requirement(item):
    tag, typ, label, path = item['tag'], item['type'], item['label'].lower(), item['file']
    if tag == 'form':
        return 'При отправке: проверить обязательные поля; сохранить введённое при отказе; назвать результат и следующий шаг; исключить повторную запись.'
    if tag == 'a':
        return 'Переход с понятным назначением; сохранить рабочий месяц и точку; показать текущую область и путь назад; не изменять данные переходом.'
    if tag in {'input', 'textarea', 'select'}:
        if typ == 'password':
            return 'Видимая подпись; current-password; отсутствие рабочего пароля в демо; общий ответ об ошибке входа без раскрытия существования учётки.'
        if typ == 'file':
            return 'Понятные допустимые форматы; имя/размер выбранного файла; загрузка и повтор при ошибке; предпросмотр до записи; результат по строкам.'
        if typ == 'checkbox':
            return 'Полная кликабельная подпись; состояние доступно клавиатуре и диктору; не выбирать финансовые решения без человека; показать область массового действия.'
        if typ in {'number', 'month', 'date'} or any(w in item['name'].lower() for w in ['amount', 'hour', 'date', 'month', 'rate']):
            return 'Подпись + единица + формат; локаль RU/EN/SR; проверка диапазона; ошибка рядом с полем; не превращать отсутствующие данные в ноль; дата действия видна.'
        if tag == 'select':
            return 'Видимая подпись; осмысленный начальный выбор; при 10–50 точках поиск по имени/городу; выбор не меняет соседние данные незаметно.'
        return 'Видимая подпись, помощь до фокуса, обязательность словами; ошибка с исправлением рядом с полем; введённое остаётся при отказе; фокус виден.'
    if any(w in label for w in ['открыть заново', 'снять', 'удал', 'reopen', 'revoke', 'увол', 'отменить утверждение']):
        return 'Показать объект, область и последствия; обязательная причина для изменения закрытого/доступа; предпросмотр; отмена; запись в историю; серверная проверка права.'
    if any(w in label for w in ['закры', 'утвер', 'подтверд', 'approve', 'confirm']):
        return 'Объяснить, что именно подтверждается; показать блокировки и ссылки к исправлению; область действия до подтверждения; повтор не создаёт дубль; результат словами.'
    if any(w in label for w in ['экспорт', 'выгру', 'скача', 'печат', 'download', 'export']):
        return 'До действия: месяц, точки, регистры по правам, формат и состав; после: файл или понятная ошибка; скачивание не изображать отправкой/выплатой.'
    return 'Название как результат действия; одно главное действие на задачу; состояния обычное/фокус/занято/успех/ошибка/недоступно; причина отказа рядом; понятный следующий шаг.'


COVERAGE = [
    ('1 · Табель', 'timesheet', 'Обычные/ручные часы, источник, расхождение, сохранение; подтверждение точки, закрытый месяц; карточки телефона.'),
    ('2 · Сверка с таблицей', 'reconcile', 'Excel → расчёт → разница → источник; неизвестные строки, округление, сохранённая проверка.'),
    ('3 · Инбокс и документы', 'documents', 'Единый реестр, фото, разнесение, независимая проверка, подтверждено; никакой предвыбранной статьи.'),
    ('4 · Закрытие месяца', 'closing', 'Полнота первички, исправления, блокировки, подтверждение всего месяца; повторное открытие с причиной.'),
    ('5 · P&L', 'pnl', 'Выручка, операционный результат, доля, период/точка; раскрытие к источнику; предварительный/закрытый.'),
    ('6 · Наличные расходы', 'expense', 'Три обязательных поля, фото, черновик, валидация, успех; движение кассы отдельно от P&L.'),
    ('7 · Банк', 'bank', 'Выписка, кандидат связи, подтверждение, операция без пары; повтор без дублирования; статус загрузки.'),
    ('8 · Сотрудники и условия', 'person', 'Справочник, карточка, версия с даты, след условий; сотрудник и пользователь различаются.'),
    ('9 · Ведомость', 'payroll', 'Расчёт/пересчёт, итог, строки сотрудников, состав суммы и источник; экспорт.'),
    ('10 · Вход и каркас', 'login', 'Отдельная поверхность до входа, Google/пароль, профиль, роль, месяц, точка, помощь, тема.'),
    ('11 · Администрирование', 'access', 'Учётки, роль, область, срок, причина и предпросмотр; отдельно платформа и пространство.'),
    ('12 · Аналитика по людям', 'analytics', 'Оплата по точкам, общий контекст месяца, переход в ведомость; никаких выдуманных трендов.'),
    ('13 · Telegram', 'integration', 'Не предлагается как доступный канал: в текущей карте он ещё не построен. Мобильный веб доступен отдельно.'),
    ('14 · Статьи', 'articles', 'Человеческое название, применимость в формах, место в отчёте, дата действия.'),
    ('15 · Распределение', 'allocation', 'Доли по точкам и проверка 100 %, родительский документ, разнесение и вторая рука различаются.'),
    ('16 · Оплата и календарь', 'calendar', 'Норма конкретного месяца, должности, новая версия и предпросмотр массовой правки.'),
    ('17 · Правила страны', 'rules', 'Название и формула, источник значения, дата, уровень; объяснение до редактирования. Рамки страны не придумываются.'),
    ('Роли и права', 'accessEdit', 'Один уровень, область, срок, причина; предпросмотр того, что человек получит. Нельзя считать скрытое меню защитой.'),
    ('Онбординг', 'setup', 'Шесть шагов настройки и отдельный первый месяц. Продолжить позже, возврат, завершено по данным.'),
    ('Печатные формы', 'exports', 'Предпросмотр, формат/состав, HTML ведомости и листка. Настоящий банковский файл не имитируется.'),
    ('Мобильный прототип', 'home', 'По роли управляющего: сегодня → часы / расход / фото. Суммы зарплат и чужие точки скрыты.'),
    ('Тёмная тема', 'components', 'Семантические токены и тот же набор компонентов; контраст и видимый фокус.'),
    ('Прототип', 'catalog', 'Карта всех поверхностей и переходы. Полный длинный список существует только для просмотра пакета.'),
    ('Этап 1 · Направления', 'home', 'Три способа работы: маршрут, очередь, тетрадь. Единый язык Додо, разные композиции и ежедневный цикл.'),
    ('Этап 2 · Компоненты', 'components', 'Кнопки, поля, ошибки, состояния сохранения, метки, таблицы, диалоги, тема и клавиатура.'),
    ('Этап 4 · Передача', 'guide', 'Сценарии, спецификация компонентов, карта старых модулей, источники и границы; гайд в каждом комплекте.'),
    ('Платформенный кабинет', 'platform', 'Пространства, пользователи, первый администратор, история; финансовый контекст не открывается автоматически.'),
    ('Поправки за закрытый месяц', 'retro', 'Было → уточнено → разница; перенос в открытый месяц, причина, защита от повторного начисления.'),
    ('Спорная строка', 'frozen', 'Фиксация суммы с причиной; пересчёт остальных строк; снятие фиксации и история.'),
    ('Поставщики и точки', 'counterparties', 'Реквизиты, предложения по статьям, принадлежность точки с даты; отдельные роли и учётные сотрудники.'),
    ('Пустота и ошибки', 'states', 'Нет данных / нет результата фильтра / нет доступа / сессия завершилась / не сохранилось — разные объяснения и действия.'),
]

FINDINGS = [
    ('Главная страница должна начинаться с работы человека', 'Сейчас стартовая страница «Табель по месяцам» сочетает список месяцев, общую полосу шагов, создание месяца и настройку партнёра. Все элементы полезны по отдельности, но они конкурируют за первое действие.', 'src/web/templates/web/periods.html; src/web/templates/web/components/setup_card.html', 'A показывает первый незавершённый шаг; B — очередь открытых вопросов; C — рабочие разделы месяца. Настройка существует отдельно от постоянной главной.'),
    ('Один следующий шаг вместо общих глаголов', 'В настройке главные действия названы «Сделать» и «Открыть». Пользователь должен дочитать соседний текст, чтобы понять результат кнопки.', 'src/web/templates/web/components/setup_card.html: кнопки первого и последующих шагов', 'Названия по результату: «Сохранить и продолжить», «Подтвердить часы», «Сохранить расход». Повторяющееся действие сохраняет название на всех экранах.'),
    ('Функциональная навигация уступает месту рабочим областям', 'Текущий словарь группирует пункты в «Сбор данных», «Расчёт», «Отчёты», «Справочники», «Настройки». Реальная видимость уже фильтруется по роли; старую претензию про 20 пунктов нельзя автоматически считать текущей.', 'src/web/navigation.py: GROUPS, visible_for(), sections(), _tabs()', 'Не больше шести постоянных областей для финансовых ролей, пять действий у управляющего. Внутри — соседние рабочие страницы; недоступные и отсутствующие функции не рекламируются.'),
    ('Проверять весь месяц, даже при выбранной точке', 'Выбор точки — полезный рабочий срез, но действие «закрыть месяц» имеет другую область. Если не назвать её, человек может решить, что закрывает только текущую точку.', 'src/web/templates/web/period.html; src/web/period_pages.py; src/web/views.py и маршруты периода', 'На закрытии явно написано «весь партнёр, 3 точки». Проверки готовности считаются по всему периоду, фильтр отчёта не уменьшает обязательную проверку.'),
    ('Документ, расход и платёж — три разных смысла', 'Продукт уже разделяет необработанные фото, учётную строку расхода и платёж. Экраны и названия должны объяснять это человеку без знакомства со схемой данных.', 'docs/architecture.md: сценарии наличных, бумаги, поставщики; src/web/papers.py; src/web/bank.py', 'В мобильном входе два отдельных действия: «Добавить расход» и «Передать документ». В банке подтверждается связь, в документах — содержание; эти отметки не подменяют друг друга.'),
    ('Вторая рука должна быть видна до первой кнопки', 'Разнесение и подтверждение представлены разными правами и очередями. Для нового человека это может выглядеть как незавершённое сохранение, если не показать следующий этап.', 'src/web/two_hands_views.py; docs/architecture.md; docs/furca/blocks/suppliers.md', 'После разнесения статус «Нужна независимая проверка», указаны участник и следующий шаг. Собственный документ нельзя подтвердить под тем же участником.'),
    ('Числа нуждаются в постоянных точных названиях', 'В проекте несколько финансовых величин: выплата сотрудникам, расходы на персонал, кассовое движение и результат P&L. Похожая типографика не должна делать их взаимозаменяемыми.', 'src/web/templates/web/periods.html; src/web/templates/web/period.html; docs/architecture.md: касса и P&L', 'К выплате, выручка, операционный результат и касса названы полностью; у суммы есть единица, период, область и источник. Ноль и отсутствие данных различаются.'),
    ('Встроенные руководства уже отстают от стартового сценария', 'Реестр гайдов прямо фиксирует: карточка настройки добавлена 12.11, но в «Первом месяце» и гайде ещё не показана. Это подтверждённое расхождение документации, а не предположение по старому скриншоту.', 'docs/user-guides.md: строка внутреннего гайда; src/web/setup_progress.py', 'У каждого варианта свой гайд с названиями его навигации, запуском, ежедневной работой, критериями готовности и ошибками. Пакет помечен как гайд к макету, не к развёрнутому продукту.'),
    ('Управляющему нужен короткий мобильный вход', 'Текущая навигация ведёт ограниченного управляющего прямо в рабочий табель; в месяце уже есть блок его задачи. Эти улучшения сохраняем, а не объявляем отсутствующими.', 'src/web/navigation.py: timesheet-current; src/web/templates/web/period.html: manager_task', 'Отдельная «Сегодня» с тремя большими действиями. Часы — карточками, расход — три обязательных поля, документы — фото. Зарплатных итогов в этом кабинете нет.'),
    ('Контраст нельзя переносить из брендовой палитры автоматически', 'История forma содержит уже исправленные потери контраста вторичного текста и акцентного текста на заливке. Бренд и интерфейс в каноне сознательно разделены.', 'forma/dodo/docs/layers.md; forma/dodo/docs/decisions.md: 24 и 28.09.2026', 'Сохраняем семантические пары. Базовый текст не мельче 14–15 px, метаданные от 12–13 px; 4,5:1 для обычного текста. Проверка ключевых пар светлой и тёмной тем — в отчёте проверки.'),
    ('Доступ к платформе не равен членству партнёра', 'Отдельный платформенный кабинет и партнёрские роли уже описаны в архитектуре. Совместить их в одно меню означало бы обещать финансовые данные по праву управления пространствами.', 'docs/platform-admin.md; src/web/navigation.py: /platform/; src/web/platform_views.py', 'Отдельные реестры пространств и учёток, видимый контекст. Учётный сотрудник, пользователь и приглашение не смешиваются.'),
    ('Исторические артефакты не должны диктовать сегодняшние права', 'Старый design-brief описывает несколько ролей у одной учётки. Локальные факты дизайн-системы и текущий sidenav задают одну роль. Аналогично источники данных в старом макете шире реально подключённого.', 'docs/design-brief.md; Дизайн-система MAXIMUS/CLAUDE.md; src/web/templates/web/components/README.md; src/web/navigation.py', 'В шапке одна роль. Область и права проверяются отдельно. Dodo IS и Telegram не объявляются работающими на основании рисунка.'),
]


def document(title, body, depth=0, extra_script=''):
    prefix = '../' * depth
    mark = 'data:image/svg+xml;base64,' + base64.b64encode((ROOT / 'src/web/static/web/mark-small.svg').read_bytes()).decode()
    return f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(title)} · MAXIMUS</title><style>{FONTS}{DOC_STYLE}</style></head><body><nav class="top" aria-label="Материалы пакета"><a class="brand" href="{prefix}index.html"><img src="{mark}" alt="">MAXIMUS</a><div><a href="{prefix}index.html">Три варианта</a><a href="{prefix}Разбор и спецификация.html">Разбор и спецификация</a><a href="{prefix}Все элементы.html">Все элементы</a></div></nav><main>{body}<footer>MAXIMUS · Дизайн-проработка 03.12.2026 · Интерактивные макеты, учебные данные. Внедрение в рабочий продукт выполняется после выбора направления.</footer></main>{extra_script}</body></html>'''


def prototype(kit):
    css = FONTS + (HERE / 'prototype.css').read_text()
    mark = 'data:image/svg+xml;base64,' + base64.b64encode((ROOT / 'src/web/static/web/mark-small.svg').read_bytes()).decode()
    config = 'const CONFIG=' + json.dumps(kit, ensure_ascii=False) + ';const MARK=' + json.dumps(mark) + ';\n'
    js = config + (HERE / 'prototype.js').read_text() + '\n' + (HERE / 'extended.js').read_text() + '\nrender();'
    if kit['id'] == 'C':
        css += (HERE / 'workbook.css').read_text()
        js = workbook_terms(js)
        js += '\n' + (ROOT / 'packages/product-guide/guide-assistant.js').read_text()
        js += '\n' + (HERE / 'workbook-help.js').read_text()
        js += '\n' + (HERE / 'workbook.js').read_text() + '\nrender();'
    return f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>MAXIMUS · {h(kit['name'])}</title><style>{css}</style></head><body><a href="#main" class="skip">Перейти к содержимому</a><div id="app"></div><dialog id="dialog" class="modal" aria-labelledby="dialog-title"></dialog><div id="toast" class="toast" role="status" aria-live="polite" hidden></div><noscript>Для кликабельного макета нужен JavaScript. Текстовый гайд и спецификация открываются без него.</noscript><script>{js}</script></body></html>'''


def workbook_terms(text):
    phrases = {'своей точки':'своего филиала','этой точки':'этого филиала',
               'каждой точки':'каждого филиала','одной точки':'одного филиала',
               'выбранной точки':'выбранного филиала','свою точку':'свой филиал',
               'правильную точку':'правильный филиал','на свою точку':'на свой филиал',
               'с точки':'с филиала','для точки':'для филиала'}
    for source, target in phrases.items():
        text = re.sub(re.escape(source), target, text, flags=re.I)
    genitive = r'\b(управляющий|управляющего|управляющему|название|названия|имя|команда|команды|часы|часов|табель|табеля|касса|кассы|остаток|сотрудники|сотрудников|сотрудника|люди|людей|проверка|подтверждение) точки\b'
    text = re.sub(genitive, lambda m: m[1] + ' филиала', text, flags=re.I)
    forms = {'точка':'филиал','точки':'филиалы','точек':'филиалов','точке':'филиале',
             'точку':'филиал','точкам':'филиалам','точками':'филиалами','точкой':'филиалом'}
    return re.sub(r'\b(?:'+'|'.join(forms)+r')\b',lambda m:forms[m[0].lower()].capitalize() if m[0][0].isupper() else forms[m[0]],text,flags=re.I)


def preview_image(kit):
    p = DEST / 'Проверка' / f'{kit["id"]}-desktop.png'
    if kit['id'] == 'C' and (WORKBOOK_EVIDENCE / 'home-fresh.png').exists():
        p = WORKBOOK_EVIDENCE / 'home-fresh.png'
    if p.exists():
        return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" alt="Стартовый экран варианта {kit["id"]} {h(kit["name"])}">'
    return f'<div class="mini {kit["id"]}" aria-hidden="true"><div class="rail"><i></i><i></i><i></i><i></i><i></i></div><div class="work"><b></b><div class="mainbox"><div class="line"></div><div class="line"></div></div><div class="line"></div><div class="line"></div><div class="line"></div></div></div>'


def index_body(items, files):
    body = '''<section class="hero"><p class="date">Додо / MAXIMUS / 03 декабря 2026</p><h1>Одна платформа.<br>Три способа сделать работу понятной.</h1><p class="lead">Не три палитры, а три разных рабочих подхода: маршрут месяца, очередь решений и связанная рабочая тетрадь.</p><p>Сначала откройте главную каждого варианта. Затем пройдите одинаковую задачу: расход → документ → часы → расчёт → закрытие. В полосе просмотра сверху можно выбрать роль управляющего или директора.</p><div class="callout"><strong>Моя рекомендация — A «По шагам».</strong> Он точнее отвечает приоритету нового пользователя: объясняет порядок работы и показывает один следующий шаг. B лучше при большом потоке первички; C — для регулярной работы опытного бухгалтера. Это проектная оценка, не результат пользовательского исследования.</div></section><section class="kits">'''
    for k in KITS:
        folder = h(k['folder'])
        body += f'''<article class="kit"><figure>{preview_image(k)}</figure><div class="kit-body"><div class="letter">Вариант {k['id']} · {h(k['metaphor'])}</div><h2>{h(k['name'])}</h2><p>{h(k['short'])}</p><p><strong>Для кого:</strong> {h(k['audience'])}</p><div class="links"><a class="primary" href="{folder}/Платформа.html">Открыть кликабельный вариант</a><a href="{folder}/Гайд онбординга.html">Гайд онбординга и ежедневной работы</a><a href="{folder}/Комплект.html">Сценарии, устройство и компромиссы</a></div></div></article>'''
    body += '''</section><section class="section"><h2>Разница в работе</h2><div class="tablewrap"><table><thead><tr><th>Момент</th><th>A · По шагам</th><th>B · Очередь работы</th><th>C · Рабочая тетрадь</th></tr></thead><tbody>'''
    for label, key in [('Первый вход', 'onboarding'), ('Каждый день', 'daily'), ('Закрытие месяца', 'closure'), ('Компромисс', 'tradeoff')]:
        body += f'<tr><td><strong>{label}</strong></td>' + ''.join(f'<td>{h(k[key])}</td>' for k in KITS) + '</tr>'
    body += f'''</tbody></table></div></section><section class="section"><h2>Что проработано в каждом комплекте</h2><div class="rule-grid"><section class="panel"><h3>Весь путь человека</h3><p>Вход и настройка, ежедневный сбор данных, документы, зарплата, сверка, закрытие, отчёт, экспорт. Отдельный мобильный путь управляющего.</p></section><section class="panel"><h3>Каждый тип элемента</h3><p>Навигация, поля, кнопки, таблицы, диалоги, статусы, пустота, отказ, сохранение и восстановление. Реестр содержит {len(items)} элементов из {sum(f['elements']>0 for f in files)} шаблонов с органами управления.</p></section><section class="panel"><h3>Онбординг</h3><p>Гайд в макете и автономный файл в каждом комплекте: зачем, где, готово когда, что делать при ошибке. Упражнения и чек-лист запуска.</p></section></div></section><section class="section"><h2>Как сравнить за 15 минут</h2><ol><li>Откройте A, B и C. Найдите следующее действие за месяц без гайда.</li><li>Добавьте расход 1 250 RSD с описанием. Проверьте ошибку пустой формы и успешную запись.</li><li>Откройте ведомость и нажмите сумму сотрудника: понятно ли, откуда число?</li><li>Откройте закрытие месяца: найдите препятствие и перейдите к исправлению.</li><li>Выберите «Управляющий точки» в полосе просмотра. Найдите часы, расход и отправку фото на телефоне.</li><li>Откройте гайд. Оцените, можете ли объяснить первый месяц новому человеку без автора продукта.</li></ol></section><section class="section"><h2>Основания и полный охват</h2><div class="inline-links"><a href="Разбор и спецификация.html">Разбор системы Додо и карта 26 модулей</a><a href="Все элементы.html">Поиск по каждому элементу текущих шаблонов</a><a href="Проверка/Результат.html">Фактически выполненная проверка</a></div></section><div class="callout warn"><strong>Границы пакета.</strong> Это три работающих в браузере макета, а не три развёрнутые версии сервиса. Сохранение учебных действий локальное. Настоящие вход, Excel, Dodo IS, банковские выплаты и расчёт по праву страны здесь не исполняются. Макеты русскоязычные. Изменение forma и перенос выбранного варианта в Django не выполнены.</div>'''
    body = re.sub(r'<div class="callout"><strong>Моя рекомендация.*?</div>', '<div class="callout"><strong>Выбран онбординг из C «Рабочая тетрадь».</strong> В C добавлены несколько филиалов, команда списком и переиспользуемый помощник. Главная показывает следующий шаг работы. Меню настроек сохранено; A и B остаются вариантами для сравнения.</div>', body, count=1, flags=re.S)
    return body


def kit_body(k):
    body = f'''<section class="hero"><p class="date">Комплект {k['id']} / MAXIMUS / {h(k['metaphor'])}</p><h1>{h(k['name'])}</h1><p class="lead">{h(k['short'])}</p><p>{h(k['audience'])}</p><div class="inline-links"><a href="Платформа.html">Открыть платформу</a><a href="Гайд онбординга.html">Открыть гайд</a><a href="../Разбор и спецификация.html">Общая спецификация</a></div></section><section class="section"><h2>Как организована работа</h2><div class="cols"><section class="panel"><h3>Первый вход</h3><p>{h(k['onboarding'])}</p><p>{h(k['guide'])}</p></section><section class="panel"><h3>Ежедневная работа</h3><p>{h(k['daily'])}</p><p>Управляющий видит «Сегодня», часы, расходы и документы своей точки. Бухгалтер — первичку, ведомость и проверки. Директор подтверждает документы второй рукой.</p></section></div></section><section class="section"><h2>Композиция и визуальный ритм</h2><p>{h(k['layout'])}</p><p>Один общий Golos Text, табличные цифры, синий акцент действия, словесные статусы. Отличие — в иерархии, плотности и порядке решений. Никакого произвольного перекрашивания доменных смыслов.</p><div class="swatches">'''
    for label, value in [('Акцент', '#1F4E9C'), ('Текст', '#1B2028'), ('Фон', '#F7F9FB'), ('Поверхность', '#FFFFFF'), ('Вторичный', '#536071'), ('Линия', '#DCE1E7')]:
        body += f'<div class="swatch"><i style="background:{value}"></i><span>{label}<br>{value}</span></div>'
    body += f'''</div></section><section class="section"><h2>Что этот подход выигрывает и чем платит</h2><div class="cols"><section class="panel"><h3>Сильная сторона</h3><p>{h(k['strength'])}</p></section><section class="panel"><h3>Компромисс</h3><p>{h(k['tradeoff'])}</p></section></div></section><section class="section"><h2>Сквозные сценарии для просмотра</h2><div class="steps">'''
    flows = [
        ('Новый партнёр', 'Вход → Настройка партнёра: сведения, точки, сотрудники, календарь, источник, контроль → главная рабочего месяца.', 'setup'),
        ('Обычный день управляющего', 'Сегодня → Добавить расход → ошибка пустой формы → корректная сумма/описание → расход в списке. Далее часы команды → подтверждение сохранения.', 'home'),
        ('Первичка и вторая рука', 'Документы → разнести: выбрать статью и точку → передать на проверку → другой участник подтверждает сумму → документ включён в P&L.', 'documents'),
        ('Первая зарплата', 'Табель → учебный импорт с предпросмотром → неизвестная строка отдельно → расчёт → ведомость → состав суммы → сверка со своей таблицей.', 'payroll'),
        ('Закрытие и исправление', 'Закрытие → каждое препятствие ведёт к форме исправления → все проверки завершены → подтверждение → чтение закрытого месяца → открытие с причиной.', 'closing'),
        ('Результат партнёра', 'P&L → выручка и операционный результат → статья → источник; переключение месяца и точки сохраняется на соседних экранах → экспорт.', 'pnl'),
        ('Администратор платформы', 'Выбрать роль в полосе просмотра → пространства → карточка → люди/доступы → предпросмотр. Финансовые данные по одному праву платформы не открываются.', 'platform'),
    ]
    for title, desc, route in flows:
        body += f'<section class="step"><div><h3>{title}</h3><p>{desc}</p><a class="jump" href="Платформа.html#{route}">Посмотреть сценарий</a></div></section>'
    body += '''</div></section><section class="section"><h2>Что одинаково во всех комплектах</h2><ul><li>Права, даты условий, независимая проверка документов и защита закрытого периода.</li><li>Один выбранный рабочий месяц и точка; закрытие относится ко всему партнёру.</li><li>Различие сотрудника, учётной записи, приглашения и административного назначения.</li><li>Мобильный управляющий не видит зарплатных сумм и чужих точек.</li><li>Понятные ошибки с исправлением, доступ с клавиатуры, светлая/тёмная тема.</li></ul></section><section class="section"><h2>Все поверхности</h2><div class="tablewrap"><table><thead><tr><th>Модуль исходного эталона</th><th>Новая поверхность</th><th>Что проработано</th></tr></thead><tbody>'''
    for title, route, desc in COVERAGE:
        body += f'<tr><td>{h(title)}</td><td><a href="Платформа.html#{route}">{h(route)}</a></td><td>{h(desc)}</td></tr>'
    return body + '</tbody></table></div></section>'


def guide_body(k):
    nav_data = 'Данные месяца' if k['id'] == 'A' else 'Документы и деньги' if k['id'] == 'B' else 'Первичные данные'
    body = f'''<section class="hero"><p class="date">Гайд к варианту {k['id']} «{h(k['name'])}» / 03.12.2026</p><h1>Первый месяц в MAXIMUS</h1><p class="lead">От первого входа до закрытого месяца. Затем — короткий порядок ежедневной работы.</p><p>MAXIMUS собирает часы, документы и расходы партнёра. Бухгалтер проверяет первичные данные и зарплату; партнёр получает сопоставимый результат по точкам.</p><div class="inline-links"><a href="Платформа.html">Открыть учебный кабинет</a><a href="#manager">Гайд управляющего</a><a href="#daily">Каждый день</a><a href="#help">Если что-то не получается</a><a href="#checklist">Чек-лист запуска</a></div><div class="callout"><strong>Как работает этот вариант.</strong> {h(k['guide'])}</div><p class="small muted">Это руководство к интерактивному макету. Названия и переходы сверены с этим комплектом; интерфейс развёрнутого продукта пока другой. Учебные суммы не заменяют реальный расчёт зарплат.</p></section><section class="section"><h2>Кто что делает</h2><div class="tablewrap"><table><thead><tr><th>Кто</th><th>Работа</th><th>Что считается завершением</th></tr></thead><tbody><tr><td>Бухгалтер</td><td>Собирает данные, разбирает документы, считает и проверяет ведомость</td><td>Обязательные проверки месяца завершены, расчёт сохранён</td></tr><tr><td>Управляющий точки</td><td>Часы команды, наличные расходы, фото документов</td><td>Часы точки подтверждены, расход виден в списке, документ принят в очередь</td></tr><tr><td>Операционный директор</td><td>Проверяет документы второй рукой, решает спорные вопросы</td><td>Подтверждено независимо от автора разнесения</td></tr><tr><td>Администратор партнёра</td><td>Настройка и доступы внутри своего пространства</td><td>Назначены правильные роль, область и срок</td></tr><tr><td>Администратор платформы</td><td>Пространства и учётки платформы</td><td>Партнёр и первый администратор заведены; вход и настройка видны отдельными этапами</td></tr></tbody></table></div></section><section class="section"><h2>Маршрут бухгалтера</h2><div class="steps">'''
    steps = [
        ('Войдите и проверьте контекст', 'Вход определяет партнёра, роль и область данных. Один человек в этом продукте имеет один уровень доступа.', 'Вход → Мой профиль', 'Виден правильный партнёр и роль. В шапке выбран нужный рабочий месяц.', 'Имя сотрудника в кадровом справочнике не даёт вход в систему. Если партнёр не тот, остановитесь и уточните доступ у администратора.', 'account', 'Открыть профиль'),
        ('Настройте партнёра', 'Настройка нужна один раз перед первым месяцем. Система последовательно просит только ближайшую информацию.', 'Настройки → Настройка партнёра', 'Сохранены шесть шагов: сведения, точки, люди, календарь, источник, контроль.', 'Можно продолжить позже. Dodo IS не требуется для старта с таблицей; не переносите нормы другой страны автоматически.', 'setup', 'Пройти настройку'),
        ('Загрузите или внесите часы', 'Часы и действующая ставка объясняют начисление. Источник числа остаётся виден.', nav_data + ' → Табель → Импорт таблицы', 'Проверен предпросмотр; известные строки записаны; неизвестные разобраны; часы точек подтверждены.', 'Изменение часов не подтверждает табель точки. Новая правка снимает подтверждение и требует пересчёта. В учебном импорте Alex Demo остаётся не записанным.', 'timesheet', 'Открыть табель'),
        ('Разберите документы', 'Превратите фото в проверенный расход по правильной точке и статье.', nav_data + ' → Документы → Разобрать', 'Выбраны статья и точка; документ передан другому проверяющему; после подтверждения он включён в отчёт.', 'Разнёс и подтвердил — разные участники. В макете выберите директора в полосе просмотра; в рабочем продукте проверяющий входит под собственной учёткой.', 'documents', 'Открыть документы'),
        ('Сопоставьте банковскую выписку', 'Свяжите движение денег с тем документом, который оплачен.', nav_data + ' → Банк', 'Платёж имеет подтверждённую связь; непонятные операции не скрыты.', 'Оплачено не равно разнесено или подтверждено. Перевод между своими счетами не становится расходом P&L.', 'bank', 'Открыть выписку'),
        ('Рассчитайте и сверьте зарплату', 'Ведомость даёт итог, а раскрытие суммы — часы, ставку, премии и источник. В первом месяце сравните с Excel.', 'Зарплата → Ведомость → сумма сотрудника → Сверка с таблицей', 'Расчёт сохранён; существенные разницы объяснены. Учебная формула: часы × ставка + премия.', 'Проверяйте одинаковый месяц и срез. Учебный расчёт упрощён и не содержит налогов; реальные правила страны остаются в продукте.', 'payroll', 'Открыть ведомость'),
        ('Закройте месяц', 'Закрытие защищает собранный результат от незаметной правки.', 'Зарплата → Закрытие месяца', 'Завершены проверки часов всех точек, документов, банка и расчёта. Подтверждено закрытие.', '«Исправить» ведёт в нужную форму. Закрытие охватывает весь партнёр, даже если выбрана одна точка. Повторное открытие требует причины.', 'closing', 'Проверить готовность'),
        ('Проверьте результат и сохраните формы', 'Посмотрите выручку и операционный результат; проверьте первичку у статьи; выгрузите нужный состав данных.', ('Результат' if k['id']=='A' else 'Результат месяца' if k['id']=='B' else 'Отчёты') + ' → Прибыль и убытки → Экспорт и печать', 'Месяц и точки выбраны верно. Файл имеет понятные формат, дату и статус периода.', 'Предварительный отчёт может измениться. Скачивание ведомости не означает банковскую выплату. Настоящий банковский формат в макете не формируется.', 'pnl', 'Открыть результат'),
    ]
    for title, why, where, done, problem, route, action in steps:
        body += f'<article class="step"><div><h3>{title}</h3><p>{why}</p><dl><dt>Где</dt><dd>{h(where)}</dd><dt>Готово когда</dt><dd>{h(done)}</dd><dt>Если сложно</dt><dd>{h(problem)}</dd></dl><a class="jump" href="Платформа.html#{route}">{action}</a></div></article>'
    body += '''</div></section><section class="section" id="manager"><h2>Управляющему точки: три коротких действия</h2><p>В макете выберите «Управляющий точки» в верхней полосе просмотра. В рабочем продукте роль назначает администратор; переключателя полномочий у сотрудника нет.</p><div class="steps">'''
    for title, why, where, done, problem, route in [
        ('Проверьте часы команды', 'На телефоне часы показаны карточками, без широкой бухгалтерской таблицы.', 'Сегодня → Проверить часы', 'После изменения числа появляется «Сохранено». В конце месяца подтверждены часы точки.', 'Если число не принято, ошибка объясняет диапазон. Суммы зарплат управляющему не отображаются.', 'timesheet'),
        ('Внесите наличный расход', 'Нужно три поля: сумма, дата и описание. Фото чека можно приложить сразу.', 'Сегодня → Добавить расход', 'Расход появился в списке с отметкой «Ждёт бухгалтера».', 'Введите 1 250,50 или 1250.50. Без чека можно сохранить. Накладную без оплаты передавайте документом.', 'expense'),
        ('Передайте фото документа', 'Не нужно самому выбирать финансовую статью и рассчитывать НДС.', 'Сегодня → Передать документ', 'В рабочем продукте показаны имя файла, время и статус. В макете появляется учебное подтверждение без отправки.', 'Если фото не загрузилось, повторите передачу; не создавайте наличный расход только для загрузки накладной.', 'documents')]:
        body += f'<article class="step"><div><h3>{title}</h3><p>{why}</p><dl><dt>Где</dt><dd>{where}</dd><dt>Готово когда</dt><dd>{done}</dd><dt>Если сложно</dt><dd>{problem}</dd></dl><a class="jump" href="Платформа.html#{route}">Посмотреть действие</a></div></article>'
    body += '''</div></section><section class="section" id="daily"><h2>После первого месяца: обычный ритм</h2><div class="cols"><section class="panel"><h3>В течение дня</h3><ul><li>Управляющий проверяет часы и передаёт первичку.</li><li>Бухгалтер разбирает документы и сопоставляет платежи.</li><li>Директор проверяет документы второй рукой.</li><li>Поиск и фильтры помогают найти запись; очистка фильтра возвращает весь список.</li></ul></section><section class="panel"><h3>В конце месяца</h3><ul><li>Подтвердить часы всех точек.</li><li>Разобрать документы и несопоставленные платежи.</li><li>Рассчитать зарплату и объяснить расхождения.</li><li>Открыть контрольный лист, исправить препятствия, закрыть.</li><li>Проверить P&L и выгрузить нужные формы.</li></ul></section></div></section><section class="section" id="help"><h2>Если не получается</h2><div class="tablewrap"><table><thead><tr><th>Ситуация</th><th>Что сделать</th><th>Чего ожидать</th></tr></thead><tbody><tr><td>Нужного экрана нет</td><td>Откройте профиль, проверьте роль и область. Обратитесь к администратору, если доступ назначен неверно.</td><td>В меню только ваши рабочие разделы</td></tr><tr><td>Пустая таблица</td><td>Проверьте рабочий месяц и точку. Очистите поиск.</td><td>Отсутствие данных и отсутствие результата фильтра объясняются по-разному</td></tr><tr><td>Сумма отличается от Excel</td><td>Откройте сумму, затем часы, ставку и дату условий. Проверьте одинаковый месяц.</td><td>Разница объясняется первичными числами</td></tr><tr><td>Документ не вошёл в отчёт</td><td>Посмотрите статус: разнесение и подтверждение независимым человеком — отдельные этапы.</td><td>После подтверждения появляется в P&L</td></tr><tr><td>Нельзя закрыть месяц</td><td>На странице закрытия нажмите «Исправить» у каждой обязательной проверки.</td><td>Кнопка закрытия станет доступна после завершения проверок</td></tr><tr><td>Нужно исправить закрытый месяц</td><td>Откройте заново с причиной либо используйте предусмотренную продуктом поправку. Не редактируйте тихо сохранённый итог.</td><td>Старое состояние и причина остаются в истории</td></tr><tr><td>Нет Dodo IS</td><td>Начните с таблицы или ручного ввода. Подключение — отдельная работа.</td><td>Настройка первого месяца не блокируется отсутствием коннектора</td></tr></tbody></table></div></section><section class="section"><h2>Пять терминов, которые пригодятся</h2><ul><li><strong>Рабочий месяц</strong> — период, данные которого вы сейчас собираете. Это не обязательно сегодняшний календарный месяц.</li><li><strong>Документ</strong> — накладная или чек с содержанием расхода. <strong>Платёж</strong> — факт движения денег. Они связаны, но не заменяют друг друга.</li><li><strong>К выплате</strong> — сумма сотрудникам. <strong>Расходы на персонал</strong> могут включать другие составляющие, например налоги.</li><li><strong>P&L</strong> — отчёт о прибылях и убытках. Он отвечает, из чего получился результат, а не сколько денег осталось в кассе.</li><li><strong>Регистр учёта</strong> — способ разделить управленческие данные. Его видимость задаётся доступом, а не свободным переключением роли.</li></ul></section><section class="section" id="checklist"><h2>Чек-лист запуска</h2><p class="muted">Отметки ниже помогают пройти упражнение. Они не заменяют реальные проверки данных в продукте.</p><ul class="checklist">'''
    checks = ['Проверены партнёр, роль и первый месяц', 'Настроены точки, сотрудники, условия и календарь', 'Известен основной источник часов', 'Добавлен учебный расход и проверена ошибка пустой формы', 'Документ разнесён и подтверждён другим участником', 'Платёж сопоставлен с документом', 'Часы всех точек подтверждены', 'Ведомость рассчитана, состав суммы открыт', 'Расхождение с таблицей объяснено', 'Месяц закрыт, результат и экспорт проверены']
    for i, text in enumerate(checks):
        body += f'<li><label><input type="checkbox" data-check="{i}"><span>{text}</span></label></li>'
    body += '''</ul><button type="button" class="no-print" onclick="window.print()">Печатать гайд</button></section><section class="panel section"><h2>Короткое упражнение для нового человека</h2><ol><li>Добавьте расход 1 250 RSD: «Хозяйственные материалы».</li><li>Найдите его в списке и назовите статус.</li><li>У Petar Petrović измените часы на 168; подтвердите часы точки с объяснением.</li><li>Рассчитайте ведомость и откройте его сумму.</li><li>Перейдите к закрытию и найдите оставшиеся препятствия.</li></ol><p>Задача выполнена, если человек проходит её без подсказок автора продукта. Время и ошибки стоит измерить на реальных пользователях; этот пакет не выдаёт проектную оценку за такое исследование.</p></section>'''
    shot = DEST / 'Проверка' / f'{k["id"]}-desktop.png'
    if k['id'] == 'C' and (WORKBOOK_EVIDENCE / 'home-fresh.png').exists():
        shot = WORKBOOK_EVIDENCE / 'home-fresh.png'
    if shot.exists():
        image_data = base64.b64encode(shot.read_bytes()).decode()
        anatomy = f'''<section class="section"><h2>Как читать рабочий экран</h2><img class="intro-image" src="data:image/png;base64,{image_data}" alt="Фактический стартовый экран варианта {k['id']} {h(k['name'])}"><ol><li><strong>Слева — рабочие области.</strong> Постоянное меню не меняет права пользователя.</li><li><strong>Сверху рабочего пространства — месяц и точка.</strong> Они сохраняются при переходах.</li><li><strong>В центре — текущая работа.</strong> {h(k['daily'])}</li><li><strong>Внизу левой панели — помощь и профиль.</strong> Здесь можно проверить партнёра и свою роль.</li><li><strong>Тонкая полоса над приложением — только просмотр макета.</strong> Выбор роли и сброс учебных данных не являются функциями рабочего кабинета.</li></ol></section>'''
        body = body.replace('<section class="section"><h2>Кто что делает</h2>', anatomy+'<section class="section"><h2>Кто что делает</h2>')
    return body


def report_body(items, files, meta):
    ds_files = list((ROOT / 'Дизайн-система MAXIMUS').glob('*.html'))
    body = f'''<section class="hero"><p class="date">Разбор и спецификация / 03.12.2026</p><h1>Понятность начинается с порядка работы</h1><p class="lead">У Додо уже есть общий визуальный язык. Переработка MAXIMUS должна связать его элементы в понятные сценарии: кто действует, с какими данными, что делать сейчас и как увидеть результат.</p><div class="numbers"><div><strong>{len(ds_files)}</strong><small>HTML-страниц эталона MAXIMUS</small></div><div><strong>{len(files)}</strong><small>серверных HTML-шаблонов просмотрено сканером</small></div><div><strong>{len(items)}</strong><small>интерактивных элементов в реестре</small></div><div><strong>3</strong><small>разные организации работы</small></div></div></section><section class="section"><h2>Что изучено и на что можно опереться</h2><p>Прочитаны архитектура, карта продукта, решения и журналы основных блоков; проверены текущая навигация, каркас, настройка партнёра, формы и руководство. Все HTML-страницы эталона включены в инвентарь, их состав сопоставлен с картой модулей. Исходные шаблоны просканированы по каждому интерактивному элементу. Отдельно изучены текущее ядро и решения forma, вход DECIMUS и RoyRail Swarm Brain.</p><div class="callout warn">Разбор существующего продукта основан на файлах checkout {h(meta['maximus'][:12])}. Исторический обзор 12.11 используется как контекст, а не как доказательство сегодняшних дефектов. Полный проход всех текущих экранов развёрнутого сервиса под реальными ролями не выполнялся. Визуальные и функциональные проверки относятся к подготовленным макетам; точный результат — в файле проверки.</div><div class="tablewrap"><table><thead><tr><th>Слой</th><th>Сейчас</th><th>Что делаем</th></tr></thead><tbody><tr><td>Бренд Додо</td><td>Фиолетовый, оранжевый и фирменные материалы — справочный слой.</td><td>Не переносим рекламную палитру в финансовые таблицы. Сохраняем связь по знакам и тону.</td></tr><tr><td>Общий язык forma/dodo</td><td>Golos Text, синий акцент #1F4E9C, светлая/тёмная темы, панели и компоненты.</td><td>Сохраняем узнаваемость. Изменения общего языка в будущем вносятся в канон, затем доставляются потребителям.</td></tr><tr><td>Слой MAXIMUS</td><td>Состояния месяца, регистры, происхождение чисел.</td><td>Смысл не перекрашивается от варианта к варианту. Статус всегда назван словами.</td></tr><tr><td>Эталон экранов</td><td>26 страниц в проекте, текущие решения и задачи имеют приоритет перед старым рисунком.</td><td>Охватываем все модули, но по-новому группируем ежедневную работу. Старый эталон не объявляем автоматически заменённым.</td></tr></tbody></table></div></section><section class="section"><h2>Что сохраняем из текущих проектов</h2><ul><li><strong>Swarm Brain:</strong> понятный контекст и левая панель, короткие подписи, подробности действия рядом с объектом. Не переносим его предметную модель задач в бухгалтерский учёт.</li><li><strong>DECIMUS:</strong> отдельная поверхность входа, одинаковый общий каркас, отсутствие рабочего меню до авторизации.</li><li><strong>MAXIMUS:</strong> сохранение табеля по ячейке, версии условий с датами, след суммы, предпросмотр до записи, вторая рука, защита закрытого месяца.</li><li><strong>Общий канон:</strong> формы и справочники не должны требовать изучения технических кодов. Копии dodo-ds.css и domain.css в продукте не правятся.</li></ul></section><section class="section"><h2>Конкретные выводы по текущим источникам</h2>'''
    for i, (title, finding, evidence, decision) in enumerate(FINDINGS, 1):
        body += f'<article class="finding"><span class="severity">UX-{i:02} · проектное решение</span><h3>{title}</h3><p>{finding}</p><p><strong>В новых вариантах:</strong> {decision}</p><p class="evidence">Основание: {h(evidence)}</p></article>'
    body += '''</section><section class="section"><h2>Общий контракт каждого экрана</h2><div class="rule-grid"><section class="panel"><h3>Контекст</h3><p>Партнёр, роль, месяц и точка понятны без расшифровки кодов. Выбранный срез сохраняется. Область массового действия видна отдельно.</p></section><section class="panel"><h3>Действие</h3><p>Одно главное действие. Подпись объясняет результат. До записи — проверка и влияние; после — понятный итог и следующий переход.</p></section><section class="panel"><h3>Восстановление</h3><p>Пустота, фильтр, отказ, ошибка и закрытый месяц различаются. Ошибка сохраняет ввод и ведёт к исправлению. Причина блокировки видна рядом.</p></section></div></section><section class="section"><h2>Спецификация деталей</h2><div class="tablewrap"><table><thead><tr><th>Элемент</th><th>Обязательное поведение</th><th>Состояния / важный отказ</th></tr></thead><tbody>'''
    details = [
        ('Кнопка', 'Глагол + объект, одно главное действие, type явно. Во время операции повтор недоступен. После — совпадающее по смыслу подтверждение.', 'Обычная, hover, focus, занято, недоступна с причиной, успех, ошибка. Опасное действие требует контекста и причины.'),
        ('Поле', 'Постоянная видимая подпись, единица, обязательность и помощь до фокуса. Не полагаться на placeholder.', 'Пусто, заполнено, фокус, ошибка рядом с полем, read-only, disabled с причиной. Ввод не теряется при отказе.'),
        ('Сумма и часы', 'Табличные цифры, выравнивание вправо, локаль, единица. Отрицательное значение не означает автоматически ошибку.', '0 — нулевой результат; — — нет данных. Десятичные RU/EN/SR. Не прятать валюту в подсказке.'),
        ('Выбор точки', 'На 3 точках достаточно обычного списка; на 10–50 — поиск и группировка по городам. Управляющему одну точку подставляет доступ.', 'Все доступные / выбрана / поиск пуст / недоступно по роли. Месяц при смене точки сохраняется.'),
        ('Таблица', 'Липкий заголовок и итог; числа справа; имя и итог читаются. Прокрутка внутри обозначенной рамки, не всей страницы.', 'Данные, нет данных, нет результатов фильтра, загрузка, ошибка. На телефоне ежедневные операции карточками.'),
        ('Диалог / предпросмотр', 'Заголовок, объект, последствия, явная отмена. Сначала дата/область и было → станет. Фокус внутри, Esc, возврат к вызвавшему элементу.', 'Подтвердить / отменить / отказ записи без потери ввода. Причина обязательна для повторного открытия месяца и изменения доступа.'),
        ('Импорт', 'Файл → предпросмотр → что изменится → подтвердить → отчёт. Ошибки строк отдельно, неизвестные не создаются молча.', 'Ожидание, файл выбран, чтение, предпросмотр, запись, записано частично, ошибка, повторный файл. Реальный парсер в макете не реализован.'),
        ('Документ', 'Оригинал рядом с полями. Нет предвыбранной статьи; точка и период учёта названы. Разнёс и подтвердил — разные участники.', 'Новое фото / разнести / независимая проверка / возвращён / подтверждён / не наш документ. В макете представлены ключевые переходы.'),
        ('Сохранение табеля', 'Ячейка сохраняется отдельно. Статус виден рядом, ошибка сохраняет введённое. Новая правка снимает проверенность и актуальность расчёта.', 'Изменено / сохраняется / сохранено / не сохранено / конфликт версии. Сетевая конкуренция требует сервера и в макете не симулируется.'),
        ('Закрытие', 'Считается по всему месяцу. Каждая блокировка ведёт к форме. Контекст точки не уменьшает область действия.', 'Не готов / готов / подтверждение / закрыт / открыть с причиной. Повтор не создаёт нового утверждения.'),
        ('Доступы', 'Личность, членство, роль, область, срок и причина различаются. Один уровень у человека. Смена роли в полосе макета — средство просмотра.', 'Нет учётки / есть учётка / доступ назначен / приглашение ожидает / первый вход / отозван. Серверные проверки обязательны при реализации.'),
        ('Помощь и онбординг', 'До входа доступно объяснение; после входа — контекстный гайд. У шага: зачем, где, готово когда, типовая ошибка.', 'Первый вход / продолжить / завершено / вернуться позже. Завершение в продукте — по данным, не произвольной галочке.'),
        ('Экспорт / печать', 'Месяц, точки, статус и формат до скачивания. Шапки таблицы повторяются, строка и подпись не режутся.', 'Готовится / скачано / ошибка / устаревший расчёт. Не изображать скачивание как перевод денег.'),
        ('Тема / локализация', 'Две семантические темы, одинаковый смысл цветов. RU, EN и sr-Latn. Длинные подписи переносятся, не исчезают.', 'Тема сохраняется. В макетах реализован русский; полноценный перевод и проверка длинных EN/SR строк — часть внедрения.'),
    ]
    for row in details:
        body += '<tr>' + ''.join(f'<td>{h(x)}</td>' for x in row) + '</tr>'
    body += '''</tbody></table></div></section><section class="section"><h2>Масштаб и адаптивность</h2><ul><li>375–430 px: управляющий работает карточками; нижняя навигация до четырёх основных действий, цели нажатия от 44 px.</li><li>768 px: панель уступает место мобильной навигации, формы в один столбец. Сложные финансовые таблицы прокручиваются в обозначенной области.</li><li>1280–1920 px: постоянная левая панель, форма и контекст/оригинал рядом. Плотность повышается только у рабочих реестров C.</li><li>10–50 точек: фильтр с поиском и городами, а не кнопка на каждую точку. В макете представлены три точки; масштабный поиск — правило реализации.</li><li>Нет внешних шрифтов и иконок. В макеты встроены файлы Golos Text и исходный знак MAXIMUS из текущего продукта.</li></ul></section><section class="section"><h2>Доступность: проверяемые требования</h2><p>Обычный текст — контраст не ниже 4,5:1; видимый фокус и работа с клавиатуры; цвет дополнен словами; ошибки называют поле и исправление; статус сохранения объявляется без принудительного перевода фокуса. Минимум WCAG 2.2 AA для цели — 24×24 CSS px с оговорёнными исключениями; для основных мобильных действий здесь выбран более удобный проектный минимум 44 px по высоте.</p><ul class="sources"><li><a href="https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html">W3C: контраст текста, 1.4.3</a></li><li><a href="https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html">W3C: размер цели, 2.5.8</a></li><li><a href="https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html">W3C: идентификация ошибки, 3.3.1</a></li><li><a href="https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html">W3C: сообщения состояния, 4.1.3</a></li></ul><p class="small muted">Это требования к разработке и ограниченная проверка макетов, а не сертификат соответствия WCAG. Пользовательское исследование со скринридерами не выполнялось.</p></section><section class="section"><h2>Охват исходного эталона</h2><div class="tablewrap coverage"><table><thead><tr><th>Модуль / поверхность</th><th>Новый экран</th><th>Что учтено</th></tr></thead><tbody>'''
    for title, route, desc in COVERAGE:
        body += f'<tr><td>{h(title)}</td><td><a href="A — По шагам/Платформа.html#{route}">{h(route)}</a></td><td>{h(desc)}</td></tr>'
    body += '''</tbody></table></div></section><section class="section"><h2>Где пакет заканчивается и начинается внедрение</h2><p>Полностью подготовлены три автономных комплекта для просмотра: интерфейс, основные переходы, подробные состояния, реестр элементов и онбординг. Подготовка вариантов не выбирает за владельца новый рабочий канон.</p><ol><li>Выбрать один способ организации работы или назвать конкретное сочетание его частей.</li><li>Внести утверждённые общие компоненты в forma, продуктовые изменения — в слой MAXIMUS; не редактировать поставляемые копии.</li><li>Перенести выбранные шаблоны на существующие Django/htmx и права, подключив реальные состояния и обработчики.</li><li>Проверить на изолированном удалённом стенде изменённые сквозные сценарии, ближайшие отказы, RU/EN/SR, клавиатуру и телефон.</li><li>Переснять гайд по фактическому продукту, затем согласовать развёртывание отдельно.</li></ol><p>Эти этапы не выдаются за выполненную часть исследования. Новые механики учёта, тарифы, автоматические решения за бухгалтера и новые способы доступа в рамках дизайна не добавляются.</p></section><section class="section"><h2>Ревизии и границы доказательств</h2><ul class="sources">'''
    for name, rev in meta.items():
        body += f'<li>{h(name)}: <code>{h(rev)}</code></li>'
    body += '''</ul><p class="small muted">Реестр элементов построен по исходным шаблонам, а не по снимкам каждого runtime-состояния. Для динамических подписей это отмечено явно. Выводы не основаны на секретах, рабочих документах партнёров или персональных данных; в макетах только учебные данные.</p></section><section class="section"><h2>Расхождение в описании роли управляющего</h2><p>Файл фактов экранного эталона говорит, что управляющий не видит сумм расчёта. При этом текущая ROLE_SHAPES.manager в src/core/roles.py включает payroll.view, а SEES_SUMS учитывает это право. Живые назначения партнёра могут отличаться от формы. Пакет показывает сокращённый профиль управляющего для первички; это вариант интерфейса, не изменение серверных прав. При переносе видимость нужно брать из реального Principal и разрешений, не из названия роли. Подтверждение этой развилки по фактическим назначениям требуется до изменения финансового доступа.</p><p>Администратор партнёра и администратор платформы представлены раздельно. Управление доступами и формулами в макетах финансовой роли не выдаётся автоматически.</p></section><section class="section"><h2>Инвентарь всех страниц исходного эталона</h2><p class="small muted">Ниже заголовки извлечены из каждого файла; это позволяет проверить охват и найти исходный раздел без повторного ручного списка.</p>'''
    for entry in design_inventory():
        headings = '; '.join(entry['headings'][:18]) or 'Заголовки формируются скриптом'
        body += f'<details><summary>{h(entry["file"])}<small>{entry["controls"]} элементов в HTML</small></summary><p class="small">{h(headings)}</p></details>'
    body += '</section>'
    return body


def inventory_body(items, files):
    counts = Counter(x['module'] for x in items)
    body = f'''<section class="hero"><p class="date">Поэлементный реестр / исходный MAXIMUS / 03.12.2026</p><h1>Все органы управления — в одном реестре</h1><p class="lead">{len(items)} элементов из {len(files)} серверных HTML-шаблонов. Для каждого указаны исходный файл, строка, подпись и требование к новому поведению.</p><p>Учтены ссылки, кнопки, видимые поля, списки, текстовые области, раскрытия и формы. Скрытые технические поля исключены. Повторяемый компонент считается в месте определения; циклы и варианты ролей не разворачиваются в тысячи одинаковых строк.</p><div class="callout warn">Это точный реестр элементов исходных шаблонов с проектными требованиями, а не утверждение, что каждая runtime-ветка проверена глазами. У динамических подписей стоит отметка. Установленная функциональность и доступность нового интерфейса подтверждаются отдельно при переносе.</div></section><div class="sticky-tools no-print"><div class="controls"><label class="sr-only" for="q">Поиск по элементам</label><input id="q" type="search" placeholder="Кнопка, поле, подпись, файл или номер элемента"><label for="module">Область</label><select id="module"><option value="">Все области</option>'''
    for name, n in sorted(counts.items()):
        body += f'<option value="{h(name)}">{h(name)} ({n})</option>'
    body += f'''</select></div><p id="count" class="count" role="status">Показано {len(items)} из {len(items)}</p></div><div class="tablewrap"><table class="inventory"><thead><tr><th>Элемент</th><th>Источник</th><th>Тип и подпись</th><th>Решение для нового интерфейса</th></tr></thead><tbody id="inventory-rows">'''
    for item in items:
        terms = ' '.join([item['key'],item['file'],item['label'],item['tag'],item['type'],item['name'],item['module'],item['requirement']]).lower()
        dynamic = '<small class="muted">Динамическая подпись; runtime не развёрнут</small>' if item['dynamic'] else ''
        name = '<small>name: '+h(item['name'])+'</small>' if item['name'] else ''
        body += f'<tr data-module="{h(item["module"])}" data-search="{h(terms)}"><td><strong>{item["key"]}</strong><br>{h(item["module"])}</td><td><code>{h(item["file"])}:{item["line"]}</code></td><td><span class="badge">{h(item["tag"])} {h(item["type"])}</span><p style="margin:8px 0">{h(item["label"])}</p>{dynamic}{name}</td><td>{h(item["requirement"])}</td></tr>'
    body += '</tbody></table></div><section class="section"><h2>Шаблоны без прямых органов управления</h2><p class="muted small">Они также прочитаны сканером: в них могут подключаться общие компоненты, содержаться отчётные данные или печатная форма.</p><details><summary>Открыть список</summary><ul class="sources">'
    body += ''.join(f'<li><code>{h(f["file"])}</code></li>' for f in files if not f['elements'])
    return body + '</ul></details></section>'


INVENTORY_SCRIPT = '''<script>const rows=[...document.querySelectorAll('#inventory-rows tr')];function filter(){const q=document.querySelector('#q').value.toLowerCase(),m=document.querySelector('#module').value;let n=0;for(const r of rows){r.hidden=!(r.dataset.search.includes(q)&&(!m||r.dataset.module===m));if(!r.hidden)n++}document.querySelector('#count').textContent='Показано '+n+' из '+rows.length}document.querySelector('#q').addEventListener('input',filter);document.querySelector('#module').addEventListener('change',filter);</script>'''
GUIDE_SCRIPT = '''<script>const key='maximus-guide-'+location.pathname;let checked=[];try{checked=JSON.parse(localStorage.getItem(key))||[]}catch{}document.querySelectorAll('[data-check]').forEach(x=>{x.checked=checked.includes(x.dataset.check);x.addEventListener('change',()=>{try{localStorage.setItem(key,JSON.stringify([...document.querySelectorAll('[data-check]:checked')].map(c=>c.dataset.check)))}catch{}})});</script>'''


def main():
    global FONTS
    FONTS = font_css()
    DEST.mkdir(exist_ok=True, parents=True)
    PROTOTYPES.mkdir(exist_ok=True, parents=True)
    (DEST / 'Проверка').mkdir(exist_ok=True)
    items, files = source_inventory()
    meta = {'maximus': revision(ROOT), 'forma': revision(FORMA), 'decimus': revision(Path.home()/'Documents/projects/decimus'), 'Swarm-brain': revision(Path.home()/'Documents/projects/Swarm-brain')}
    index = index_body(items, files)
    (DEST / 'index.html').write_text(document('Три варианта платформы', index))
    root_index = document('Три варианта платформы', index)
    root_index = re.sub(r'href="(?!https?:|#)([^"]+)"', lambda m:f'href="{h(DEST.name)}/{m[1]}"', root_index)
    (DOWNLOADS / 'MAXIMUS — три варианта.html').write_text(root_index)
    for kit in KITS:
        folder = DEST / kit['folder']
        folder.mkdir(exist_ok=True)
        (folder / 'Платформа.html').write_text(prototype(kit))
        standalone = prototype(kit).replace('href="../index.html"', 'href="../MAXIMUS — три варианта.html"')
        (PROTOTYPES / f'MAXIMUS — {kit["id"]} — {kit["name"]} — 03.12.2026.html').write_text(standalone)
        details = kit_body(kit)
        guide = guide_body(kit)
        if kit['id'] == 'C':
            details = workbook_terms(details)
            guide = workbook_terms(guide)
            guide = guide.replace('<section class="section"><h2>Кто что делает</h2>', '<section class="panel section"><h2>Филиалы, команда и помощник</h2><p>В шаге «Филиалы» добавляйте несколько филиалов, указывая название и город каждого. В шаге «Команда» добавляйте людей по одному или списком; у каждого выберите филиал, должность, ставку и дату условий. Списки сохраняются при возврате и перезагрузке.</p><p>Помощник доступен из боковой панели и по значку вопроса. Напишите, например, «как добавить людей» или «почему нельзя закрыть месяц»: он объяснит шаги и откроет доступный вам раздел.</p></section><section class="section"><h2>Кто что делает</h2>')
        (folder / 'Комплект.html').write_text(document(f'Комплект {kit["id"]} {kit["name"]}', details, depth=1))
        (folder / 'Гайд онбординга.html').write_text(document(f'Гайд {kit["id"]} {kit["name"]}', guide, depth=1, extra_script=GUIDE_SCRIPT))
    (DEST / 'Разбор и спецификация.html').write_text(document('Разбор и спецификация', report_body(items, files, meta)))
    (DEST / 'Все элементы.html').write_text(document('Все элементы', inventory_body(items, files), extra_script=INVENTORY_SCRIPT))
    (DEST / 'Реестр элементов.json').write_text(json.dumps(dict(metadata=meta,templates=files,elements=items),ensure_ascii=False,indent=2))
    (DEST / 'Инвентарь эталона.json').write_text(json.dumps(design_inventory(),ensure_ascii=False,indent=2))
    if not (DEST / 'Проверка/Результат.html').exists():
        (DEST / 'Проверка/Результат.html').write_text(document('Проверка', '<h1>Проверка ещё не выполнена</h1><p>Итоги будут записаны после фактического прогона Chrome for Testing.</p>', depth=1))
    (DEST / 'Прочитать.txt').write_text('Начать с index.html. Три папки — три разных комплекта. Каждый включает Платформа.html, Комплект.html и Гайд онбординга.html. Все материалы автономны, сервер и интернет не нужны. Это макеты, а не изменения рабочего сервиса.\n')
    manifest = {str(p.relative_to(DEST)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(DEST.rglob('*')) if p.is_file() and p.name!='manifest.json'}
    (DEST / 'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    archive = DOWNLOADS / 'MAXIMUS — три комплекта.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(DEST.rglob('*')):
            if p.is_file():
                z.write(p, str(Path(DEST.name) / p.relative_to(DEST)))
    print(json.dumps(dict(destination=str(DEST),templates=len(files),controls=len(items),modules=len(list((ROOT/'Дизайн-система MAXIMUS').glob('*.html'))),archive=str(archive),bytes=archive.stat().st_size),ensure_ascii=False))


if __name__ == '__main__':
    main()

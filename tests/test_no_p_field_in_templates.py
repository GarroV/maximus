"""Поле формы не оборачивается в <p>: блочные элементы внутри абзаца рвут разметку.

Включаемые компоненты (select, field) рисуют свои блоки; браузер закрывает <p>
раньше времени и даёт пустые разрывы между полями. Причина общая для всех
шаблонов, поэтому и проверка общая (#1022).
"""
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "web" / "templates"


def test_no_template_wraps_a_field_in_a_paragraph():
    offenders = [
        f"{path.relative_to(TEMPLATES)}:{number}"
        for path in TEMPLATES.rglob("*.html")
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if '<p class="field"' in line
    ]
    assert not offenders, f'<p class="field"> вместо <div class="field">: {offenders}'

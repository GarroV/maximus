"""Выгрузка табеля пишет текст ячеек так же, как остальные выгрузки (`safe_cell`)."""
from __future__ import annotations

import io
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from openpyxl import load_workbook

from timesheets.export import grid_workbook


def test_a_name_that_looks_like_a_formula_is_exported_as_text():
    column = SimpleNamespace(code="regular", title="Обычные")
    row = SimpleNamespace(
        employee='=HYPERLINK("http://x","y")', unit="@BG1",
        cells={"regular": Decimal("8")}, total=Decimal("8"), norm_hours=Decimal("176"),
    )
    table = SimpleNamespace(columns=[column], rows=[row])

    sheet = load_workbook(io.BytesIO(grid_workbook(table, date(2026, 6, 1)))).active

    assert sheet["A2"].value == "'=HYPERLINK(\"http://x\",\"y\")"
    assert sheet["B2"].value == "'@BG1"
    assert sheet["C2"].value == 8, "числа остаются числами"

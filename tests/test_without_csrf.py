"""`without_csrf` вырезает значение токена, и слово в нём не считается словом страницы."""
from conftest import without_csrf


def test_a_token_that_spells_a_unit_code_is_not_page_text():
    html = (
        '<form><input type="hidden" name="csrfmiddlewaretoken" value="xxBG1yyNS2zz">'
        "<p>Войти</p></form>"
    )

    text = without_csrf(html)

    assert "BG1" not in text and "NS2" not in text
    assert "Войти" in text, "вырезан не только токен"

"""Support mode must switch the actual RLS identity and retain operator authentication."""
from datetime import date, timedelta

import pytest

from conftest import body, login_as
from test_platform_admin_screens import platform_admin, spaces_restored  # noqa: F401
from test_platform_console import new_space

pytestmark = pytest.mark.usefixtures("web_env", "spaces_restored", "platform_admin")


def start(client):
    from core.models import User
    login_as(client, "admin")
    space = new_space(client)
    user = User.objects.get(username="console-test")
    return space, user, f"/platform/{space.pk}/open/"


def test_partner_mode_opens_product_writes_in_target_space_and_returns(client, platform_admin):  # noqa: F811
    from core.models import LegalEntity, PlatformEvent
    space, user, url = start(client)
    assert client.get(url).status_code == 405
    response = client.post(url, {"user_id": str(user.pk)})
    assert response.status_code == 302
    assert response.url == "/periods/"
    assert client.session["_auth_user_id"] == str(platform_admin.pk)
    response = client.get("/periods/")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert "Настройка партнёра" in body(response)
    assert "Вернуться в мастер-админку" in body(response)
    from web.principal import get_current_principal
    principal = get_current_principal(response.wsgi_request)
    assert principal.user_id == user.pk
    assert principal.tenant_id == space.pk
    assert client.get("/platform/").status_code == 403
    # Credential management cannot act on the impersonated member.
    assert client.post("/account/password/", {}).status_code == 302
    assert client.post("/directory/legal-entities/new/", {
        "title": "Partner mode organization", "tax_number": "123",
    }).status_code == 302
    assert LegalEntity.objects.get(title="Partner mode organization").tenant_id == space.pk
    # Metadata fixtures intentionally do not delete business data automatically.
    LegalEntity.objects.filter(title="Partner mode organization").delete()
    assert client.get("/platform/partner-view/exit/").status_code == 405
    assert client.post("/platform/partner-view/exit/").url == f"/platform/{space.pk}/"
    assert client.get("/platform/").status_code == 200
    assert "partner_view" not in client.session
    events = PlatformEvent.objects.filter(tenant=space, target=str(user.pk))
    assert events.count() == 2
    assert all(e.actor_user_id == platform_admin.pk for e in events)


@pytest.mark.parametrize("change", ["disabled", "expired", "removed", "wrong-space"])
def test_invalid_target_is_refused(client, change):
    from core.models import Membership
    space, user, url = start(client)
    if change == "disabled":
        user.is_active = False
        user.save(update_fields=["is_active"])
    elif change == "expired":
        Membership.objects.filter(user_id=user.pk).update(
            expires_at=date.today() - timedelta(days=1))
    elif change == "removed":
        Membership.objects.filter(user_id=user.pk).delete()
    else:
        other = new_space(client, "console-other")
        url = f"/platform/{other.pk}/open/"
    assert client.post(url, {"user_id": str(user.pk)}).status_code == 400
    assert "partner_view" not in client.session


def test_member_cannot_enter_and_target_revocation_ends_mode(client):
    from core.models import Membership
    space, user, url = start(client)
    login_as(client, "accountant")
    assert client.post(url, {"user_id": str(user.pk)}).status_code == 403
    login_as(client, "admin")
    assert client.post(url, {"user_id": str(user.pk)}).status_code == 302
    Membership.objects.filter(user_id=user.pk).delete()
    assert client.get("/periods/").url == "/platform/"
    assert "partner_view" not in client.session


def test_limited_member_does_not_inherit_platform_or_admin_permissions(client):
    from core.models import Membership, Role
    space, user, url = start(client)
    Membership.objects.filter(user_id=user.pk).update(role=Role.objects.get(
        tenant=space, code="manager"))
    assert client.post(url, {"user_id": str(user.pk)}).status_code == 302
    assert client.post("/directory/legal-entities/new/", {"title": "Forbidden"}).status_code == 403
    assert client.get("/platform/settings/").status_code == 403


def test_operator_right_is_checked_on_every_request(client, platform_admin):  # noqa: F811
    from core.models import PlatformAdmin
    space, user, url = start(client)
    client.post(url, {"user_id": str(user.pk)})
    PlatformAdmin.objects.filter(user_id=platform_admin.pk).delete()
    assert client.get("/periods/").status_code == 302
    assert "partner_view" not in client.session


def test_empty_console_explains_how_to_reach_product(client, monkeypatch):
    from web import platform_views
    login_as(client, "admin")
    monkeypatch.setattr(platform_views.Tenant.objects, "exists", lambda: False)
    html = body(client.get("/platform/"))
    assert "Начните с пространства партнёра" in html
    assert "Табель, зарплаты, P&L" in html
    assert "search row" not in html

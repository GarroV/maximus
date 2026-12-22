"""Explicit platform support sessions, using the member's actual RLS context.

The authenticated operator stays in Django's signed session. The effective
identity is resolved afresh on every request, after operator authentication.
No memberships or financial policies are changed by switching views.
"""
from datetime import date
from uuid import UUID

from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Q, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from core import platform
from core.models import Membership, Tenant, User
from core.spaces import is_platform_admin

from .dbcontext import set_db_context

SESSION_KEY = "partner_view"
EXIT_PATH = "/platform/partner-view/exit/"


def active_memberships(tenant_id: UUID, user_id: UUID) -> QuerySet[Membership]:
    return Membership.objects.filter(tenant_id=tenant_id, user_id=user_id).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gte=date.today())
    )


def target_user(tenant_id: UUID, user_id: UUID) -> User | None:
    """Read under the operator context; never enter another platform account."""
    user = User.objects.filter(pk=user_id, is_active=True).first()
    if user is None or platform.protected_account(user_id):
        return None
    if not active_memberships(tenant_id, user_id).exists():
        return None
    # The product supports one active tenant per account (D075). Fail closed
    # rather than letting a historical second membership select the tenant.
    if Membership.objects.filter(user_id=user_id).exclude(tenant_id=tenant_id).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gte=date.today())
    ).exists():
        return None
    return user


def apply_partner_view(request: HttpRequest) -> HttpResponse | None:
    """Called inside DbContextMiddleware, with the real identity already set."""
    saved = request.session.get(SESSION_KEY)
    if not saved or request.path == EXIT_PATH or request.path == "/logout/":
        return None
    actor = request.user
    # Evaluate Django's lazy authentication while its own RLS context is active.
    if not actor.is_authenticated or not is_platform_admin(actor.pk):
        request.session.pop(SESSION_KEY, None)
        return redirect("index")
    try:
        tenant_id, user_id = UUID(saved["tenant"]), UUID(saved["user"])
    except (ValueError, TypeError, KeyError, AttributeError):
        request.session.pop(SESSION_KEY, None)
        return redirect("platform-index")
    user = target_user(tenant_id, user_id)
    if user is None:
        request.session.pop(SESSION_KEY, None)
        request.session["platform_error"] = _(
            "Режим партнёра завершён: доступ пользователя изменился."
        )
        return redirect("platform-index")
    # Account credentials and authentication flows always belong to the real
    # operator. Leave support mode first; a crafted URL must not modify a partner login.
    if request.path.startswith(("/account/", "/auth/", "/login/", "/dev/", "/demo/")):
        return redirect("periods")
    request.partner_view = saved
    request.platform_operator = actor
    set_db_context(connection, user.pk)
    request.user = user
    request._cached_user = user
    return None


@login_required
@require_POST
def enter(request: HttpRequest, tenant_id: UUID) -> HttpResponse:
    if not is_platform_admin(request.user.pk):
        from .platform_views import _refuse
        return _refuse(request)
    try:
        user_id = UUID(request.POST.get("user_id", ""))
    except (ValueError, TypeError, AttributeError):
        user_id = None
    space = Tenant.objects.filter(pk=tenant_id).first()
    user = target_user(tenant_id, user_id) if user_id and space else None
    if user is None:
        return render(request, "web/platform/denied.html", {
            "message": _("Выберите действующего пользователя этого пространства."),
        }, status=400)
    platform.event(request.user.pk, _("Режим партнёра открыт"), user.pk, tenant=space)
    request.session.cycle_key()
    request.session[SESSION_KEY] = {"tenant": str(tenant_id), "user": str(user.pk)}
    return redirect("periods")


@login_required
@require_POST
def leave(request: HttpRequest) -> HttpResponse:
    saved = request.session.pop(SESSION_KEY, None)
    request.session.cycle_key()
    if not is_platform_admin(request.user.pk):
        return redirect("index")
    if saved:
        # Session identifiers were validated on entry, and the cookie is signed.
        space = Tenant.objects.filter(pk=saved.get("tenant")).first()
        platform.event(request.user.pk, _("Режим партнёра завершён"),
                       saved.get("user", ""), tenant=space)
        if space:
            return redirect("platform-space", tenant_id=space.pk)
    return redirect("platform-index")

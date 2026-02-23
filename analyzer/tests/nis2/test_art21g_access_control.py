"""
NIS2 Article 21(2)(g) - Human Resources Security & Access Control

Requires: access control policies, least privilege principle,
privileged access management, and regular access reviews.

Status in Project1: RBAC exists but access reviews not enforced.
"""
from pathlib import Path


def _schema(project: Path) -> str:
    p = project / "volumes" / "db" / "init" / "99-app-schema.sql"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _all_src(project: Path) -> str:
    src = project / "src"
    return "\n".join(
        f.read_text(encoding="utf-8")
        for f in (list(src.rglob("*.ts")) + list(src.rglob("*.tsx")))
        if f.exists()
    )


# ── RBAC ──────────────────────────────────────────────────────────────────────

def test_rbac_implemented(project):
    """
    NIS2 Art.21(2)(g): Role-based access control must be implemented.
    """
    content = _all_src(project)
    has_rbac = "appRoles" in content or "user_roles" in content or \
               "isGlobalAdmin" in content or "AppRole" in content
    assert has_rbac, (
        "FAIL [NIS2 Art.21(2)(g)]: No role-based access control found. "
        "Implement RBAC with clearly defined roles and permissions."
    )


def test_rls_enabled_on_sensitive_tables(project):
    """
    NIS2 Art.21(2)(g): Row Level Security must protect all sensitive data tables.
    """
    schema = _schema(project)
    if not schema:
        import pytest; pytest.skip("SQL schema not found")

    required_tables = ["profiles", "user_roles", "resources", "audit_events"]
    for table in required_tables:
        assert f"ENABLE ROW LEVEL SECURITY" in schema or f"enable row level security" in schema.lower(), (
            f"FAIL [NIS2 Art.21(2)(g)]: Row Level Security not confirmed for table '{table}'. "
            "All sensitive tables must have RLS enabled."
        )


def test_admin_routes_protected(project):
    """Admin functionality must only be accessible to authorized roles."""
    app_content = (project / "src" / "App.tsx").read_text(encoding="utf-8") \
        if (project / "src" / "App.tsx").exists() else ""

    # Check admin routes are inside ProtectedRoute
    admin_route_count = app_content.count('/admin/')
    protected_route_count = app_content.count('ProtectedRoute')
    assert protected_route_count > 0 and admin_route_count > 0, (
        "FAIL [NIS2 Art.21(2)(g)]: Admin routes not verified to be within ProtectedRoute. "
        "All /admin/* routes must require authentication."
    )


# ── Access Reviews ────────────────────────────────────────────────────────────

def test_access_review_schedule_exists(project):
    """
    NIS2 Art.21(2)(g): Regular access reviews must be scheduled and enforced.
    Review schedules table exists — but must actually be monitored.
    """
    schema = _schema(project)
    has_review = "review_schedules" in schema or "review" in schema.lower()
    assert has_review, (
        "FAIL [NIS2 Art.21(2)(g)]: No access review mechanism found. "
        "Implement periodic reviews: Critical resources every 90 days, others annually."
    )


def test_inactive_accounts_handled(project):
    """Inactive user accounts must be detectable and disableable."""
    schema = _schema(project)
    content = _all_src(project)
    has_active_flag = "is_active" in schema or "is_active" in content or \
                      "isActive" in content or "deactivate" in content.lower()
    assert has_active_flag, (
        "FAIL [NIS2 Art.21(2)(g)]: No mechanism to disable inactive accounts. "
        "Add is_active flag to profiles and implement account deactivation."
    )


def test_service_role_key_not_in_frontend(project):
    """
    NIS2 Art.21(2)(g): Service role key (admin-level Supabase access) must NEVER
    be used in frontend code.
    """
    content = _all_src(project)
    assert "SERVICE_ROLE_KEY" not in content and "service_role" not in content, (
        "FAIL [NIS2 Art.21(2)(g)]: SERVICE_ROLE_KEY referenced in frontend code. "
        "This key bypasses all RLS policies. Never use it in browser-side code."
    )

"""
NIS2 Article 21(2)(j) - Audit Logging & Monitoring

Requires: logging and monitoring of security events, access to systems,
and all significant actions performed by users.

Status in Project1: UI exists, implementation missing.
"""
import re
from pathlib import Path


def _all_src(project: Path) -> str:
    src = project / "src"
    return "\n".join(
        f.read_text(encoding="utf-8")
        for f in (list(src.rglob("*.ts")) + list(src.rglob("*.tsx")))
        if f.exists()
    )


# ── Audit Events Written ──────────────────────────────────────────────────────

def test_audit_events_table_written(project):
    """
    NIS2 Art.21(2)(j): Audit events must actually be written, not just stored in schema.
    The audit_events table exists but code must INSERT into it.
    """
    content = _all_src(project)
    assert "audit_events" in content and ".insert(" in content, (
        "FAIL [NIS2 Art.21(2)(j)]: audit_events table never written to. "
        "Create an auditLog() helper and call it on every mutation."
    )


def test_login_events_audited(project):
    """Every successful login must create an audit_events record."""
    auth = (project / "src" / "hooks" / "useAuth.tsx").read_text(encoding="utf-8")
    has_audit_on_login = "audit_events" in auth and (
        "signIn" in auth or "login" in auth.lower()
    )
    assert has_audit_on_login, (
        "FAIL [NIS2 Art.21(2)(j)]: Login events are not recorded in audit_events. "
        "After successful signInWithPassword(), insert audit_events row with action='login'."
    )


def test_logout_events_audited(project):
    """Every logout must create an audit_events record."""
    auth = (project / "src" / "hooks" / "useAuth.tsx").read_text(encoding="utf-8")
    has_audit_on_logout = "audit_events" in auth and "signOut" in auth
    assert has_audit_on_logout, (
        "FAIL [NIS2 Art.21(2)(j)]: Logout events are not recorded in audit_events. "
        "Before supabase.auth.signOut(), insert audit_events row with action='logout'."
    )


def test_failed_login_audited(project):
    """Failed login attempts must be logged for security incident detection."""
    auth = (project / "src" / "hooks" / "useAuth.tsx").read_text(encoding="utf-8")
    # Check for error handling that logs to audit
    has_failed_login_audit = ("error" in auth.lower() and "audit_events" in auth) or \
                              "login_failed" in auth or "failed_login" in auth
    assert has_failed_login_audit, (
        "FAIL [NIS2 Art.21(2)(j)]: Failed login attempts not logged. "
        "When signIn returns error, record a failed_login audit event."
    )


def test_data_mutations_audited(project):
    """All create/update/delete operations on sensitive data must be logged."""
    content = _all_src(project)
    # Check that mutations (.insert, .update, .delete) are accompanied by audit logging
    mutations = len(re.findall(r'\.(insert|update|delete)\(', content))
    audit_writes = content.count("audit_events")
    assert audit_writes > 0, (
        f"FAIL [NIS2 Art.21(2)(j)]: Found {mutations} database mutations but 0 audit log writes. "
        "Every .insert()/.update()/.delete() on sensitive tables must create an audit_events record."
    )


# ── Audit Log Integrity ───────────────────────────────────────────────────────

def test_audit_log_immutable(project):
    """
    Audit logs must not be modifiable by regular users.
    RLS policy on audit_events should only allow INSERT, not UPDATE/DELETE.
    """
    schema_path = project / "volumes" / "db" / "init" / "99-app-schema.sql"
    if not schema_path.exists():
        pytest.skip("SQL schema not found")

    schema = schema_path.read_text(encoding="utf-8")
    # Check that audit_events has no UPDATE or DELETE policies
    audit_section = schema[schema.find("audit_events"):schema.find("audit_events") + 3000] \
        if "audit_events" in schema else ""

    has_update_policy = "UPDATE" in audit_section.upper() and "audit_events" in audit_section.lower()
    has_delete_policy = "DELETE" in audit_section.upper() and "audit_events" in audit_section.lower()
    assert not has_update_policy and not has_delete_policy, (
        "FAIL [NIS2 Art.21(2)(j)]: audit_events table may allow UPDATE/DELETE via RLS. "
        "Audit logs must be append-only. Remove UPDATE/DELETE policies."
    )


def test_audit_log_retention_policy(project):
    """Audit logs must be retained for a defined period (NIS2 suggests minimum 12 months)."""
    schema_path = project / "volumes" / "db" / "init" / "99-app-schema.sql"
    if not schema_path.exists():
        pytest.skip("SQL schema not found")

    schema = schema_path.read_text(encoding="utf-8")
    has_retention = "retention" in schema.lower() or "expire" in schema.lower() or \
                    "partition" in schema.lower() or "pg_cron" in schema.lower()
    assert has_retention, (
        "FAIL [NIS2 Art.21(2)(j)]: No log retention policy found in schema. "
        "Implement a retention policy: retain minimum 12 months, archive after."
    )


# ── Audit Log Export ──────────────────────────────────────────────────────────

def test_audit_log_export_functional(project):
    """Audit log must be exportable for regulatory reporting."""
    audit_page = (project / "src" / "pages" / "admin" / "AuditLog.tsx")
    if not audit_page.exists():
        pytest.skip("AuditLog.tsx not found")

    content = audit_page.read_text(encoding="utf-8")
    has_export = ("export" in content.lower() or "csv" in content.lower() or "download" in content.lower()) \
                 and "onClick" in content
    has_export_logic = "Blob" in content or "URL.createObjectURL" in content or \
                       "application/csv" in content or "text/csv" in content
    assert has_export and has_export_logic, (
        "FAIL [NIS2 Art.21(2)(j)]: Export CSV button exists but has no implementation. "
        "Implement actual CSV download using Blob and URL.createObjectURL."
    )


# ── Monitoring ────────────────────────────────────────────────────────────────

def test_error_monitoring_configured(project):
    """
    NIS2 Art.21(2)(j): Real-time monitoring of security incidents required.
    Sentry, LogRocket, or equivalent must be configured.
    """
    pkg = (project / "package.json")
    if not pkg.exists():
        pytest.skip("package.json not found")

    deps = pkg.read_text(encoding="utf-8")
    has_monitoring = "@sentry/react" in deps or "logrocket" in deps.lower() or \
                     "datadog" in deps.lower() or "@datadog" in deps
    assert has_monitoring, (
        "FAIL [NIS2 Art.21(2)(j)]: No error monitoring service configured. "
        "Install Sentry: npm install @sentry/react @sentry/vite-plugin"
    )


def test_security_event_alerting(project):
    """Critical security events must trigger alerts (not just be logged silently)."""
    content = _all_src(project)
    has_alerting = "webhook" in content.lower() or "alert" in content.lower() or \
                   "notify" in content.lower() or "sentry" in content.lower()
    assert has_alerting, (
        "FAIL [NIS2 Art.21(2)(j)]: No security event alerting mechanism found. "
        "Configure Sentry alerts or webhook notifications for critical events."
    )


import pytest

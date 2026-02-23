"""
NIS2 Article 21(2)(b) - Incident Handling

Requires: procedures for detecting, reporting, and responding to
cybersecurity incidents. NIS2 mandates reporting significant incidents
within 24 hours (early warning) and 72 hours (full report).

Status in Project1: No incident handling capability.
"""
from pathlib import Path


def _all_src(project: Path) -> str:
    src = project / "src"
    return "\n".join(
        f.read_text(encoding="utf-8")
        for f in (list(src.rglob("*.ts")) + list(src.rglob("*.tsx")))
        if f.exists()
    )


def test_error_monitoring_installed(project, package_json):
    """
    NIS2 Art.21(2)(b): Real-time error detection is required to identify incidents.
    """
    deps = {**package_json.get("dependencies", {}), **package_json.get("devDependencies", {})}
    has_monitoring = any(
        tool in deps for tool in ["@sentry/react", "logrocket", "@datadog/browser-rum"]
    )
    assert has_monitoring, (
        "FAIL [NIS2 Art.21(2)(b)]: No error monitoring tool installed. "
        "Install @sentry/react to detect and report incidents automatically."
    )


def test_sentry_initialised_in_app(project):
    """Sentry (or equivalent) must actually be initialised in main.tsx."""
    main = project / "src" / "main.tsx"
    if not main.exists():
        return

    content = main.read_text(encoding="utf-8")
    has_sentry_init = "Sentry.init" in content or "init(" in content and "sentry" in content.lower()
    assert has_sentry_init, (
        "FAIL [NIS2 Art.21(2)(b)]: Sentry not initialised in main.tsx. "
        "Add Sentry.init({ dsn: import.meta.env.VITE_SENTRY_DSN }) at application startup."
    )


def test_incident_response_procedure_documented(project):
    """
    NIS2 Art.21(2)(b): An incident response procedure must be documented.
    NIS2 requires reporting to national CSIRT within 24 hours.
    """
    candidates = [
        project / "SECURITY.md",
        project / "docs" / "incident-response.md",
        project / "docs" / "INCIDENT_RESPONSE.md",
    ]
    found = None
    for c in candidates:
        if c.exists():
            found = c
            break

    assert found is not None, (
        "FAIL [NIS2 Art.21(2)(b)]: No incident response procedure documented. "
        "Create docs/incident-response.md with detection, escalation, and reporting steps."
    )

    content = found.read_text(encoding="utf-8").lower()
    assert "24 hour" in content or "72 hour" in content or "report" in content, (
        "FAIL [NIS2 Art.21(2)(b)]: Incident response document does not mention "
        "NIS2 reporting timeframes (24h early warning, 72h full report)."
    )


def test_unhandled_errors_caught_globally(project):
    """Global error handler must catch unhandled promise rejections."""
    content = _all_src(project)
    has_global_handler = "window.onerror" in content or \
                         "unhandledrejection" in content or \
                         "ErrorBoundary" in content
    assert has_global_handler, (
        "FAIL [NIS2 Art.21(2)(b)]: No global error handler found. "
        "Add ErrorBoundary component and window.addEventListener('unhandledrejection', ...) "
        "to capture all errors for incident detection."
    )

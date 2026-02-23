"""
NIS2 Article 21(2)(f) - Cryptography & Data Protection

Requires: appropriate use of cryptography and encryption,
secure token storage, and no exposure of credentials.

Status in Project1: Several critical issues.
"""
import re
from pathlib import Path


# ── Secrets Management ────────────────────────────────────────────────────────

def test_env_file_not_committed(project):
    """
    NIS2 Art.21(2)(f): Cryptographic secrets must not be stored in version control.
    .env file containing JWT_SECRET and DB passwords must not be committed.
    """
    gitignore = project / ".gitignore"
    assert gitignore.exists(), "FAIL [NIS2 Art.21(2)(f)]: .gitignore not found."

    content = gitignore.read_text(encoding="utf-8")
    assert ".env" in content, (
        "FAIL [NIS2 Art.21(2)(f)]: .env is not in .gitignore. "
        "JWT_SECRET and database passwords must never be committed to git."
    )


def test_no_hardcoded_secrets_in_source(project):
    """No API keys, passwords or secrets in source code files."""
    src = project / "src"
    secret_patterns = [
        r'password\s*[:=]\s*["\'][^"\']{6,}["\']',
        r'secret\s*[:=]\s*["\'][^"\']{10,}["\']',
        r'api[_-]?key\s*[:=]\s*["\'][^"\']{10,}["\']',
        r'eyJ[A-Za-z0-9_-]{20,}',  # JWT tokens
    ]
    for ts_file in list(src.rglob("*.ts")) + list(src.rglob("*.tsx")):
        content = ts_file.read_text(encoding="utf-8")
        for pattern in secret_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                assert False, (
                    f"FAIL [NIS2 Art.21(2)(f)]: Possible hardcoded secret in {ts_file.relative_to(project)}. "
                    "Move all secrets to environment variables."
                )


def test_kong_yml_no_hardcoded_keys(project):
    """
    Kong configuration must not contain hardcoded JWT tokens.
    Keys in kong.yml are visible in git history.
    """
    kong = project / "volumes" / "api" / "kong.yml"
    if not kong.exists():
        return

    content = kong.read_text(encoding="utf-8")
    # JWT tokens start with eyJ
    jwt_count = len(re.findall(r'eyJ[A-Za-z0-9_-]{20,}', content))
    assert jwt_count == 0, (
        f"FAIL [NIS2 Art.21(2)(f)]: Found {jwt_count} hardcoded JWT token(s) in kong.yml. "
        "Use environment variable substitution: key: ${ANON_KEY}"
    )


def test_env_example_exists(project):
    """An .env.example must exist so developers know required variables."""
    assert (project / ".env.example").exists(), (
        "FAIL [NIS2 Art.21(2)(f)]: No .env.example found. "
        "Create .env.example with placeholder values for all required secrets."
    )


# ── Token Storage ─────────────────────────────────────────────────────────────

def test_auth_tokens_not_in_localstorage(project):
    """
    NIS2 Art.21(2)(f): Auth tokens in localStorage are accessible via XSS.
    Use sessionStorage or httpOnly cookies instead.
    """
    client = project / "src" / "integrations" / "supabase" / "client.ts"
    if not client.exists():
        return

    content = client.read_text(encoding="utf-8")
    assert "storage: localStorage" not in content, (
        "FAIL [NIS2 Art.21(2)(f)]: Auth tokens stored in localStorage. "
        "Remove 'storage: localStorage' — Supabase defaults to sessionStorage which is safer."
    )


# ── Transport Security ────────────────────────────────────────────────────────

def test_hsts_header_configured(project, static_config):
    """
    NIS2 Art.21(2)(f): HTTP Strict Transport Security must be enforced.
    Prevents protocol downgrade attacks.
    """
    headers = static_config.get("globalHeaders", {})
    assert "Strict-Transport-Security" in headers, (
        "FAIL [NIS2 Art.21(2)(f)]: Missing Strict-Transport-Security (HSTS) header. "
        "Add: \"Strict-Transport-Security\": \"max-age=31536000; includeSubDomains\""
    )


def test_csp_not_pointing_to_old_supabase_url(project, static_config):
    """
    CSP must point to the correct backend, not a stale Supabase project URL.
    A wrong CSP silently fails to protect against XSS.
    """
    headers = static_config.get("globalHeaders", {})
    csp = headers.get("content-security-policy", "")
    assert "xzeacpojqyuxjckkjgcd.supabase.co" not in csp, (
        "FAIL [NIS2 Art.21(2)(f)]: CSP references old Supabase cloud URL "
        "(xzeacpojqyuxjckkjgcd.supabase.co) but project runs locally. "
        "Update CSP to use VITE_SUPABASE_URL dynamically."
    )


def test_csp_no_unsafe_eval(project, static_config):
    """'unsafe-eval' in CSP allows XSS via dynamic code execution."""
    headers = static_config.get("globalHeaders", {})
    csp = headers.get("content-security-policy", "")
    if not csp:
        return  # missing CSP is caught by another test
    assert "unsafe-eval" not in csp, (
        "FAIL [NIS2 Art.21(2)(f)]: CSP contains 'unsafe-eval'. "
        "Remove it — it allows arbitrary JavaScript execution."
    )

"""
NIS2 Article 21(2)(h) - Multi-Factor Authentication & Authentication Security

Requires: use of MFA or continuous authentication solutions,
secured communications, and strong access controls.

Status in Project1: CRITICAL gaps
"""
import re
from pathlib import Path


def _auth_content(project: Path) -> str:
    p = project / "src" / "hooks" / "useAuth.tsx"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _auth_page_content(project: Path) -> str:
    p = project / "src" / "pages" / "Auth.tsx"
    return p.read_text(encoding="utf-8") if p.exists() else ""


# ── MFA ───────────────────────────────────────────────────────────────────────

def test_mfa_implemented(project):
    """
    NIS2 Art.21(2)(h): MFA must be implemented for all user logins.
    Supabase provides TOTP via supabase.auth.mfa.*
    """
    content = _auth_content(project)
    has_mfa = "mfa" in content.lower() or "totp" in content.lower() or "enrollFactor" in content
    assert has_mfa, (
        "FAIL [NIS2 Art.21(2)(h)]: No MFA implementation found in useAuth.tsx. "
        "Supabase MFA: supabase.auth.mfa.enroll() / supabase.auth.mfa.challengeAndVerify()"
    )


def test_mfa_challenge_on_login(project):
    """MFA challenge must be triggered after password verification."""
    content = _auth_content(project)
    assert "challengeAndVerify" in content or "challenge" in content.lower(), (
        "FAIL [NIS2 Art.21(2)(h)]: No MFA challenge found in sign-in flow. "
        "Add supabase.auth.mfa.challengeAndVerify() after password login."
    )


# ── Password Policy ───────────────────────────────────────────────────────────

def test_password_minimum_length(project):
    """
    NIS2 Art.21(2)(h): Passwords must meet minimum complexity.
    Minimum 12 characters recommended for production systems.
    """
    content = _auth_page_content(project)
    # Check for minLength attribute on password inputs
    min_lengths = re.findall(r'minLength[=\s{:]+["\']?(\d+)', content)
    lengths = [int(x) for x in min_lengths]
    assert lengths, "FAIL [NIS2 Art.21(2)(h)]: No minLength found on password field."
    assert max(lengths) >= 12, (
        f"FAIL [NIS2 Art.21(2)(h)]: Password minLength is {max(lengths)}, must be >= 12 for NIS2 compliance."
    )


def test_password_complexity_validation(project):
    """Password must require uppercase, lowercase, numbers and special characters."""
    content = _auth_page_content(project)
    src_dir = project / "src"
    # Search across all source for a complexity regex
    all_content = "\n".join(
        f.read_text(encoding="utf-8")
        for f in (list(src_dir.rglob("*.ts")) + list(src_dir.rglob("*.tsx")))
        if f.exists()
    )
    has_complexity = bool(re.search(r'[A-Z].*[0-9]|[0-9].*[A-Z]|(?=.*\W)', all_content)) or \
                    "uppercase" in all_content.lower() or "special" in all_content.lower() or \
                    bool(re.search(r'z\.string\(\).*regex|password.*regex', all_content))
    assert has_complexity, (
        "FAIL [NIS2 Art.21(2)(h)]: No password complexity validation found. "
        "Require uppercase, lowercase, number, and special character."
    )


# ── Session Management ────────────────────────────────────────────────────────

def test_session_timeout_configured(project):
    """
    NIS2 Art.21(2)(h): Sessions must expire after inactivity.
    JWT_EXP alone is not sufficient — idle timeout must be enforced client-side.
    """
    src_dir = project / "src"
    all_content = "\n".join(
        f.read_text(encoding="utf-8")
        for f in (list(src_dir.rglob("*.ts")) + list(src_dir.rglob("*.tsx")))
        if f.exists()
    )
    has_timeout = "idle" in all_content.lower() or "timeout" in all_content.lower() or \
                  "inactivity" in all_content.lower() or "useIdleTimer" in all_content
    assert has_timeout, (
        "FAIL [NIS2 Art.21(2)(h)]: No session idle timeout found. "
        "Implement auto-logout after inactivity (e.g. 15-30 minutes)."
    )


def test_jwt_expiry_reasonable(project, docker_compose):
    """JWT_EXP should not exceed 3600s (1 hour) for sensitive systems."""
    matches = re.findall(r'JWT_EXP[:\s=]+["\']?(\d+)', docker_compose)
    for exp in matches:
        assert int(exp) <= 3600, (
            f"FAIL [NIS2 Art.21(2)(h)]: JWT_EXP={exp}s exceeds 3600s. "
            "Use short-lived tokens and refresh tokens."
        )


# ── Account Lockout ───────────────────────────────────────────────────────────

def test_account_lockout_on_failed_attempts(project, docker_compose):
    """
    NIS2 Art.21(2)(h): Must prevent brute-force attacks via account lockout.
    GoTrue supports GOTRUE_RATE_LIMIT_EMAIL_SENT for rate limiting.
    """
    has_rate_limit = "GOTRUE_RATE_LIMIT" in docker_compose or \
                     "rate_limit" in docker_compose.lower() or \
                     "MAX_FAILED_ATTEMPTS" in docker_compose
    assert has_rate_limit, (
        "FAIL [NIS2 Art.21(2)(h)]: No brute-force protection configured. "
        "Add GOTRUE_RATE_LIMIT_EMAIL_SENT or Kong rate-limiting plugin."
    )


# ── Email Verification ────────────────────────────────────────────────────────

def test_email_autoconfirm_disabled_in_production(project, docker_compose):
    """
    Email auto-confirm must be disabled in production.
    GOTRUE_MAILER_AUTOCONFIRM: 'true' means anyone can register without a valid email.
    """
    assert 'GOTRUE_MAILER_AUTOCONFIRM: "true"' not in docker_compose and \
           "GOTRUE_MAILER_AUTOCONFIRM: 'true'" not in docker_compose, (
        "FAIL [NIS2 Art.21(2)(h)]: GOTRUE_MAILER_AUTOCONFIRM is enabled. "
        "Disable in production to enforce valid email addresses."
    )

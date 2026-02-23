"""
NIS2 Article 21(2)(a) - Risk Analysis & Information System Security Policies

Requires: documented risk analysis, security policies, and systematic
vulnerability management.

Status in Project1: No documentation or policies exist.
"""
from pathlib import Path


def test_security_policy_exists(project):
    """
    NIS2 Art.21(2)(a): A documented information security policy must exist.
    Acceptable: SECURITY.md, docs/security-policy.md, or similar.
    """
    candidates = [
        project / "SECURITY.md",
        project / "docs" / "security-policy.md",
        project / "docs" / "SECURITY.md",
        project / "security" / "policy.md",
    ]
    exists = any(c.exists() for c in candidates)
    assert exists, (
        "FAIL [NIS2 Art.21(2)(a)]: No security policy document found. "
        "Create SECURITY.md describing access control, incident response, and acceptable use."
    )


def test_vulnerability_disclosure_policy(project):
    """A responsible disclosure policy must be documented."""
    security_md = project / "SECURITY.md"
    if not security_md.exists():
        assert False, (
            "FAIL [NIS2 Art.21(2)(a)]: SECURITY.md not found. "
            "Required for vulnerability disclosure policy."
        )
    content = security_md.read_text(encoding="utf-8").lower()
    assert "vulnerabilit" in content or "disclosure" in content or "report" in content, (
        "FAIL [NIS2 Art.21(2)(a)]: SECURITY.md exists but contains no vulnerability "
        "disclosure procedure."
    )


def test_dependabot_or_dependency_scanning(project):
    """
    NIS2 Art.21(2)(a): Automated vulnerability scanning of dependencies is required.
    Dependabot or equivalent must be configured.
    """
    dependabot = project / ".github" / "dependabot.yml"
    workflow_dir = project / ".github" / "workflows"
    has_audit_in_ci = False
    if workflow_dir.exists():
        for wf in workflow_dir.glob("*.yml"):
            if "audit" in wf.read_text(encoding="utf-8").lower():
                has_audit_in_ci = True
                break

    assert dependabot.exists() or has_audit_in_ci, (
        "FAIL [NIS2 Art.21(2)(a)]: No automated dependency vulnerability scanning. "
        "Create .github/dependabot.yml or add 'npm audit' to CI workflow."
    )


def test_sbom_or_lockfile_present(project):
    """Supply chain traceability requires a lockfile or SBOM."""
    has_lockfile = (project / "package-lock.json").exists() or \
                   (project / "yarn.lock").exists() or \
                   (project / "bun.lockb").exists() or \
                   (project / "pnpm-lock.yaml").exists()
    assert has_lockfile, (
        "FAIL [NIS2 Art.21(2)(a)]: No dependency lockfile found. "
        "A lockfile is required for supply chain integrity."
    )

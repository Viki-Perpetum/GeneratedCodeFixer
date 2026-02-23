"""
NIS2 Article 21(2)(e) - Security in Acquisition, Development, and Maintenance

Requires: secure development practices, vulnerability testing,
and code quality controls.

Status in Project1: 0% test coverage, no SAST, no CI security checks.
"""
from pathlib import Path


def test_test_framework_installed(project, package_json):
    """
    NIS2 Art.21(2)(e): Security-relevant functionality must be tested.
    No test framework = no ability to verify security controls.
    """
    dev_deps = package_json.get("devDependencies", {})
    has_framework = any(fw in dev_deps for fw in ["vitest", "jest", "@testing-library/react"])
    assert has_framework, (
        "FAIL [NIS2 Art.21(2)(e)]: No test framework installed. "
        "Install vitest and @testing-library/react to enable security testing."
    )


def test_security_tests_exist(project):
    """Security-specific tests must exist for authentication and access control."""
    src = project / "src"
    test_files = list(src.rglob("*.test.ts")) + list(src.rglob("*.test.tsx")) + \
                 list(src.rglob("*.spec.ts")) + list(src.rglob("*.spec.tsx"))
    assert len(test_files) > 0, (
        "FAIL [NIS2 Art.21(2)(e)]: No test files found. "
        "Create tests for authentication, authorization, and input validation."
    )


def test_auth_logic_has_tests(project):
    """Authentication logic must be covered by tests."""
    test_files = list((project / "src").rglob("*auth*test*")) + \
                 list((project / "src").rglob("*test*auth*")) + \
                 list((project / "src").rglob("*auth*spec*"))
    assert len(test_files) > 0, (
        "FAIL [NIS2 Art.21(2)(e)]: No tests for authentication logic. "
        "Create src/hooks/__tests__/useAuth.test.tsx."
    )


def test_ci_security_scan_configured(project):
    """
    CI/CD pipeline must include security scanning (SAST / npm audit).
    """
    workflow_dir = project / ".github" / "workflows"
    if not workflow_dir.exists():
        assert False, (
            "FAIL [NIS2 Art.21(2)(e)]: No GitHub Actions workflows found. "
            "Add CI pipeline with security scanning."
        )

    has_security_step = False
    for wf in workflow_dir.glob("*.yml"):
        content = wf.read_text(encoding="utf-8").lower()
        if "audit" in content or "snyk" in content or "trivy" in content or \
           "codeql" in content or "semgrep" in content:
            has_security_step = True
            break

    assert has_security_step, (
        "FAIL [NIS2 Art.21(2)(e)]: No security scanning in CI/CD pipeline. "
        "Add 'npm audit --audit-level=high' or CodeQL scanning to GitHub Actions."
    )


def test_eslint_security_plugin(project, package_json):
    """ESLint security plugin should be configured to catch security issues at dev time."""
    dev_deps = package_json.get("devDependencies", {})
    has_security_lint = "eslint-plugin-security" in dev_deps or \
                        "eslint-plugin-no-secrets" in dev_deps
    assert has_security_lint, (
        "FAIL [NIS2 Art.21(2)(e)]: No ESLint security plugin. "
        "Install eslint-plugin-security to catch common vulnerabilities during development."
    )


def test_no_console_logs_in_production(project):
    """Console.log statements must not exist in production code — potential data leakage."""
    src = project / "src"
    files_with_logs = []
    for f in list(src.rglob("*.ts")) + list(src.rglob("*.tsx")):
        content = f.read_text(encoding="utf-8")
        if "console.log" in content:
            files_with_logs.append(str(f.relative_to(project)))

    assert len(files_with_logs) == 0, (
        f"FAIL [NIS2 Art.21(2)(e)]: console.log found in {len(files_with_logs)} file(s): "
        f"{', '.join(files_with_logs[:3])}{'...' if len(files_with_logs) > 3 else ''}. "
        "Remove all console.log — they may expose sensitive data in browser DevTools."
    )

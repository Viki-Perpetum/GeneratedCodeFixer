"""
NIS2 Article 21(2)(e) - Security in Acquisition, Development, and Maintenance

Requires: secure development practices, vulnerability testing,
and code quality controls.
"""
import json
from ..base import BaseChecker


class Art21eDevChecker(BaseChecker):
    """NIS2 Art.21(2)(e) - Secure Development Practices"""

    def run(self):
        self._check_test_framework_installed()
        self._check_security_tests_exist()
        self._check_auth_logic_has_tests()
        self._check_ci_security_scan_configured()
        self._check_eslint_security_plugin()
        self._check_no_console_logs_in_production()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_test_framework_installed(self):
        if not self.file_exists('package.json'):
            return
        try:
            pkg = json.loads(self.read_file('package.json'))
            dev_deps = pkg.get('devDependencies', {})
            if not any(fw in dev_deps for fw in ['vitest', 'jest', '@testing-library/react']):
                self.add_issue(
                    'high',
                    'NIS2 Art.21(2)(e): No test framework installed',
                    'No test framework found. Security-relevant functionality cannot be verified.',
                    fix='Install vitest and @testing-library/react to enable security testing.'
                )
        except (json.JSONDecodeError, KeyError):
            pass

    def _check_security_tests_exist(self):
        test_files = (
            self.find_files('src/**/*.test.ts')
            + self.find_files('src/**/*.test.tsx')
            + self.find_files('src/**/*.spec.ts')
            + self.find_files('src/**/*.spec.tsx')
        )
        if not test_files:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(e): No test files found',
                'No test files found in src/. Cannot verify security controls.',
                fix='Create tests for authentication, authorization, and input validation.'
            )

    def _check_auth_logic_has_tests(self):
        # Path.glob is case-sensitive on Linux — check filenames manually instead
        all_test_files = (
            self.find_files('src/**/*.test.ts')
            + self.find_files('src/**/*.test.tsx')
            + self.find_files('src/**/*.spec.ts')
            + self.find_files('src/**/*.spec.tsx')
        )
        auth_tests = [f for f in all_test_files if 'auth' in f.name.lower()]
        if not auth_tests:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(e): No tests for authentication logic',
                'No auth-specific test files found.',
                fix='Create src/hooks/__tests__/useAuth.test.tsx.'
            )

    def _check_ci_security_scan_configured(self):
        workflow_dir = self.project_path / '.github' / 'workflows'
        if not workflow_dir.exists():
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(e): No CI/CD pipeline found',
                'No GitHub Actions workflows found. No security scanning in pipeline.',
                fix='Add CI pipeline with security scanning (npm audit, CodeQL, or Snyk).'
            )
            return
        for wf in workflow_dir.glob('*.yml'):
            content = wf.read_text(encoding='utf-8').lower()
            if any(k in content for k in ('audit', 'snyk', 'trivy', 'codeql', 'semgrep')):
                return
        self.add_issue(
            'high',
            'NIS2 Art.21(2)(e): No security scanning in CI/CD pipeline',
            'GitHub Actions workflows exist but none include security scanning.',
            fix='Add "npm audit --audit-level=high" or CodeQL scanning to GitHub Actions.'
        )

    def _check_eslint_security_plugin(self):
        if not self.file_exists('package.json'):
            return
        try:
            pkg = json.loads(self.read_file('package.json'))
            dev_deps = pkg.get('devDependencies', {})
            if 'eslint-plugin-security' not in dev_deps and 'eslint-plugin-no-secrets' not in dev_deps:
                self.add_issue(
                    'low',
                    'NIS2 Art.21(2)(e): No ESLint security plugin',
                    'No ESLint security plugin configured to catch vulnerabilities at dev time.',
                    fix='Install eslint-plugin-security to catch common vulnerabilities during development.'
                )
        except (json.JSONDecodeError, KeyError):
            pass

    def _check_no_console_logs_in_production(self):
        files_with_logs = []
        for f in self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx'):
            if 'console.log' in self.read_file(f):
                files_with_logs.append(str(f.relative_to(self.project_path)))
        if files_with_logs:
            sample = ', '.join(files_with_logs[:3])
            suffix = '...' if len(files_with_logs) > 3 else ''
            self.add_issue(
                'low',
                f'NIS2 Art.21(2)(e): console.log in {len(files_with_logs)} file(s)',
                f'console.log may expose sensitive data in browser DevTools. Found in: {sample}{suffix}',
                fix='Remove all console.log statements before production deployment.'
            )

"""
NIS2 Article 21(2)(g) - Basic Cyber Hygiene & Cybersecurity Training

Requires: basic cyber hygiene practices enforced in code/config,
security awareness training for users, phishing resistance,
and secure configuration baselines (no default passwords, least privilege).
"""
import re
from ..base import BaseChecker


class Art21gChecker(BaseChecker):
    """NIS2 Art.21(2)(g) - Basic Cyber Hygiene & Training"""

    def run(self):
        self._check_no_default_passwords()
        self._check_security_training_documented()
        self._check_phishing_resistance()
        self._check_secure_coding_guidelines_exist()
        self._check_linting_configured()
        self._check_precommit_hooks_configured()
        self._check_no_debug_code_in_production()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_no_default_passwords(self):
        """Check docker-compose.yml for default/weak passwords."""
        dc = self.read_file('docker-compose.yml')
        if not dc:
            return
        default_passwords = [
            'password: postgres',
            'password: password',
            'POSTGRES_PASSWORD: postgres',
            'POSTGRES_PASSWORD: password',
            'POSTGRES_PASSWORD: admin',
            'POSTGRES_PASSWORD: root',
            "POSTGRES_PASSWORD: ''",
            'POSTGRES_PASSWORD: ""',
        ]
        found = [p for p in default_passwords if p.lower() in dc.lower()]
        if found:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(g): Default or weak database password in use',
                f'Weak/default database password detected in docker-compose.yml. '
                'Default credentials are the leading cause of breaches.',
                file_path='docker-compose.yml',
                fix='Replace default passwords with strong random passwords (min 20 chars). '
                    'Store them in .env and reference via ${POSTGRES_PASSWORD}.'
            )

    def _check_security_training_documented(self):
        has_training = any(self.file_exists(p) for p in (
            'docs/security-training.md',
            'docs/security-awareness.md',
            'docs/training.md',
            'TRAINING.md',
        ))
        # Also accept if SECURITY.md mentions training
        security_md = self.read_file('SECURITY.md')
        mentions_training = any(k in security_md.lower() for k in (
            'training', 'awareness', 'phishing', 'social engineering'
        ))
        if not has_training and not mentions_training:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(g): No security awareness training documented',
                'NIS2 Art.21(2)(g) requires basic cybersecurity training for all personnel. '
                'No training policy or record found.',
                fix='Create docs/security-training.md covering: phishing awareness, '
                    'secure password practices, incident reporting procedure, '
                    'and acceptable use policy. Schedule annual refreshers.'
            )

    def _check_phishing_resistance(self):
        """Phishing is the top initial-access vector. NIS2 Art.21(2)(g) requires documented
        phishing awareness AND technical controls (MFA, link-based password reset)."""
        doc_candidates = [
            'docs/security-training.md',
            'docs/security-awareness.md',
            'docs/phishing.md',
            'SECURITY.md',
        ]
        has_phishing_docs = any(
            'phishing' in self.read_file(c).lower()
            for c in doc_candidates
            if self.file_exists(c)
        )
        if not has_phishing_docs:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(g): No phishing awareness documentation',
                'NIS2 Art.21(2)(g) requires documented phishing resistance measures. '
                'No phishing awareness content found in SECURITY.md or training documentation.',
                fix='Add a phishing awareness section to SECURITY.md or docs/security-training.md '
                    'covering: how to recognise phishing emails, suspicious link policy, '
                    'MFA as the primary phishing mitigation, and how to report suspected phishing.'
            )

        # Technical control: password reset must use a secure link, not email the actual password
        auth_content = self.read_file('src/hooks/useAuth.tsx')
        if auth_content:
            sends_password_in_email = (
                re.search(r'send(Email|Mail)', auth_content)
                and 'password' in auth_content.lower()
                and 'resetPasswordForEmail' not in auth_content
            )
            if sends_password_in_email:
                self.add_issue(
                    'high',
                    'NIS2 Art.21(2)(g): Possible plaintext password transmitted via email',
                    'The auth hook appears to send a password via email rather than a secure reset link. '
                    'Transmitting plaintext passwords is a critical phishing/interception risk.',
                    file_path='src/hooks/useAuth.tsx',
                    fix='Use supabase.auth.resetPasswordForEmail() which sends a secure one-time link. '
                        'Never include the actual password in any email.'
                )

    def _check_secure_coding_guidelines_exist(self):
        has_guidelines = any(self.file_exists(p) for p in (
            'docs/secure-coding.md',
            'docs/coding-standards.md',
            'CONTRIBUTING.md',
            '.github/CONTRIBUTING.md',
        ))
        if not has_guidelines:
            self.add_issue(
                'low',
                'NIS2 Art.21(2)(g): No secure coding guidelines',
                'No secure coding standards or contributing guidelines found. '
                'Developers lack documented security baseline for code contributions.',
                fix='Create CONTRIBUTING.md with secure coding rules: no hardcoded secrets, '
                    'input validation on all user data, dependency update policy, '
                    'and mandatory code review before merge.'
            )

    def _check_linting_configured(self):
        has_eslint = any(self.file_exists(p) for p in (
            'eslint.config.js',
            '.eslintrc.js',
            '.eslintrc.json',
            '.eslintrc.yaml',
            '.eslintrc.yml',
        ))
        if not has_eslint:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(g): No linting configuration found',
                'Static analysis (ESLint) is a basic hygiene control that catches '
                'security issues at development time. No ESLint config found.',
                fix='Run "npm init @eslint/config" to create an ESLint configuration '
                    'and add eslint-plugin-security for security-specific rules.'
            )

    def _check_precommit_hooks_configured(self):
        has_hooks = (
            self.file_exists('.husky/pre-commit')
            or self.file_exists('.husky/commit-msg')
            or self.file_exists('.pre-commit-config.yaml')
            or self.file_exists('lefthook.yml')
        )
        if not has_hooks:
            self.add_issue(
                'low',
                'NIS2 Art.21(2)(g): No pre-commit hooks configured',
                'No pre-commit hooks found. Hygiene checks (lint, secret scanning) '
                'are not enforced before code is committed.',
                fix='Configure Husky with lint-staged: run eslint and a secret scanner '
                    '(e.g. detect-secrets or trufflehog) before every commit.'
            )

    def _check_no_debug_code_in_production(self):
        """Check for console.log / debugger statements in non-test source files."""
        all_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        source_files = [
            f for f in all_files
            if '__tests__' not in str(f)
            and '.test.' not in f.name
            and '.spec.' not in f.name
        ]
        files_with_debug = []
        for f in source_files:
            content = self.read_file(f)
            if re.search(r'\bconsole\.(log|debug|warn)\b|\bdebugger\b', content):
                files_with_debug.append(str(f.relative_to(self.project_path)))
        if len(files_with_debug) > 3:
            self.add_issue(
                'low',
                'NIS2 Art.21(2)(g): Debug statements in production source files',
                f'console.log/debugger found in production source files: '
                f'{", ".join(files_with_debug[:3])}{"..." if len(files_with_debug) > 3 else ""}. '
                'Debug output can leak sensitive data and signals poor hygiene.',
                fix='Remove console.log/debugger from production code. '
                    'Add "no-console" to ESLint rules to prevent future occurrences.'
            )
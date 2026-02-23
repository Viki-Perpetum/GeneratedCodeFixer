"""
NIS2 Article 21(2)(h) - Cryptography & Data Protection

Requires: appropriate use of cryptography and encryption,
secure token storage, and no exposure of credentials.
"""
import json
import re
from ..base import BaseChecker


class Art21hChecker(BaseChecker):
    """NIS2 Art.21(2)(h) - Cryptography & Data Protection"""

    def run(self):
        self._check_env_file_not_committed()
        self._check_no_hardcoded_secrets_in_source()
        self._check_kong_yml_no_hardcoded_keys()
        self._check_env_example_exists()
        self._check_auth_tokens_not_in_localstorage()
        self._check_hsts_header_configured()
        self._check_csp_not_pointing_to_old_supabase_url()
        self._check_csp_no_unsafe_eval()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_env_file_not_committed(self):
        if not self.file_exists('.gitignore'):
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(h): No .gitignore found',
                'Without .gitignore, secrets in .env may be committed to version control.',
                fix='Create .gitignore and add .env to it immediately.'
            )
            return
        if '.env' not in self.read_file('.gitignore'):
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(h): .env not in .gitignore',
                '.env containing JWT_SECRET and DB passwords is not ignored by git.',
                file_path='.gitignore',
                fix='Add .env to .gitignore and rotate all secrets.'
            )

    def _check_no_hardcoded_secrets_in_source(self):
        patterns = [
            r'password\s*[:=]\s*["\'][^"\']{6,}["\']',
            r'secret\s*[:=]\s*["\'][^"\']{10,}["\']',
            r'api[_-]?key\s*[:=]\s*["\'][^"\']{10,}["\']',
            r'eyJ[A-Za-z0-9_-]{20,}',
        ]
        all_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        # Exclude test/spec files — mock tokens and fixtures are expected there
        source_files = [
            f for f in all_files
            if '__tests__' not in str(f)
            and '.test.' not in f.name
            and '.spec.' not in f.name
        ]
        for f in source_files:
            content = self.read_file(f)
            for pattern in patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    self.add_issue(
                        'critical',
                        'NIS2 Art.21(2)(h): Possible hardcoded secret in source',
                        f'Possible hardcoded secret found in {f.relative_to(self.project_path)}.',
                        file_path=str(f.relative_to(self.project_path)),
                        fix='Move all secrets to environment variables.'
                    )
                    return  # one issue is enough to flag the problem

    def _check_kong_yml_no_hardcoded_keys(self):
        kong = self.read_file('volumes/api/kong.yml')
        if not kong:
            return
        # Skip if kong.yml (or its parent directory) is listed in .gitignore —
        # local-only Supabase dev configs require literal JWT values and cannot
        # use env var substitution; flagging them as CRITICAL is a false positive.
        gitignore = self.read_file('.gitignore') or ''
        if any(pat in gitignore for pat in ('volumes/api/kong.yml', 'volumes/', 'kong.yml')):
            return
        jwt_count = len(re.findall(r'eyJ[A-Za-z0-9_-]{20,}', kong))
        if jwt_count:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(h): Hardcoded JWT tokens in kong.yml',
                f'Found {jwt_count} hardcoded JWT token(s) in kong.yml. '
                'These are visible in git history and compromise the entire auth system.',
                file_path='volumes/api/kong.yml',
                fix='Replace hardcoded keys with environment variable substitution: key: ${ANON_KEY}'
            )

    def _check_env_example_exists(self):
        if not self.file_exists('.env.example'):
            self.add_issue(
                'low',
                'NIS2 Art.21(2)(h): No .env.example found',
                'Developers have no reference for required environment variables.',
                fix='Create .env.example with placeholder values for all required secrets.'
            )

    def _check_auth_tokens_not_in_localstorage(self):
        client = self.read_file('src/integrations/supabase/client.ts')
        if not client:
            return
        if 'storage: localStorage' in client:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(h): Auth tokens stored in localStorage',
                'Tokens in localStorage are accessible via XSS. Use sessionStorage or httpOnly cookies.',
                file_path='src/integrations/supabase/client.ts',
                fix="Remove 'storage: localStorage' — Supabase defaults to sessionStorage which is safer."
            )

    def _check_hsts_header_configured(self):
        if not self.file_exists('staticwebapp.config.json'):
            return
        try:
            config = json.loads(self.read_file('staticwebapp.config.json'))
        except (json.JSONDecodeError, ValueError):
            return
        if 'Strict-Transport-Security' not in config.get('globalHeaders', {}):
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(h): Missing HSTS header',
                'Strict-Transport-Security not set. Prevents protocol downgrade attacks.',
                file_path='staticwebapp.config.json',
                fix='Add "Strict-Transport-Security": "max-age=31536000; includeSubDomains" to globalHeaders.'
            )

    def _check_csp_not_pointing_to_old_supabase_url(self):
        if not self.file_exists('staticwebapp.config.json'):
            return
        content = self.read_file('staticwebapp.config.json')
        if 'xzeacpojqyuxjckkjgcd.supabase.co' in content:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(h): CSP references stale Supabase URL',
                'Content-Security-Policy points to old Supabase cloud URL — CSP is effectively broken.',
                file_path='staticwebapp.config.json',
                fix='Update CSP to use VITE_SUPABASE_URL dynamically.'
            )

    def _check_csp_no_unsafe_eval(self):
        if not self.file_exists('staticwebapp.config.json'):
            return
        try:
            config = json.loads(self.read_file('staticwebapp.config.json'))
        except (json.JSONDecodeError, ValueError):
            return
        csp = config.get('globalHeaders', {}).get('content-security-policy', '')
        if csp and 'unsafe-eval' in csp:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(h): CSP contains unsafe-eval',
                "'unsafe-eval' in CSP allows arbitrary JavaScript execution via XSS.",
                file_path='staticwebapp.config.json',
                fix="Remove 'unsafe-eval' from Content-Security-Policy."
            )
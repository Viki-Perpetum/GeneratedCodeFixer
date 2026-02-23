"""
NIS2 Compliance Checker - Article 21 technical measures
Integrates with the main analyzer report (adds 'nis2' category).
"""
import json
import re
from .base import BaseChecker


class NIS2Checker(BaseChecker):
    """Checks NIS2 Article 21 compliance requirements"""

    def run(self):
        # Art.21(2)(h) - MFA & Authentication
        self._check_mfa()
        self._check_password_policy()
        self._check_email_autoconfirm()

        # Art.21(2)(j) - Audit Logging
        self._check_audit_implementation()
        self._check_audit_log_immutability()

        # Art.21(2)(f) - Cryptography
        self._check_env_committed()
        self._check_kong_hardcoded_keys()
        self._check_csp_stale_url()

        # Art.21(2)(e) - Network Security
        self._check_rate_limiting()
        self._check_db_port()
        self._check_api_anonymous_access()

        # Art.21(2)(a) - Risk Management
        self._check_security_policy_doc()
        self._check_dependabot()

        # Art.21(2)(b) - Incident Handling
        self._check_monitoring_installed()

        # Art.21(2)(c) - Business Continuity
        self._check_backup_strategy()

        # Art.21(2)(e) - Secure Development
        self._check_console_logs()

        return {
            'summary': self.get_summary(),
            'issues': self.issues
        }

    # ── Art.21(2)(h) MFA & Authentication ────────────────────────────────────

    def _check_mfa(self):
        auth = self.read_file('src/hooks/useAuth.tsx')
        if 'mfa' not in auth.lower() and 'enrollFactor' not in auth and 'totp' not in auth.lower():
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(h): No MFA implemented',
                'Multi-factor authentication is mandatory under NIS2. No TOTP or MFA challenge found.',
                file_path='src/hooks/useAuth.tsx',
                fix='Add supabase.auth.mfa.enroll() and challengeAndVerify() to the sign-in flow'
            )

    def _check_password_policy(self):
        auth_page = self.read_file('src/pages/Auth.tsx')
        lengths = re.findall(r'minLength[=\s{:]+["\']?(\d+)', auth_page)
        if not lengths or max(int(x) for x in lengths) < 12:
            current = max((int(x) for x in lengths), default=0)
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(h): Insufficient password minimum length',
                f'Password minLength is {current}, NIS2 requires at least 12 characters.',
                file_path='src/pages/Auth.tsx',
                fix='Set minLength={12} on password input and add Zod schema with complexity rules'
            )

    def _check_email_autoconfirm(self):
        dc = self.read_file('docker-compose.yml')
        if 'GOTRUE_MAILER_AUTOCONFIRM: "true"' in dc or "GOTRUE_MAILER_AUTOCONFIRM: 'true'" in dc:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(h): Email verification disabled',
                'GOTRUE_MAILER_AUTOCONFIRM is true — anyone can register without a valid email address.',
                file_path='docker-compose.yml',
                fix='Set GOTRUE_MAILER_AUTOCONFIRM: "false" and configure an email provider'
            )

    # ── Art.21(2)(j) Audit Logging ────────────────────────────────────────────

    def _check_audit_implementation(self):
        audit_writes = sum(
            1 for f in self.find_files('src/**/*.tsx') + self.find_files('src/**/*.ts')
            if 'audit_events' in self.read_file(f.relative_to(self.project_path))
            and '.insert(' in self.read_file(f.relative_to(self.project_path))
        )
        if audit_writes == 0:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): Audit log never written',
                'audit_events table exists in schema but no code inserts into it. '
                'NIS2 requires comprehensive event logging.',
                fix='Create an auditLog(action, entity, data) helper and call it on all mutations'
            )

    def _check_audit_log_immutability(self):
        schema = self.read_file('volumes/db/init/99-app-schema.sql')
        if schema and 'audit_events' in schema:
            # Check for UPDATE policy on audit_events
            audit_block = schema[schema.find('audit_events'):][:3000]
            if re.search(r'FOR UPDATE.*audit_events|audit_events.*FOR UPDATE', audit_block, re.IGNORECASE):
                self.add_issue(
                    'high',
                    'NIS2 Art.21(2)(j): Audit logs may be mutable',
                    'RLS policy may allow UPDATE on audit_events. Audit logs must be append-only.',
                    file_path='volumes/db/init/99-app-schema.sql',
                    fix='Remove any UPDATE/DELETE RLS policies from audit_events table'
                )

    # ── Art.21(2)(f) Cryptography ─────────────────────────────────────────────

    def _check_env_committed(self):
        if self.file_exists('.env'):
            gitignore = self.read_file('.gitignore')
            if '.env' not in gitignore:
                self.add_issue(
                    'critical',
                    'NIS2 Art.21(2)(f): Cryptographic secrets in version control',
                    '.env file with JWT_SECRET and DB password is not in .gitignore.',
                    file_path='.env',
                    fix='Add .env to .gitignore immediately and rotate all secrets'
                )

    def _check_kong_hardcoded_keys(self):
        kong = self.read_file('volumes/api/kong.yml')
        jwt_count = len(re.findall(r'eyJ[A-Za-z0-9_-]{20,}', kong))
        if jwt_count > 0:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(f): Hardcoded JWT tokens in kong.yml',
                f'Found {jwt_count} hardcoded JWT token(s) in kong.yml. '
                'These are committed to git and compromise the entire auth system.',
                file_path='volumes/api/kong.yml',
                fix='Replace hardcoded keys with environment variable substitution: key: ${ANON_KEY}'
            )

    def _check_csp_stale_url(self):
        if self.file_exists('staticwebapp.config.json'):
            content = self.read_file('staticwebapp.config.json')
            if 'xzeacpojqyuxjckkjgcd.supabase.co' in content:
                self.add_issue(
                    'medium',
                    'NIS2 Art.21(2)(f): CSP references stale Supabase URL',
                    'Content-Security-Policy points to old Supabase cloud URL '
                    'but project runs locally — CSP is effectively broken.',
                    file_path='staticwebapp.config.json',
                    fix='Update CSP to use the local Supabase URL or inject via environment variable'
                )

    # ── Art.21(2)(e) Network Security ─────────────────────────────────────────

    def _check_rate_limiting(self):
        kong = self.read_file('volumes/api/kong.yml')
        if kong and 'rate-limiting' not in kong and 'rate_limiting' not in kong:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(e): No rate limiting on API gateway',
                'Kong has no rate-limiting plugin configured. '
                'API is vulnerable to brute-force and denial-of-service attacks.',
                file_path='volumes/api/kong.yml',
                fix='Add rate-limiting plugin to Kong auth and rest service routes'
            )

    def _check_db_port(self):
        dc = self.read_file('docker-compose.yml')
        if '5432:5432' in dc:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(e): Database directly accessible',
                'PostgreSQL port 5432 exposed — allows bypassing the API gateway and all RLS policies.',
                file_path='docker-compose.yml',
                fix='Remove "5432:5432" port mapping from db service'
            )

    def _check_api_anonymous_access(self):
        if self.file_exists('staticwebapp.config.json'):
            content = self.read_file('staticwebapp.config.json')
            if '"anonymous"' in content and '/api/*' in content:
                self.add_issue(
                    'medium',
                    'NIS2 Art.21(2)(e): API routes allow anonymous access',
                    '/api/* route allows unauthenticated requests.',
                    file_path='staticwebapp.config.json',
                    fix='Restrict /api/* to "authenticated" role only'
                )

    # ── Art.21(2)(a) Risk Management ──────────────────────────────────────────

    def _check_security_policy_doc(self):
        has_policy = self.file_exists('SECURITY.md') or \
                     self.file_exists('docs/security-policy.md') or \
                     self.file_exists('docs/SECURITY.md')
        if not has_policy:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(a): No security policy document',
                'NIS2 requires a documented information security policy.',
                fix='Create SECURITY.md with security policies, incident reporting, and contacts'
            )

    def _check_dependabot(self):
        has_dependabot = self.file_exists('.github/dependabot.yml')
        if not has_dependabot:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(a): No automated dependency scanning',
                'No Dependabot or equivalent configured for vulnerability scanning.',
                fix='Create .github/dependabot.yml to auto-scan npm dependencies'
            )

    # ── Art.21(2)(b) Incident Handling ────────────────────────────────────────

    def _check_monitoring_installed(self):
        if self.file_exists('package.json'):
            try:
                pkg = json.loads(self.read_file('package.json'))
                deps = {**pkg.get('dependencies', {}), **pkg.get('devDependencies', {})}
                if not any(t in deps for t in ['@sentry/react', 'logrocket', '@datadog/browser-rum']):
                    self.add_issue(
                        'high',
                        'NIS2 Art.21(2)(b): No incident detection system',
                        'No error monitoring installed. Cannot detect or report security incidents.',
                        fix='Install @sentry/react for real-time error and incident monitoring'
                    )
            except json.JSONDecodeError:
                pass

    # ── Art.21(2)(c) Business Continuity ──────────────────────────────────────

    def _check_backup_strategy(self):
        dc = self.read_file('docker-compose.yml')
        has_backup = 'pg_dump' in dc or 'backup' in dc.lower() or 'wal-g' in dc.lower()
        if not has_backup:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(c): No database backup strategy',
                'No backup service or scheduled pg_dump found. '
                'Data loss would violate NIS2 business continuity requirements.',
                file_path='docker-compose.yml',
                fix='Add a backup service to docker-compose.yml with scheduled pg_dump to off-site storage'
            )

    # ── Art.21(2)(e) Secure Development ──────────────────────────────────────

    def _check_console_logs(self):
        console_log_files = []
        for ts_file in self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx'):
            content = self.read_file(ts_file.relative_to(self.project_path))
            if 'console.log' in content:
                console_log_files.append(str(ts_file.relative_to(self.project_path)))

        if console_log_files:
            self.add_issue(
                'low',
                f'NIS2 Art.21(2)(e): {len(console_log_files)} file(s) with console.log',
                'console.log may expose sensitive data in browser DevTools in production.',
                fix='Remove all console.log statements before production deployment'
            )

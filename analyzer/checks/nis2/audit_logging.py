"""
NIS2 Supplementary - Audit Logging & Monitoring

Practical checks for audit trail completeness, integrity, retention,
and real-time monitoring. Spans NIS2 Art.21(2)(b) incident handling
and Art.21(2)(a) risk management requirements.
"""
import json
import re
from ..base import BaseChecker


class AuditLoggingChecker(BaseChecker):
    """NIS2 Supplementary - Audit Logging & Monitoring"""

    def run(self):
        self._check_audit_logs_migration()
        self._check_audit_events_table_written()
        self._check_login_events_audited()
        self._check_logout_events_audited()
        self._check_failed_login_audited()
        self._check_data_mutations_audited()
        self._check_audit_log_immutable()
        self._check_audit_log_retention_policy()
        self._check_audit_log_export_functional()
        self._check_error_monitoring_configured()
        self._check_security_event_alerting()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _all_src(self):
        files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        return '\n'.join(self.read_file(f) for f in files)

    # ── Database migration ────────────────────────────────────────────────────

    def _check_audit_logs_migration(self):
        """The audit_events table must exist as a migration/schema file."""
        # Check Supabase migrations directory
        migration_files = self.find_files('supabase/migrations/*.sql')
        has_migration = any(
            'audit' in f.read_text(encoding='utf-8', errors='replace').lower()
            for f in migration_files
        ) if migration_files else False

        # Also accept it in the legacy init schema path
        schema = self.read_file('volumes/db/init/99-app-schema.sql')
        has_schema = 'audit_events' in schema if schema else False

        if not has_migration and not has_schema:
            self.add_issue(
                'critical',
                'NIS2 Audit: audit_events table not defined in migrations',
                'No SQL migration defining the audit_events table found in supabase/migrations/. '
                'Without the table the audit logging calls in useAuth.tsx will silently fail. '
                'The fixer will generate the migration file.',
                fix='Generate supabase/migrations/<timestamp>_create_audit_logs.sql',
                manual_steps=(
                    '1. Apply the migration so the table actually exists in your database:\n'
                    '   • Local Supabase: npx supabase db push  (or supabase db push)\n'
                    '   • Supabase cloud: Dashboard → SQL Editor → paste the migration SQL and run it\n'
                    '   • Local Docker stack: connect to the DB and run the SQL file manually:\n'
                    '     docker exec -i project1-db psql -U postgres < supabase/migrations/*_create_audit_logs.sql'
                )
            )

    # ── Audit Events Written ──────────────────────────────────────────────────

    def _check_audit_events_table_written(self):
        content = self._all_src()
        if not ('audit_events' in content and '.insert(' in content):
            self.add_issue(
                'critical',
                'NIS2 Audit: Audit log never written',
                'No code inserts into audit_events. The fixer adds auth-event logging to useAuth.tsx '
                'but you must apply the DB migration so the table exists first.',
                fix='Create an auditLog(action, entity, data) helper and call it on all mutations.',
                manual_steps=(
                    '1. Apply the audit_events migration to your database (see migration issue)\n'
                    '2. For data mutations (not just auth): wrap .insert()/.update()/.delete() '
                    'calls with auditLog() in your service/hook files'
                )
            )

    def _check_login_events_audited(self):
        auth = self.read_file('src/hooks/useAuth.tsx')
        has_audit = 'audit_events' in auth and ('signIn' in auth or 'login' in auth.lower())
        if not has_audit:
            self.add_issue(
                'high',
                'NIS2 Audit: Login events not recorded in audit log',
                'Successful logins must create an audit_events record. '
                'The fixer will add this to useAuth.tsx — but the DB table must exist first.',
                file_path='src/hooks/useAuth.tsx',
                fix="After signInWithPassword(), insert audit_events row with action='login'.",
                manual_steps='Apply the audit_events migration before testing (see migration issue above)'
            )

    def _check_logout_events_audited(self):
        auth = self.read_file('src/hooks/useAuth.tsx')
        has_audit = 'audit_events' in auth and 'signOut' in auth
        if not has_audit:
            self.add_issue(
                'high',
                'NIS2 Audit: Logout events not recorded in audit log',
                'Every logout must create an audit_events record.',
                file_path='src/hooks/useAuth.tsx',
                fix="Before supabase.auth.signOut(), insert audit_events row with action='logout'.",
                manual_steps='Apply the audit_events migration before testing (see migration issue above)'
            )

    def _check_failed_login_audited(self):
        auth = self.read_file('src/hooks/useAuth.tsx')
        has_failed = (
            ('error' in auth.lower() and 'audit_events' in auth)
            or 'login_failed' in auth
            or 'failed_login' in auth
        )
        if not has_failed:
            self.add_issue(
                'high',
                'NIS2 Audit: Failed login attempts not logged',
                'Failed login attempts must be logged for security incident detection.',
                file_path='src/hooks/useAuth.tsx',
                fix="When signIn returns an error, record a failed_login audit event."
            )

    def _check_data_mutations_audited(self):
        content = self._all_src()
        mutations = len(re.findall(r'\.(insert|update|delete)\(', content))
        audit_writes = content.count('audit_events')
        if audit_writes == 0:
            self.add_issue(
                'critical',
                f'NIS2 Audit: {mutations} mutation(s) but 0 audit log writes',
                'Every .insert()/.update()/.delete() on sensitive tables must create an audit_events record.',
                fix='Add audit logging to all database mutations.'
            )

    # ── Audit Log Integrity ───────────────────────────────────────────────────

    def _check_audit_log_immutable(self):
        schema_path = self.project_path / 'volumes' / 'db' / 'init' / '99-app-schema.sql'
        if not schema_path.exists():
            return
        schema = schema_path.read_text(encoding='utf-8')
        if 'audit_events' not in schema:
            return

        schema_upper = schema.upper()

        # Pass if there's already an immutability trigger (RAISE EXCEPTION on UPDATE/DELETE)
        has_immutability_trigger = (
            'RAISE EXCEPTION' in schema_upper and
            ('BEFORE UPDATE' in schema_upper or 'BEFORE DELETE' in schema_upper)
        )
        if has_immutability_trigger:
            return

        idx = schema.find('audit_events')
        audit_section = schema[idx:idx + 3000].upper()
        has_rls_update = 'FOR UPDATE' in audit_section or 'FOR DELETE' in audit_section
        if has_rls_update:
            self.add_issue(
                'high',
                'NIS2 Audit: Audit logs may be mutable',
                'RLS policy on audit_events allows UPDATE or DELETE. Audit logs must be append-only.',
                file_path='volumes/db/init/99-app-schema.sql',
                fix='Remove UPDATE/DELETE RLS policies and add a BEFORE UPDATE OR DELETE trigger that raises an exception.'
            )

    def _check_audit_log_retention_policy(self):
        schema_path = self.project_path / 'volumes' / 'db' / 'init' / '99-app-schema.sql'
        if not schema_path.exists():
            return
        schema = schema_path.read_text(encoding='utf-8').lower()
        has_retention = any(k in schema for k in ('retention', 'expire', 'partition', 'pg_cron'))
        if not has_retention:
            self.add_issue(
                'medium',
                'NIS2 Audit: No audit log retention policy',
                'No log retention policy found. NIS2 requires minimum 12 months of audit log retention.',
                file_path='volumes/db/init/99-app-schema.sql',
                fix='Implement a retention policy: retain 12 months, archive after using pg_cron or partitioning.'
            )

    # ── Audit Log Export ──────────────────────────────────────────────────────

    def _check_audit_log_export_functional(self):
        audit_page = self.read_file('src/pages/admin/AuditLog.tsx')
        if not audit_page:
            return
        has_export_ui = (
            any(k in audit_page.lower() for k in ('export', 'csv', 'download'))
            and 'onClick' in audit_page
        )
        has_export_logic = any(k in audit_page for k in ('Blob', 'URL.createObjectURL', 'application/csv', 'text/csv'))
        if has_export_ui and not has_export_logic:
            self.add_issue(
                'medium',
                'NIS2 Audit: Audit log export button has no implementation',
                'Export CSV button exists but no actual download logic (Blob/createObjectURL) found.',
                file_path='src/pages/admin/AuditLog.tsx',
                fix='Implement CSV download using Blob and URL.createObjectURL.'
            )

    # ── Monitoring ────────────────────────────────────────────────────────────

    def _check_error_monitoring_configured(self):
        if not self.file_exists('package.json'):
            return
        try:
            pkg = json.loads(self.read_file('package.json'))
            deps = {**pkg.get('dependencies', {}), **pkg.get('devDependencies', {})}
            if not any(t in deps for t in ['@sentry/react', 'logrocket', '@datadog/browser-rum']):
                self.add_issue(
                    'high',
                    'NIS2 Audit: No real-time monitoring service',
                    'No error monitoring service configured. Real-time incident detection is required.',
                    fix='Install Sentry: npm install @sentry/react @sentry/vite-plugin'
                )
        except (json.JSONDecodeError, KeyError):
            pass

    def _check_security_event_alerting(self):
        content = self._all_src()
        has_alerting = any(k in content.lower() for k in ('webhook', 'alert', 'notify', 'sentry'))
        if not has_alerting:
            self.add_issue(
                'medium',
                'NIS2 Audit: No security event alerting mechanism',
                'Critical security events must trigger alerts, not just be silently logged.',
                fix='Configure Sentry alerts or webhook notifications for critical security events.'
            )
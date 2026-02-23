"""Audit logging checker - analyzes audit trail implementation"""
from .base import BaseChecker


class AuditChecker(BaseChecker):
    """Checks for audit logging and monitoring"""

    def run(self):
        """Run all audit checks"""
        self.check_audit_implementation()
        self.check_monitoring()
        self.check_console_logs()

        return {
            'summary': self.get_summary(),
            'issues': self.issues
        }

    def check_audit_implementation(self):
        """Check if audit logging is actually implemented"""
        has_audit_page = self.file_exists('src/pages/admin/AuditLog.tsx')

        if has_audit_page:
            # Check if audit events are actually created
            audit_writes = 0

            for ts_file in self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx'):
                content = self.read_file(ts_file.relative_to(self.project_path))

                if 'audit_events' in content and '.insert(' in content:
                    audit_writes += 1

            if audit_writes == 0:
                self.add_issue(
                    'high',
                    'Audit logging UI exists but not implemented',
                    'Audit log page exists but no code actually writes audit events.',
                    fix='Create audit logger middleware to track all mutations'
                )
        else:
            self.add_issue(
                'medium',
                'No audit logging system',
                'No audit logging implementation found.',
                fix='Implement audit logging for NIS2 compliance'
            )

        # Check for critical events being logged
        auth_file = 'src/hooks/useAuth.tsx'
        if self.file_exists(auth_file):
            content = self.read_file(auth_file)

            # Check if login/logout events are logged
            if 'signIn' in content and 'audit_events' not in content:
                self.add_issue(
                    'high',
                    'Login events not audited',
                    'User logins/logouts are not being logged to audit trail.',
                    file_path=auth_file,
                    fix='Add audit event creation on signIn/signOut'
                )

    def check_monitoring(self):
        """Check for error monitoring and analytics"""
        monitoring_tools = ['sentry', '@sentry/react', 'logrocket', 'datadog']

        if self.file_exists('package.json'):
            import json
            content = self.read_file('package.json')
            pkg = json.loads(content)

            deps = {**pkg.get('dependencies', {}), **pkg.get('devDependencies', {})}

            has_monitoring = any(tool in deps for tool in monitoring_tools)

            if not has_monitoring:
                self.add_issue(
                    'medium',
                    'No error monitoring service',
                    'No error monitoring tool (Sentry, LogRocket) configured. Production errors will go unnoticed.',
                    fix='Install Sentry: npm install @sentry/react'
                )

    def check_console_logs(self):
        """Check for console.log statements (should not be in production)"""
        console_logs = []

        for ts_file in self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx'):
            content = self.read_file(ts_file.relative_to(self.project_path))

            if 'console.log' in content:
                count = content.count('console.log')
                console_logs.append((str(ts_file.relative_to(self.project_path)), count))

        if console_logs:
            total = sum(c for _, c in console_logs)
            self.add_issue(
                'low',
                f'{total} console.log statements found',
                'Console statements should be removed in production. May leak sensitive data.',
                fix='Remove console.log or use proper logging service'
            )

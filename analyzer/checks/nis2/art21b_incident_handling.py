"""
NIS2 Article 21(2)(b) - Incident Handling

Requires: procedures for detecting, reporting, and responding to
cybersecurity incidents. NIS2 mandates reporting significant incidents
within 24 hours (early warning) and 72 hours (full report).
"""
import json
from ..base import BaseChecker


class Art21bChecker(BaseChecker):
    """NIS2 Art.21(2)(b) - Incident Handling"""

    def run(self):
        self._check_error_monitoring_installed()
        self._check_sentry_initialised_in_app()
        self._check_incident_response_procedure_documented()
        self._check_unhandled_errors_caught_globally()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_error_monitoring_installed(self):
        if not self.file_exists('package.json'):
            return
        try:
            pkg = json.loads(self.read_file('package.json'))
            deps = {**pkg.get('dependencies', {}), **pkg.get('devDependencies', {})}
            if not any(t in deps for t in ['@sentry/react', 'logrocket', '@datadog/browser-rum']):
                self.add_issue(
                    'high',
                    'NIS2 Art.21(2)(b): No incident detection system',
                    'No error monitoring tool installed. Cannot detect or report security incidents.',
                    fix='Install @sentry/react for real-time error and incident monitoring.'
                )
        except (json.JSONDecodeError, KeyError):
            pass

    def _check_sentry_initialised_in_app(self):
        main = self.read_file('src/main.tsx')
        if not main:
            return
        has_init = 'Sentry.init' in main or ('init(' in main and 'sentry' in main.lower())
        if not has_init:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(b): Sentry not initialised in main.tsx',
                'Sentry (or equivalent) must be initialised at application startup.',
                file_path='src/main.tsx',
                fix='Add Sentry.init({ dsn: import.meta.env.VITE_SENTRY_DSN }) to src/main.tsx.'
            )

    def _check_incident_response_procedure_documented(self):
        candidates = [
            'SECURITY.md',
            'docs/incident-response.md',
            'docs/INCIDENT_RESPONSE.md',
        ]
        found_path = next((c for c in candidates if self.file_exists(c)), None)
        if not found_path:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(b): No incident response procedure documented',
                'NIS2 requires a documented incident response procedure including NIS2 reporting timeframes.',
                fix='Create docs/incident-response.md with detection, escalation, and 24h/72h reporting steps.'
            )
            return
        content = self.read_file(found_path).lower()
        if not any(k in content for k in ('24 hour', '72 hour', 'report')):
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(b): Incident response doc missing reporting timeframes',
                'Incident response document does not mention NIS2 reporting timeframes (24h / 72h).',
                file_path=found_path,
                fix='Add NIS2 early warning (24h) and full incident report (72h) deadlines.'
            )

    def _check_unhandled_errors_caught_globally(self):
        src_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        combined = '\n'.join(self.read_file(f) for f in src_files)
        has_handler = (
            'window.onerror' in combined
            or 'unhandledrejection' in combined
            or 'ErrorBoundary' in combined
        )
        if not has_handler:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(b): No global error handler',
                'No global error handler found. Unhandled errors and promise rejections go undetected.',
                fix='Add an ErrorBoundary component and window.addEventListener("unhandledrejection", ...) '
                    'to capture all errors for incident detection.'
            )

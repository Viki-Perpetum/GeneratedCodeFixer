"""
NIS2 Article 21(2)(f) - Effectiveness Assessment of Cybersecurity Measures

Requires: policies and procedures to assess the effectiveness of cybersecurity
risk-management measures, including regular audits, penetration testing,
security metrics/KPIs, and review cycles for security controls.
"""
from ..base import BaseChecker


class Art21fChecker(BaseChecker):
    """NIS2 Art.21(2)(f) - Effectiveness Assessment"""

    def run(self):
        self._check_security_audit_documented()
        self._check_pentest_documented()
        self._check_ci_security_gates_present()
        self._check_security_metrics_defined()
        self._check_review_cycle_documented()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_security_audit_documented(self):
        has_audit_doc = any(self.file_exists(p) for p in (
            'docs/security-audit.md',
            'docs/security-review.md',
            'docs/audit-report.md',
            'SECURITY_AUDIT.md',
        ))
        if not has_audit_doc:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(f): No security audit documentation',
                'NIS2 requires documented, periodic assessment of cybersecurity measure '
                'effectiveness. No security audit record found.',
                fix='Create docs/security-audit.md recording the last security review: '
                    'date, scope, findings, and remediation status.'
            )

    def _check_pentest_documented(self):
        has_pentest = any(self.file_exists(p) for p in (
            'docs/pentest.md',
            'docs/penetration-test.md',
            'docs/pentest-report.md',
            'PENTEST.md',
        ))
        if not has_pentest:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(f): No penetration testing record',
                'No evidence of penetration testing found. NIS2 expects regular '
                'vulnerability testing of critical systems.',
                fix='Create docs/pentest.md with the date, scope, methodology, findings, '
                    'and remediation plan of the most recent penetration test.'
            )

    def _check_ci_security_gates_present(self):
        """Check that CI enforces security gates (failing builds on high vulns)."""
        workflow_dir = self.project_path / '.github' / 'workflows'
        if not workflow_dir.exists():
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(f): No CI/CD security gates',
                'No GitHub Actions workflows found. Automated effectiveness checks '
                '(lint, audit, SAST) cannot run on every change.',
                fix='Add .github/workflows/security.yml with npm audit --audit-level=high '
                    'and CodeQL analysis to enforce security gates on every PR.'
            )
            return

        has_security_gate = False
        for wf in workflow_dir.glob('*.yml'):
            content = wf.read_text(encoding='utf-8').lower()
            if any(k in content for k in ('audit', 'codeql', 'snyk', 'semgrep', 'trivy')):
                has_security_gate = True
                break
        if not has_security_gate:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(f): CI pipelines have no security effectiveness checks',
                'Workflows exist but none enforce security scanning. Vulnerabilities can '
                'be merged without automated detection.',
                fix='Add "npm audit --audit-level=high" or CodeQL to an existing workflow.'
            )

    def _check_security_metrics_defined(self):
        has_metrics = any(self.file_exists(p) for p in (
            'docs/security-metrics.md',
            'docs/kpis.md',
            'docs/security-kpis.md',
            'docs/security-dashboard.md',
        ))
        if not has_metrics:
            self.add_issue(
                'low',
                'NIS2 Art.21(2)(f): No security metrics or KPIs defined',
                'No security KPI document found. NIS2 expects measurable effectiveness '
                'indicators (e.g. mean-time-to-detect, open critical issues, patch lag).',
                fix='Create docs/security-metrics.md defining KPIs such as: '
                    'MTTD (mean time to detect), MTTR (mean time to remediate), '
                    'open critical vulnerabilities, and patch cadence targets.'
            )

    def _check_review_cycle_documented(self):
        has_review_cycle = any(self.file_exists(p) for p in (
            'docs/security-review-cycle.md',
            'docs/review-schedule.md',
            'docs/security-roadmap.md',
        ))
        # Also accept if SECURITY.md mentions review cadence
        security_md = self.read_file('SECURITY.md')
        mentions_review = any(k in security_md.lower() for k in (
            'annually', 'quarterly', 'review cycle', 'scheduled review', 'every year'
        ))
        if not has_review_cycle and not mentions_review:
            self.add_issue(
                'low',
                'NIS2 Art.21(2)(f): No security review cycle defined',
                'No documented schedule for reviewing cybersecurity controls. '
                'NIS2 requires periodic re-assessment of security measures.',
                fix='Add a "## Review Schedule" section to SECURITY.md specifying: '
                    'annual full security review, quarterly vulnerability scan review, '
                    'and continuous monitoring via CI/CD.'
            )
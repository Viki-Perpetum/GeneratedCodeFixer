"""
NIS2 Article 21(2)(a) - Risk Analysis & Information System Security Policies

Requires: documented risk analysis, security policies, and systematic
vulnerability management.
"""
from ..base import BaseChecker


class Art21aChecker(BaseChecker):
    """NIS2 Art.21(2)(a) - Risk Management & Security Policies"""

    def run(self):
        self._check_security_policy_exists()
        self._check_vulnerability_disclosure_policy()
        self._check_risk_analysis_documented()
        self._check_dependabot_or_dependency_scanning()
        self._check_sbom_or_lockfile_present()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_security_policy_exists(self):
        candidates = [
            'SECURITY.md',
            'docs/security-policy.md',
            'docs/SECURITY.md',
            'security/policy.md',
        ]
        if not any(self.file_exists(c) for c in candidates):
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(a): No security policy document',
                'NIS2 requires a documented information security policy.',
                fix='Create SECURITY.md describing access control, incident response, and acceptable use.'
            )

    def _check_vulnerability_disclosure_policy(self):
        if not self.file_exists('SECURITY.md'):
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(a): No vulnerability disclosure policy',
                'SECURITY.md not found — required for vulnerability disclosure procedure.',
                fix='Create SECURITY.md with a responsible disclosure section.'
            )
            return
        content = self.read_file('SECURITY.md').lower()
        if not any(k in content for k in ('vulnerabilit', 'disclosure', 'report')):
            self.add_issue(
                'low',
                'NIS2 Art.21(2)(a): SECURITY.md lacks disclosure procedure',
                'SECURITY.md exists but contains no vulnerability disclosure procedure.',
                file_path='SECURITY.md',
                fix='Add a "Reporting a Vulnerability" section to SECURITY.md.'
            )

    def _check_risk_analysis_documented(self):
        """NIS2 requires a formal risk analysis: assets, threats, likelihood/impact, mitigations."""
        dedicated = [
            'docs/risk-analysis.md',
            'docs/risk-management.md',
            'docs/threats.md',
            'RISK_ANALYSIS.md',
            'RISK.md',
        ]
        has_dedicated = any(self.file_exists(c) for c in dedicated)

        # Also accept SECURITY.md that covers risk analysis content
        security_content = self.read_file('SECURITY.md').lower()
        has_in_security = any(k in security_content for k in (
            'risk', 'threat model', 'threat analysis', 'asset',
        ))

        if not has_dedicated and not has_in_security:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(a): No documented risk analysis',
                'NIS2 Art.21(2)(a) requires a formal risk analysis identifying assets at risk, '
                'threats, likelihood/impact ratings, and mitigations. No risk analysis document found.',
                fix='Create docs/risk-analysis.md identifying: key assets (database, user data, '
                    'auth system), threats (data breach, service outage, account takeover), '
                    'their likelihood and impact, and the mitigations in place for each.'
            )

    def _check_dependabot_or_dependency_scanning(self):
        if self.file_exists('.github/dependabot.yml'):
            return
        workflow_dir = self.project_path / '.github' / 'workflows'
        if workflow_dir.exists():
            for wf in workflow_dir.glob('*.yml'):
                if 'audit' in wf.read_text(encoding='utf-8').lower():
                    return
        self.add_issue(
            'medium',
            'NIS2 Art.21(2)(a): No automated dependency vulnerability scanning',
            'No Dependabot or npm audit in CI configured.',
            fix='Create .github/dependabot.yml or add "npm audit --audit-level=high" to CI workflow.'
        )

    def _check_sbom_or_lockfile_present(self):
        lockfiles = [
            'package-lock.json',
            'yarn.lock',
            'bun.lockb',
            'pnpm-lock.yaml',
        ]
        if not any(self.file_exists(lf) for lf in lockfiles):
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(a): No dependency lockfile found',
                'A lockfile is required for supply chain integrity.',
                fix='Commit package-lock.json, yarn.lock, or bun.lockb to version control.'
            )

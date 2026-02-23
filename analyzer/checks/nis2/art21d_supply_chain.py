"""
NIS2 Article 21(2)(d) - Supply Chain Security

Requires: security requirements for direct suppliers and service providers,
assessment of supplier security posture, third-party risk management
(npm packages, Supabase, Azure), and Software Bill of Materials (SBOM).
"""
import json
import re
from ..base import BaseChecker


class Art21dChecker(BaseChecker):
    """NIS2 Art.21(2)(d) - Supply Chain Security"""

    def run(self):
        self._check_lockfile_present()
        self._check_dependencies_pinned()
        self._check_no_critically_outdated_packages()
        self._check_sbom_or_vendor_policy_exists()
        self._check_third_party_services_documented()
        self._check_npmrc_security_settings()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_lockfile_present(self):
        has_lock = (
            self.file_exists('package-lock.json')
            or self.file_exists('yarn.lock')
            or self.file_exists('pnpm-lock.yaml')
        )
        if not has_lock:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(d): No dependency lockfile found',
                'Without a lockfile (package-lock.json / yarn.lock), dependency versions are not '
                'pinned and supply chain attacks via version drift are possible.',
                fix='Run "npm install" to generate package-lock.json and commit it to version control.'
            )

    def _check_dependencies_pinned(self):
        if not self.file_exists('package.json'):
            return
        try:
            pkg = json.loads(self.read_file('package.json'))
        except (json.JSONDecodeError, ValueError):
            return
        all_deps = {
            **pkg.get('dependencies', {}),
            **pkg.get('devDependencies', {}),
        }
        unpinned = [
            dep for dep, ver in all_deps.items()
            if isinstance(ver, str) and ver.startswith(('*', 'latest', 'x'))
        ]
        if unpinned:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(d): Unpinned dependencies detected',
                f'{len(unpinned)} package(s) use wildcard versions (*,latest): '
                f'{", ".join(unpinned[:5])}{"..." if len(unpinned) > 5 else ""}. '
                'Unpinned deps allow silent supply chain changes.',
                fix='Replace * and "latest" with specific version numbers in package.json.'
            )

    def _check_no_critically_outdated_packages(self):
        """Check for an npm audit step in scripts or CI workflows."""
        if not self.file_exists('package.json'):
            return
        try:
            pkg = json.loads(self.read_file('package.json'))
        except (json.JSONDecodeError, ValueError):
            return
        deps = {**pkg.get('dependencies', {}), **pkg.get('devDependencies', {})}
        if len(deps) <= 10:
            return

        # Accept any npm script that runs npm audit (e.g. "audit:deps", "ci:security")
        # NOTE: intentionally excludes prepare/preinstall — running audit there blocks npm install
        scripts = pkg.get('scripts', {})
        has_audit_script = any(
            'npm audit' in (v or '') for k, v in scripts.items()
            if k not in ('prepare', 'preinstall')
        )

        # Also accept a CI workflow that runs npm audit
        has_ci_audit = False
        workflow_dir = self.project_path / '.github' / 'workflows'
        if workflow_dir.exists():
            for wf in workflow_dir.glob('*.yml'):
                try:
                    content = wf.read_text(encoding='utf-8').lower()
                    if 'npm audit' in content or 'audit --audit-level' in content:
                        has_ci_audit = True
                        break
                except OSError:
                    pass

        if not has_audit_script and not has_ci_audit:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(d): No automated dependency audit configured',
                'No npm audit step found in package.json scripts or CI workflows. '
                'Vulnerable packages may go undetected.',
                fix='Add an "audit:deps": "npm audit --audit-level=high" script to package.json '
                    'and call it from your CI pipeline.'
            )

    def _check_sbom_or_vendor_policy_exists(self):
        has_sbom = (
            self.file_exists('sbom.json')
            or self.file_exists('sbom.xml')
            or self.file_exists('bom.json')
            or self.file_exists('bom.xml')
            or self.file_exists('.cdxgen.json')
        )
        has_vendor_policy = (
            self.file_exists('docs/vendor-security.md')
            or self.file_exists('docs/third-party-risk.md')
            or self.file_exists('docs/supply-chain.md')
            or self.file_exists('VENDORS.md')
        )
        if not has_sbom and not has_vendor_policy:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(d): No SBOM or vendor security policy',
                'NIS2 requires documenting and assessing the security posture of third-party '
                'suppliers (npm packages, Supabase, Azure). No SBOM or vendor policy found.',
                fix='Generate an SBOM with: npx @cyclonedx/cyclonedx-npm --output-file sbom.json '
                    'OR create docs/vendor-security.md listing critical third-party services '
                    'and their security assessments.'
            )

    def _check_third_party_services_documented(self):
        """Check that key third-party integrations (Supabase, Sentry, Azure) are acknowledged."""
        if not self.file_exists('package.json'):
            return
        try:
            pkg = json.loads(self.read_file('package.json'))
        except (json.JSONDecodeError, ValueError):
            return
        deps = {**pkg.get('dependencies', {}), **pkg.get('devDependencies', {})}
        third_parties = [d for d in deps if any(
            vendor in d for vendor in ('@supabase', '@sentry', '@azure', '@datadog', 'firebase')
        )]
        if not third_parties:
            return
        # Check if any risk management doc exists
        has_risk_doc = any(self.file_exists(p) for p in (
            'docs/vendor-security.md', 'docs/third-party-risk.md',
            'docs/supply-chain.md', 'VENDORS.md', 'SECURITY.md',
        ))
        if not has_risk_doc:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(d): Third-party services not assessed',
                f'Project uses critical third-party services ({", ".join(third_parties[:3])}) '
                'but no vendor risk assessment document exists.',
                fix='Create docs/vendor-security.md documenting each third-party service, '
                    'its data access, SLA, and security certifications (SOC2, ISO27001).'
            )

    def _check_npmrc_security_settings(self):
        npmrc = self.read_file('.npmrc')
        if not npmrc:
            return
        # Warn if registry is set to a non-standard source without audit configuration
        custom_registry = re.search(r'^registry\s*=\s*(?!https://registry\.npmjs\.org)', npmrc, re.MULTILINE)
        if custom_registry:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(d): Custom npm registry configured',
                'A non-default npm registry is configured in .npmrc. Ensure this registry '
                'performs malware scanning and is under organisational control.',
                fix='Document the custom registry security controls in docs/vendor-security.md '
                    'and ensure it has npm audit compatibility enabled.'
            )
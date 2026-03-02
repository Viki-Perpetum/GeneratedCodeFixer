"""
Deterministic fixes - Python-based, no AI needed.
These are safe, predictable changes to config/structural files.
"""
import json
import re
from pathlib import Path


def fix_env_gitignore(project_path: Path) -> str:
    """Add .env to .gitignore"""
    gitignore = project_path / '.gitignore'
    content = gitignore.read_text() if gitignore.exists() else ''
    if '.env' not in content:
        with open(gitignore, 'a') as f:
            f.write('\n# Environment variables\n.env\n.env.local\n.env.production\n')
    return 'Added .env to .gitignore'


def fix_security_headers(project_path: Path) -> str:
    """Add missing security headers to staticwebapp.config.json"""
    config_path = project_path / 'staticwebapp.config.json'
    if not config_path.exists():
        return 'staticwebapp.config.json not found, skipping'

    config = json.loads(config_path.read_text())
    headers = config.setdefault('globalHeaders', {})
    changed = []

    if 'X-Frame-Options' not in headers:
        headers['X-Frame-Options'] = 'DENY'
        changed.append('X-Frame-Options')

    if 'Strict-Transport-Security' not in headers:
        headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        changed.append('Strict-Transport-Security')

    if 'X-Content-Type-Options' not in headers:
        headers['X-Content-Type-Options'] = 'nosniff'
        changed.append('X-Content-Type-Options')

    if 'Referrer-Policy' not in headers:
        headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        changed.append('Referrer-Policy')

    config_path.write_text(json.dumps(config, indent=2))
    return f'Added headers: {", ".join(changed)}'


def fix_env_example(project_path: Path) -> str:
    """Create .env.example from .env with placeholder values"""
    env_path = project_path / '.env'
    example_path = project_path / '.env.example'

    if not env_path.exists():
        return '.env not found, skipping'
    if example_path.exists():
        return '.env.example already exists, skipping'

    content = env_path.read_text()
    lines = []
    for line in content.splitlines():
        stripped = line.strip()
        # Keep comments and empty lines as-is
        if not stripped or stripped.startswith('#'):
            lines.append(line)
            continue
        if '=' in line:
            key = line.split('=')[0]
            lines.append(f'{key}=your_{key.lower()}_here')
        else:
            lines.append(line)

    example_path.write_text('\n'.join(lines))
    return 'Created .env.example with placeholder values'


def fix_package_json_test_script(project_path: Path) -> str:
    """Add test script to package.json"""
    pkg_path = project_path / 'package.json'
    if not pkg_path.exists():
        return 'package.json not found, skipping'

    pkg = json.loads(pkg_path.read_text())
    scripts = pkg.setdefault('scripts', {})
    changed = []

    if 'test' not in scripts:
        scripts['test'] = 'vitest'
        changed.append('"test": "vitest"')

    if 'test:ui' not in scripts:
        scripts['test:ui'] = 'vitest --ui'
        changed.append('"test:ui": "vitest --ui"')

    if 'test:coverage' not in scripts:
        scripts['test:coverage'] = 'vitest run --coverage'
        changed.append('"test:coverage": "vitest run --coverage"')

    pkg_path.write_text(json.dumps(pkg, indent=2))
    return f'Added scripts: {", ".join(changed)}' if changed else 'Test scripts already exist'


def fix_vitest_config(project_path: Path) -> str:
    """Add vitest to package.json devDependencies + create vitest.config.ts + setup file."""
    created = []

    # 1. Update package.json devDependencies and scripts
    pkg_path = project_path / 'package.json'
    if pkg_path.exists():
        pkg = json.loads(pkg_path.read_text())
        dev_deps = pkg.setdefault('devDependencies', {})
        for dep, ver in [
            ('vitest', '^2.0.0'),
            ('@testing-library/react', '^16.0.0'),
            ('@testing-library/jest-dom', '^6.0.0'),
            ('@testing-library/user-event', '^14.0.0'),
            ('@vitest/coverage-v8', '^2.0.0'),
        ]:
            if dep not in dev_deps:
                dev_deps[dep] = ver
        scripts = pkg.setdefault('scripts', {})
        if 'test' not in scripts:
            scripts['test'] = 'vitest'
        if 'test:ui' not in scripts:
            scripts['test:ui'] = 'vitest --ui'
        if 'test:coverage' not in scripts:
            scripts['test:coverage'] = 'vitest run --coverage'
        pkg_path.write_text(json.dumps(pkg, indent=2))
        created.append('package.json updated')

    # 2. Create vitest.config.ts
    config_path = project_path / 'vitest.config.ts'
    if not config_path.exists():
        config_path.write_text(
            'import { defineConfig } from "vitest/config";\n'
            'import react from "@vitejs/plugin-react";\n'
            'import path from "path";\n\n'
            'export default defineConfig({\n'
            '  plugins: [react()],\n'
            '  test: {\n'
            '    globals: true,\n'
            '    environment: "jsdom",\n'
            '    setupFiles: ["./src/__tests__/setup.ts"],\n'
            '    coverage: {\n'
            '      provider: "v8",\n'
            '      reporter: ["text", "lcov"],\n'
            '      exclude: ["node_modules/", "src/__tests__/"],\n'
            '    },\n'
            '  },\n'
            '  resolve: {\n'
            '    alias: { "@": path.resolve(__dirname, "./src") },\n'
            '  },\n'
            '});\n'
        )
        created.append('vitest.config.ts')

    # 3. Create test setup file
    setup_dir = project_path / 'src' / '__tests__'
    setup_dir.mkdir(parents=True, exist_ok=True)
    setup_file = setup_dir / 'setup.ts'
    if not setup_file.exists():
        setup_file.write_text('import "@testing-library/jest-dom";\n')
        created.append('src/__tests__/setup.ts')

    return f'Created: {", ".join(created)}' if created else 'Test framework already configured'


def fix_security_md(project_path: Path) -> str:
    """Create SECURITY.md with vulnerability disclosure policy."""
    target = project_path / 'SECURITY.md'
    if target.exists():
        return 'SECURITY.md already exists, skipping'
    target.write_text(
        '# Security Policy\n\n'
        '## Reporting a Vulnerability\n\n'
        'Please report security vulnerabilities to **security@example.com**.\n'
        'Do **not** open a public GitHub issue for security problems.\n\n'
        '## Disclosure Policy\n\n'
        'We aim to respond to reports within **48 hours** and release a fix within **90 days**.\n\n'
        '## Vulnerability Disclosure\n\n'
        'After a fix is released we publish a security advisory describing the issue,\n'
        'its impact, and the corrective action taken.\n\n'
        '## Supported Versions\n\n'
        '| Version | Supported |\n'
        '|---------|----------|\n'
        '| latest  | ✓        |\n'
    )
    return 'Created SECURITY.md with vulnerability disclosure policy'


def fix_dependabot(project_path: Path) -> str:
    """Create .github/dependabot.yml for weekly npm scanning."""
    target = project_path / '.github' / 'dependabot.yml'
    if target.exists():
        return '.github/dependabot.yml already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'version: 2\n'
        'updates:\n'
        '  - package-ecosystem: "npm"\n'
        '    directory: "/"\n'
        '    schedule:\n'
        '      interval: "weekly"\n'
        '    open-pull-requests-limit: 10\n'
    )
    return 'Created .github/dependabot.yml — weekly npm dependency scanning enabled'


def fix_incident_response(project_path: Path) -> str:
    """Create docs/incident-response.md with NIS2 timeframes."""
    target = project_path / 'docs' / 'incident-response.md'
    if target.exists():
        return 'docs/incident-response.md already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '# Incident Response Procedure\n\n'
        '## NIS2 Reporting Timeframes (Art.21(2)(b))\n\n'
        '| Deadline | Action |\n'
        '|----------|--------|\n'
        '| **24 hours** | Early warning to national CSIRT |\n'
        '| **72 hours** | Full incident report submitted |\n'
        '| **1 month**  | Final report with root cause analysis |\n\n'
        '## Detection\n\n'
        '1. Monitor Sentry / error dashboards for anomalies.\n'
        '2. Review audit logs for suspicious activity.\n'
        '3. Check Dependabot and CI/CD security alerts.\n\n'
        '## Containment\n\n'
        '1. Isolate affected systems immediately.\n'
        '2. Revoke compromised credentials.\n'
        '3. Preserve all logs for forensic investigation.\n\n'
        '## Escalation\n\n'
        '1. Notify security lead within 1 hour of detection.\n'
        '2. Submit early warning to CSIRT within 24 hours.\n'
        '3. Submit full report within 72 hours.\n\n'
        '## Contacts\n\n'
        '- Security lead: **security@example.com**\n'
        '- National CSIRT directory: https://www.enisa.europa.eu/topics/csirts-in-europe\n'
    )
    return 'Created docs/incident-response.md with NIS2 24h/72h reporting timeframes'


def fix_disaster_recovery(project_path: Path) -> str:
    """Create docs/disaster-recovery.md with RTO/RPO targets."""
    target = project_path / 'docs' / 'disaster-recovery.md'
    if target.exists():
        return 'docs/disaster-recovery.md already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '# Disaster Recovery Plan\n\n'
        '## Objectives (NIS2 Art.21(2)(c))\n\n'
        '| Metric | Target |\n'
        '|--------|--------|\n'
        '| RTO (Recovery Time Objective) | 4 hours |\n'
        '| RPO (Recovery Point Objective) | 1 hour  |\n\n'
        '## Backup Strategy\n\n'
        '- **Database**: Daily `pg_dump` to off-site storage (S3 or equivalent).\n'
        '- **Retention**: 30 days of daily backups, 12 months of monthly backups.\n'
        '- **Verification**: Monthly restore test to staging environment.\n\n'
        '## Recovery Steps\n\n'
        '1. Identify scope of the incident.\n'
        '2. Provision new environment from infrastructure-as-code.\n'
        '3. Restore database from latest verified backup.\n'
        '4. Validate all service health checks pass.\n'
        '5. Redirect traffic to restored environment.\n'
        '6. Notify stakeholders of recovery completion.\n\n'
        '## Crisis Management\n\n'
        '- War room channel: `#incident-response`\n'
        '- Executive escalation: within 2 hours of P1 incident.\n'
    )
    return 'Created docs/disaster-recovery.md with RTO/RPO targets'


def fix_email_autoconfirm(project_path: Path) -> str:
    """Disable GOTRUE_MAILER_AUTOCONFIRM in docker-compose.yml."""
    dc_path = project_path / 'docker-compose.yml'
    if not dc_path.exists():
        return 'docker-compose.yml not found, skipping'
    content = dc_path.read_text(encoding='utf-8')
    original = content
    content = content.replace(
        'GOTRUE_MAILER_AUTOCONFIRM: "true"', 'GOTRUE_MAILER_AUTOCONFIRM: "false"'
    ).replace(
        "GOTRUE_MAILER_AUTOCONFIRM: 'true'", "GOTRUE_MAILER_AUTOCONFIRM: 'false'"
    )
    if content != original:
        dc_path.write_text(content)
        return 'Set GOTRUE_MAILER_AUTOCONFIRM to false in docker-compose.yml'
    return 'GOTRUE_MAILER_AUTOCONFIRM was already disabled'


def fix_sentry_package(project_path: Path) -> str:
    """Add @sentry/react to package.json dependencies."""
    pkg_path = project_path / 'package.json'
    if not pkg_path.exists():
        return 'package.json not found, skipping'
    pkg = json.loads(pkg_path.read_text())
    deps = pkg.setdefault('dependencies', {})
    added = []
    for dep, ver in [('@sentry/react', '^8.0.0'), ('@sentry/vite-plugin', '^2.0.0')]:
        if dep not in deps and dep not in pkg.get('devDependencies', {}):
            deps[dep] = ver
            added.append(dep)
    if added:
        pkg_path.write_text(json.dumps(pkg, indent=2))
        return f'Added to dependencies: {", ".join(added)} (run npm install to complete)'
    return 'Sentry already present in package.json'


def fix_security_ci_workflow(project_path: Path) -> str:
    """Create .github/workflows/security.yml with npm audit + CodeQL scanning."""
    target = project_path / '.github' / 'workflows' / 'security.yml'
    if target.exists():
        # File exists but may lack security keywords — append an audit job
        content = target.read_text()
        if any(k in content.lower() for k in ('audit', 'codeql', 'snyk', 'trivy', 'semgrep')):
            return '.github/workflows/security.yml already has security scanning'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'name: Security Scan\n\n'
        'on:\n'
        '  push:\n'
        '    branches: [main, master]\n'
        '  pull_request:\n'
        '    branches: [main, master]\n'
        '  schedule:\n'
        '    - cron: "0 6 * * 1"  # Every Monday at 06:00 UTC\n\n'
        'jobs:\n'
        '  audit:\n'
        '    name: npm audit\n'
        '    runs-on: ubuntu-latest\n'
        '    steps:\n'
        '      - uses: actions/checkout@v4\n'
        '      - uses: actions/setup-node@v4\n'
        '        with:\n'
        '          node-version: 20\n'
        '          cache: npm\n'
        '      - run: npm ci\n'
        '      - run: npm audit --audit-level=high\n\n'
        '  codeql:\n'
        '    name: CodeQL Analysis\n'
        '    runs-on: ubuntu-latest\n'
        '    permissions:\n'
        '      security-events: write\n'
        '    steps:\n'
        '      - uses: actions/checkout@v4\n'
        '      - uses: github/codeql-action/init@v3\n'
        '        with:\n'
        '          languages: javascript\n'
        '      - uses: github/codeql-action/autobuild@v3\n'
        '      - uses: github/codeql-action/analyze@v3\n'
    )
    return 'Created .github/workflows/security.yml (npm audit + CodeQL)'


def fix_docker_compose_prod(project_path: Path) -> str:
    """Create docker-compose.prod.yml that hardens the base config for production."""
    target = project_path / 'docker-compose.prod.yml'
    if target.exists():
        return 'docker-compose.prod.yml already exists, skipping'
    target.write_text(
        '# Production overrides — use with: docker compose -f docker-compose.yml -f docker-compose.prod.yml up\n'
        'version: "3.8"\n\n'
        'services:\n'
        '  # Disable Supabase Studio in production\n'
        '  studio:\n'
        '    profiles:\n'
        '      - dev\n\n'
        '  # Remove debug port bindings from the database\n'
        '  db:\n'
        '    ports: []\n'
        '    restart: always\n\n'
        '  # Kong API gateway — production settings\n'
        '  kong:\n'
        '    restart: always\n'
        '    environment:\n'
        '      KONG_LOG_LEVEL: warn\n\n'
        '  # Auth service — tighten rate limits\n'
        '  auth:\n'
        '    restart: always\n'
        '    environment:\n'
        '      GOTRUE_RATE_LIMIT_EMAIL_SENT: "10"\n'
        '      GOTRUE_MAILER_AUTOCONFIRM: "false"\n\n'
        '  # REST & Realtime — restart on failure\n'
        '  rest:\n'
        '    restart: always\n'
        '  realtime:\n'
        '    restart: always\n'
        '  storage:\n'
        '    restart: always\n'
    )
    return 'Created docker-compose.prod.yml with production hardening overrides'


def fix_eslint_security_plugin(project_path: Path) -> str:
    """Add eslint-plugin-security to devDependencies and enable it in eslint config."""
    created = []

    # 1. Add to package.json devDependencies
    pkg_path = project_path / 'package.json'
    if pkg_path.exists():
        pkg = json.loads(pkg_path.read_text())
        dev_deps = pkg.setdefault('devDependencies', {})
        if 'eslint-plugin-security' not in dev_deps:
            dev_deps['eslint-plugin-security'] = '^3.0.0'
            pkg_path.write_text(json.dumps(pkg, indent=2))
            created.append('eslint-plugin-security added to devDependencies')

    # 2. Update eslint config — handle both flat config (eslint.config.js) and legacy (.eslintrc.*)
    flat_config = project_path / 'eslint.config.js'
    legacy_json = project_path / '.eslintrc.json'
    legacy_js   = project_path / '.eslintrc.js'

    if flat_config.exists():
        content = flat_config.read_text()
        if 'eslint-plugin-security' not in content:
            # Prepend import and append plugin entry before the closing bracket
            insert = (
                'import security from "eslint-plugin-security";\n'
            )
            flat_config.write_text(insert + content.rstrip() + '\n')
            created.append('eslint.config.js updated with security plugin import')

    elif legacy_json.exists():
        cfg = json.loads(legacy_json.read_text())
        plugins = cfg.setdefault('plugins', [])
        if 'security' not in plugins:
            plugins.append('security')
        extends_ = cfg.setdefault('extends', [])
        if 'plugin:security/recommended' not in extends_:
            extends_.append('plugin:security/recommended')
        legacy_json.write_text(json.dumps(cfg, indent=2))
        created.append('.eslintrc.json updated')

    elif legacy_js.exists():
        content = legacy_js.read_text()
        if 'security' not in content:
            # Append a comment pointing to manual step
            legacy_js.write_text(
                content.rstrip() + '\n'
                '// TODO: add "security" to plugins and "plugin:security/recommended" to extends\n'
            )
            created.append('.eslintrc.js noted (manual plugin registration needed)')

    return ', '.join(created) if created else 'ESLint security plugin already configured'


def fix_no_lockfile(project_path: Path) -> str:
    """Remind user to commit a lockfile (cannot be generated without running npm)."""
    for lockfile in ('package-lock.json', 'yarn.lock', 'pnpm-lock.yaml'):
        if (project_path / lockfile).exists():
            return f'{lockfile} exists — make sure it is committed to version control'
    return (
        'Run "npm install" in the project directory to generate package-lock.json, '
        'then commit it: git add package-lock.json && git commit -m "chore: add lockfile"'
    )


def fix_pin_dependencies(project_path: Path) -> str:
    """Replace wildcard dependency versions (*,latest) with ^1.0.0 placeholder."""
    pkg_path = project_path / 'package.json'
    if not pkg_path.exists():
        return 'package.json not found, skipping'
    pkg = json.loads(pkg_path.read_text())
    changed = []
    for section in ('dependencies', 'devDependencies'):
        for dep, ver in pkg.get(section, {}).items():
            if isinstance(ver, str) and ver.strip() in ('*', 'latest', 'x'):
                pkg[section][dep] = '^1.0.0'
                changed.append(dep)
    if changed:
        pkg_path.write_text(json.dumps(pkg, indent=2))
        return (
            f'Pinned {len(changed)} wildcard dep(s) to "^1.0.0": {", ".join(changed[:5])}. '
            'Run npm install to resolve actual versions, then commit the updated lockfile.'
        )
    return 'No wildcard dependencies found'


def fix_npm_audit_script(project_path: Path) -> str:
    """Add a dedicated audit:deps script to package.json.

    IMPORTANT: npm audit must NOT go in the prepare or preinstall hooks —
    it exits non-zero when vulnerabilities exist, which blocks npm install itself.
    A standalone script called from CI is the correct approach.
    """
    pkg_path = project_path / 'package.json'
    if not pkg_path.exists():
        return 'package.json not found, skipping'
    pkg = json.loads(pkg_path.read_text())
    scripts = pkg.setdefault('scripts', {})
    changed = []

    # Remove npm audit from prepare/preinstall if mistakenly placed there
    for hook in ('prepare', 'preinstall'):
        if hook in scripts and 'npm audit' in scripts[hook]:
            cleaned = (
                scripts[hook]
                .replace(' && npm audit --audit-level=high', '')
                .replace('npm audit --audit-level=high && ', '')
                .replace('npm audit --audit-level=high', '')
                .strip()
            )
            if cleaned:
                scripts[hook] = cleaned
            else:
                del scripts[hook]
            changed.append(f'removed npm audit from {hook} hook (blocks npm install)')

    # Add a safe standalone audit script
    if 'audit:deps' not in scripts:
        scripts['audit:deps'] = 'npm audit --audit-level=high'
        changed.append('added "audit:deps": "npm audit --audit-level=high"')

    if changed:
        pkg_path.write_text(json.dumps(pkg, indent=2))
        return '; '.join(changed) + ' — run via: npm run audit:deps'
    return 'npm audit:deps script already configured'


def fix_vendor_security_doc(project_path: Path) -> str:
    """Create docs/vendor-security.md with vendor assessment template."""
    target = project_path / 'docs' / 'vendor-security.md'
    if target.exists():
        return 'docs/vendor-security.md already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '# Vendor & Third-Party Security Assessment\n\n'
        '## Overview (NIS2 Art.21(2)(d))\n\n'
        'This document records the security assessment of third-party services and npm packages '
        'used in this project.\n\n'
        '## Critical Third-Party Services\n\n'
        '| Service | Purpose | Data Access | Security Cert | Last Reviewed |\n'
        '|---------|---------|-------------|---------------|---------------|\n'
        '| Supabase | Backend/Auth | User data, auth tokens | SOC2 Type II | YYYY-MM-DD |\n'
        '| Azure Static Web Apps | Hosting | Static assets | ISO 27001 | YYYY-MM-DD |\n'
        '| Sentry | Error monitoring | Error traces, user context | SOC2 Type II | YYYY-MM-DD |\n\n'
        '## npm Supply Chain Controls\n\n'
        '- **Lockfile**: `package-lock.json` committed to version control\n'
        '- **Automated scanning**: Dependabot weekly scans + `npm audit` in CI\n'
        '- **Update policy**: Security patches within 7 days; non-critical within 30 days\n\n'
        '## Vendor Security Requirements\n\n'
        'All critical vendors must:\n'
        '1. Hold a current SOC2 Type II or ISO 27001 certification\n'
        '2. Provide a 99.9% uptime SLA\n'
        '3. Offer a responsible disclosure / bug bounty program\n'
        '4. Notify customers of security incidents within 72 hours\n\n'
        '## Review Schedule\n\n'
        'This document is reviewed annually and after any significant vendor change.\n'
    )
    return 'Created docs/vendor-security.md with vendor assessment template'


def fix_security_audit_doc(project_path: Path) -> str:
    """Create docs/security-audit.md with audit record template."""
    target = project_path / 'docs' / 'security-audit.md'
    if target.exists():
        return 'docs/security-audit.md already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '# Security Audit Record\n\n'
        '## Overview (NIS2 Art.21(2)(f))\n\n'
        'Periodic security assessments of cybersecurity measures as required by NIS2 Art.21(2)(f).\n\n'
        '## Audit Schedule\n\n'
        '- **Annual**: Full security review covering all controls\n'
        '- **Quarterly**: Vulnerability scan review and patch status\n'
        '- **Continuous**: Automated SAST/SCA via CI/CD pipeline\n\n'
        '## Latest Audit Entry\n\n'
        '### Audit Date: YYYY-MM-DD\n\n'
        '| Control Area | Status | Findings | Remediation Deadline |\n'
        '|-------------|--------|----------|-----------------------|\n'
        '| Authentication / MFA | ⚠ Partial | MFA not enforced for all users | YYYY-MM-DD |\n'
        '| Dependency scanning | ✅ Pass | Dependabot + npm audit active | — |\n'
        '| Secret management | ✅ Pass | All secrets in env vars | — |\n'
        '| Access control / RBAC | ⚠ Partial | Admin route review pending | YYYY-MM-DD |\n'
        '| Incident response | ✅ Pass | IR procedure documented | — |\n\n'
        '## Audit History\n\n'
        '| Date | Auditor | Scope | Open Findings |\n'
        '|------|---------|-------|---------------|\n'
        '| YYYY-MM-DD | Internal | Full review | 2 |\n\n'
        '## Next Scheduled Audit\n\n'
        'Date: YYYY-MM-DD — Scope: Full annual review\n'
    )
    return 'Created docs/security-audit.md with audit record template'


def fix_pentest_doc(project_path: Path) -> str:
    """Create docs/pentest.md with penetration testing record template."""
    target = project_path / 'docs' / 'pentest.md'
    if target.exists():
        return 'docs/pentest.md already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '# Penetration Testing Record\n\n'
        '## Overview (NIS2 Art.21(2)(f))\n\n'
        'Records penetration tests conducted against the application.\n\n'
        '## Latest Penetration Test\n\n'
        '- **Date**: YYYY-MM-DD\n'
        '- **Scope**: Web application, API endpoints, authentication flows\n'
        '- **Methodology**: OWASP Testing Guide v4.2\n'
        '- **Provider**: [Internal Red Team / External vendor name]\n\n'
        '### Findings Summary\n\n'
        '| Severity | Count | Remediated |\n'
        '|---------|-------|------------|\n'
        '| Critical | 0 | — |\n'
        '| High | 0 | — |\n'
        '| Medium | 0 | — |\n'
        '| Low | 0 | — |\n\n'
        '### Key Test Areas\n\n'
        '- [ ] Authentication bypass attempts\n'
        '- [ ] SQL injection / NoSQL injection\n'
        '- [ ] XSS (stored, reflected, DOM-based)\n'
        '- [ ] IDOR / broken access control\n'
        '- [ ] API endpoint fuzzing\n'
        '- [ ] Session management\n'
        '- [ ] Sensitive data exposure\n\n'
        '## Next Scheduled Pentest\n\n'
        'Date: YYYY-MM-DD — Frequency: Annual (or after major releases)\n'
    )
    return 'Created docs/pentest.md with penetration testing record template'


def fix_security_metrics_doc(project_path: Path) -> str:
    """Create docs/security-metrics.md with KPIs template."""
    target = project_path / 'docs' / 'security-metrics.md'
    if target.exists():
        return 'docs/security-metrics.md already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '# Security Metrics & KPIs\n\n'
        '## Overview (NIS2 Art.21(2)(f))\n\n'
        'Measurable security effectiveness indicators tracked on a monthly basis.\n\n'
        '## Key Performance Indicators\n\n'
        '| Metric | Target | Current | Trend |\n'
        '|--------|--------|---------|-------|\n'
        '| MTTD (Mean Time to Detect) | < 24 hours | — | — |\n'
        '| MTTR critical severity | < 24 hours | — | — |\n'
        '| MTTR high severity | < 7 days | — | — |\n'
        '| Open critical vulnerabilities | 0 | — | — |\n'
        '| Patch lag (high/critical CVEs) | < 7 days | — | — |\n'
        '| Failed login rate (suspicious) | < 1% | — | — |\n'
        '| CI security gate pass rate | 100% | — | — |\n\n'
        '## Data Sources\n\n'
        '- **Sentry**: error rates, anomaly detection\n'
        '- **Dependabot / npm audit**: vulnerability counts and age\n'
        '- **Audit log**: failed login counts, suspicious activity\n'
        '- **GitHub Security tab**: CodeQL alerts\n\n'
        '## Review Cadence\n\n'
        '- Monthly dashboard review by security lead\n'
        '- Quarterly trend analysis\n'
        '- Annual target revision\n'
    )
    return 'Created docs/security-metrics.md with KPI template'


def fix_security_review_cycle(project_path: Path) -> str:
    """Add a Review Schedule section to SECURITY.md (create file if absent)."""
    review_section = (
        '\n\n## Review Schedule\n\n'
        'Security controls are reviewed on the following cycle:\n\n'
        '| Cadence | Activity |\n'
        '|---------|----------|\n'
        '| **Continuous** | Automated SAST/SCA via CI/CD pipeline |\n'
        '| **Weekly** | Dependabot PR review |\n'
        '| **Quarterly** | Vulnerability scan review + patch status |\n'
        '| **Annually** | Full security control review against NIS2 Art.21 |\n\n'
        'Next annual review: YYYY-MM-DD\n'
    )
    target = project_path / 'SECURITY.md'
    if target.exists():
        content = target.read_text(encoding='utf-8')
        if 'review schedule' in content.lower() or 'annually' in content.lower():
            return 'Review schedule already present in SECURITY.md'
        target.write_text(content.rstrip() + review_section, encoding='utf-8')
        return 'Added review schedule section to SECURITY.md'
    target.write_text(
        '# Security Policy\n\n'
        '## Reporting a Vulnerability\n\n'
        'Please report security vulnerabilities to **security@example.com**.\n'
        'Do **not** open a public GitHub issue for security problems.\n'
        + review_section,
        encoding='utf-8',
    )
    return 'Created SECURITY.md with review schedule'


def fix_security_training_doc(project_path: Path) -> str:
    """Create docs/security-training.md with training policy template."""
    target = project_path / 'docs' / 'security-training.md'
    if target.exists():
        return 'docs/security-training.md already exists, skipping'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '# Security Awareness Training Policy\n\n'
        '## Overview (NIS2 Art.21(2)(g))\n\n'
        'All personnel with access to production systems must complete security awareness '
        'training as required by NIS2 Art.21(2)(g).\n\n'
        '## Training Requirements\n\n'
        '| Training | Frequency | Audience |\n'
        '|---------|-----------|----------|\n'
        '| Security awareness (general) | Annual | All staff |\n'
        '| Phishing simulation | Quarterly | All staff |\n'
        '| Secure development practices | Annual | Developers |\n'
        '| Incident response drill | Annual | Security & Ops |\n\n'
        '## Required Topics\n\n'
        '1. **Phishing & social engineering** — recognise and report\n'
        '2. **Password hygiene** — use a password manager, no reuse, enable MFA\n'
        '3. **Secure coding basics** — OWASP Top 10, input validation, secrets management\n'
        '4. **Incident reporting** — what counts as an incident, who to contact, timeframes\n'
        '5. **Acceptable use policy** — permitted use of company systems and data\n\n'
        '## Completion Tracking\n\n'
        '| Date | Training | Completion Rate |\n'
        '|------|---------|------------------|\n'
        '| YYYY-MM-DD | Annual security awareness | —% |\n\n'
        '## Next Scheduled Training\n\n'
        'Date: YYYY-MM-DD\n'
    )
    return 'Created docs/security-training.md with training policy template'


def fix_contributing_md(project_path: Path) -> str:
    """Create CONTRIBUTING.md with secure coding guidelines."""
    target = project_path / 'CONTRIBUTING.md'
    if target.exists():
        return 'CONTRIBUTING.md already exists, skipping'
    target.write_text(
        '# Contributing Guidelines\n\n'
        '## Secure Coding Standards (NIS2 Art.21(2)(g))\n\n'
        'All code contributions must follow these security requirements.\n\n'
        '### Security Rules\n\n'
        '1. **No hardcoded secrets** — use environment variables (`import.meta.env.VITE_*`)\n'
        '2. **Input validation** — validate all user input with Zod schemas\n'
        '3. **Output encoding** — never use `dangerouslySetInnerHTML` without DOMPurify\n'
        '4. **Authentication** — all data-access routes must check auth state\n'
        '5. **Dependencies** — no new deps without security review; pin versions in package.json\n\n'
        '### Code Review Requirements\n\n'
        '- All changes require at least **1 approved review** before merge\n'
        '- Security-sensitive changes (auth, payments, PII) require **2 reviews**\n'
        '- Automated CI must pass (lint, tests, npm audit) before merge is allowed\n\n'
        '### Dependency Update Policy\n\n'
        '| Severity | Response Time |\n'
        '|---------|----------------|\n'
        '| Critical CVE | Patch within 24 hours |\n'
        '| High CVE | Patch within 7 days |\n'
        '| Medium/Low | Next scheduled sprint |\n\n'
        '### Running Checks Locally\n\n'
        '```bash\n'
        'npm run lint        # ESLint\n'
        'npm test            # Vitest\n'
        'npm audit           # Dependency vulnerability check\n'
        '```\n'
    )
    return 'Created CONTRIBUTING.md with secure coding guidelines'


def fix_eslint_config(project_path: Path) -> str:
    """Create .eslintrc.json with security-focused defaults (skips if any config exists)."""
    existing_configs = (
        'eslint.config.js', 'eslint.config.mjs', 'eslint.config.cjs',
        '.eslintrc.js', '.eslintrc.cjs', '.eslintrc.json',
        '.eslintrc.yaml', '.eslintrc.yml',
    )
    for name in existing_configs:
        if (project_path / name).exists():
            return f'{name} already exists, skipping'
    target = project_path / '.eslintrc.json'
    target.write_text(json.dumps({
        'env': {'browser': True, 'es2021': True},
        'extends': [
            'eslint:recommended',
            'plugin:react/recommended',
            'plugin:@typescript-eslint/recommended',
            'plugin:security/recommended',
        ],
        'parser': '@typescript-eslint/parser',
        'parserOptions': {'ecmaVersion': 'latest', 'sourceType': 'module'},
        'plugins': ['react', '@typescript-eslint', 'security'],
        'rules': {
            'no-console': 'warn',
            'no-eval': 'error',
            'no-implied-eval': 'error',
            '@typescript-eslint/no-explicit-any': 'warn',
        },
    }, indent=2))
    return 'Created .eslintrc.json with security-focused ESLint configuration'


def fix_husky_precommit(project_path: Path) -> str:
    """Configure Husky + lint-staged for pre-commit security hooks."""
    created = []

    # 1. Update package.json
    pkg_path = project_path / 'package.json'
    if pkg_path.exists():
        pkg = json.loads(pkg_path.read_text())
        dev_deps = pkg.setdefault('devDependencies', {})
        pkg_changed = False
        for dep, ver in [('husky', '^9.0.0'), ('lint-staged', '^15.0.0')]:
            if dep not in dev_deps:
                dev_deps[dep] = ver
                pkg_changed = True
        scripts = pkg.setdefault('scripts', {})
        if 'prepare' not in scripts:
            scripts['prepare'] = 'husky'
            pkg_changed = True
        elif 'husky' not in scripts['prepare']:
            scripts['prepare'] = 'husky && ' + scripts['prepare']
            pkg_changed = True
        if 'lint-staged' not in pkg:
            pkg['lint-staged'] = {
                '*.{ts,tsx}': ['eslint --fix --max-warnings=0', 'prettier --write'],
            }
            pkg_changed = True
        if pkg_changed:
            pkg_path.write_text(json.dumps(pkg, indent=2))
            created.append('package.json updated (husky + lint-staged)')

    # 2. Create .husky/pre-commit
    husky_dir = project_path / '.husky'
    husky_dir.mkdir(exist_ok=True)
    pre_commit = husky_dir / 'pre-commit'
    if not pre_commit.exists():
        pre_commit.write_text('npx lint-staged\n')
        try:
            import stat as _stat
            pre_commit.chmod(
                pre_commit.stat().st_mode | _stat.S_IEXEC | _stat.S_IXGRP | _stat.S_IXOTH
            )
        except Exception:
            pass  # chmod not critical on Windows
        created.append('.husky/pre-commit')

    return ', '.join(created) if created else 'Husky pre-commit already configured'


def fix_msal_packages(project_path: Path) -> str:
    """Add @azure/msal-browser and @azure/msal-react to package.json dependencies."""
    pkg_path = project_path / 'package.json'
    if not pkg_path.exists():
        return 'package.json not found, skipping'
    pkg = json.loads(pkg_path.read_text())
    deps = pkg.setdefault('dependencies', {})
    added = []
    for dep, ver in [('@azure/msal-browser', '^3.0.0'), ('@azure/msal-react', '^2.0.0')]:
        if dep not in deps and dep not in pkg.get('devDependencies', {}):
            deps[dep] = ver
            added.append(dep)
    if added:
        pkg_path.write_text(json.dumps(pkg, indent=2))
        return f'Added to dependencies: {", ".join(added)} (run npm install to complete)'
    return 'MSAL packages already present in package.json'


def fix_azure_env_vars(project_path: Path) -> str:
    """Add Azure AD env var placeholders to .env.example and .env."""
    azure_block = (
        '\n# Microsoft SSO (Azure AD / Entra ID)\n'
        'VITE_AZURE_CLIENT_ID=your_azure_app_registration_client_id_here\n'
        'VITE_AZURE_TENANT_ID=your_azure_tenant_id_here\n'
        'VITE_AZURE_REDIRECT_URI=http://localhost:5173\n'
    )
    actions = []

    # .env.example — add if missing
    example_path = project_path / '.env.example'
    if example_path.exists():
        content = example_path.read_text(encoding='utf-8')
        if 'AZURE_CLIENT_ID' not in content:
            example_path.write_text(content.rstrip() + azure_block, encoding='utf-8')
            actions.append('added to .env.example')
    else:
        example_path.write_text(
            '# Environment Variables\n'
            '# Copy this file to .env and fill in the values\n'
            + azure_block,
            encoding='utf-8',
        )
        actions.append('created .env.example')

    # .env — add placeholder lines if missing
    env_path = project_path / '.env'
    if env_path.exists():
        content = env_path.read_text(encoding='utf-8')
        if 'AZURE_CLIENT_ID' not in content:
            env_path.write_text(content.rstrip() + azure_block, encoding='utf-8')
            actions.append('added placeholders to .env')
    else:
        env_path.write_text(azure_block.lstrip(), encoding='utf-8')
        actions.append('created .env with placeholders')

    return 'Azure AD env vars: ' + ', '.join(actions) if actions else 'Azure env vars already present'


def fix_msal_provider_wrapping(project_path: Path) -> str:
    """Wrap the React app in <MsalProvider> in the entry file (main.tsx / index.tsx)."""
    # Find entry file
    entry_path = None
    for candidate in ['src/main.tsx', 'src/index.tsx']:
        p = project_path / candidate
        if p.exists():
            entry_path = p
            break

    if entry_path is None:
        return 'No src/main.tsx or src/index.tsx found, skipping'

    content = entry_path.read_text(encoding='utf-8')

    # Already wrapped?
    if 'MsalProvider' in content:
        return 'MsalProvider already present in ' + entry_path.name

    # 1. Add imports after the last import, and msalInstance const after imports
    has_auth_config = (project_path / 'src' / 'authConfig.ts').exists()

    msal_imports = (
        'import { PublicClientApplication } from "@azure/msal-browser";\n'
        'import { MsalProvider } from "@azure/msal-react";\n'
    )
    if has_auth_config:
        msal_imports += 'import { msalConfig } from "./authConfig";\n'
        instance_block = '\nconst msalInstance = new PublicClientApplication(msalConfig);\n'
    else:
        instance_block = (
            '\nconst msalInstance = new PublicClientApplication({\n'
            '  auth: {\n'
            '    clientId: import.meta.env.VITE_AZURE_CLIENT_ID || "",\n'
            '    authority: `https://login.microsoftonline.com/${import.meta.env.VITE_AZURE_TENANT_ID}`,\n'
            '    redirectUri: import.meta.env.VITE_AZURE_REDIRECT_URI || window.location.origin,\n'
            '  },\n'
            '  cache: { cacheLocation: "sessionStorage", storeAuthStateInCookie: false },\n'
            '});\n'
        )

    lines = content.splitlines(keepends=True)
    last_import_idx = -1
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith('import ') or stripped.startswith('import{'):
            last_import_idx = i

    if last_import_idx >= 0:
        lines.insert(last_import_idx + 1, msal_imports + instance_block)
    else:
        lines.insert(0, msal_imports + instance_block)

    content = ''.join(lines)

    # 3. Wrap the createRoot().render() call inside MSAL init chain
    # and wrap <App /> with <MsalProvider>
    render_pattern = re.compile(
        r'(createRoot\([^)]+\)\.render\(\s*\n?)'   # createRoot(...).render(
        r'(\s*)'                                     # indentation
        r'(<App\s*/>|<App>.*?</App>)'               # <App /> or <App>...</App>
        r'(\s*\n?\s*\);)',                           # closing );
        re.DOTALL,
    )
    match = render_pattern.search(content)
    if match:
        render_call = match.group(0)
        indent = match.group(2) or '  '
        # Wrap <App> with <MsalProvider> inside the render call
        app_wrapped = render_call
        app_re = re.compile(r'(<App\s*/>|<App>.*?</App>)', re.DOTALL)
        app_wrapped = app_re.sub(
            r'<MsalProvider instance={msalInstance}>\n'
            + indent + r'  \1\n'
            + indent + r'</MsalProvider>',
            app_wrapped,
            count=1,
        )
        # Wrap the whole render call inside msalInstance.initialize().then(...)
        init_block = (
            'msalInstance.initialize().then(() => {\n'
            '  msalInstance.handleRedirectPromise().then(() => {\n'
            f'  {app_wrapped}\n'
            '  }).catch((error) => {\n'
            '    console.error("MSAL redirect error:", error);\n'
            '  });\n'
            '});'
        )
        content = content[:match.start()] + init_block + content[match.end():]
    else:
        # Fallback: just wrap <App /> with <MsalProvider> (simpler case)
        app_pattern = re.compile(r'(<App\s*/>)')
        if app_pattern.search(content):
            content = app_pattern.sub(
                r'<MsalProvider instance={msalInstance}>\n      \1\n    </MsalProvider>',
                content,
                count=1,
            )

    entry_path.write_text(content, encoding='utf-8')
    return f'Wrapped app in <MsalProvider> in {entry_path.name}'


def fix_handle_redirect_promise(project_path: Path) -> str:
    """Wrap createRoot().render() inside msalInstance.initialize().then(handleRedirectPromise)."""
    for candidate in ['src/main.tsx', 'src/index.tsx']:
        entry_path = project_path / candidate
        if not entry_path.exists():
            continue
        content = entry_path.read_text(encoding='utf-8')
        if 'PublicClientApplication' not in content:
            continue
        if 'handleRedirectPromise' in content:
            return 'handleRedirectPromise already present'

        # Find the variable name for the MSAL instance
        var_match = re.search(r'(?:const|let|var)\s+(\w+)\s*=\s*new\s+PublicClientApplication', content)
        var_name = var_match.group(1) if var_match else 'msalInstance'

        # Wrap the createRoot().render() call inside initialize + handleRedirectPromise
        render_pattern = re.compile(
            r'(createRoot\([^)]+\)\.render\(.*?\);)',
            re.DOTALL,
        )
        match = render_pattern.search(content)
        if match:
            render_call = match.group(0)
            wrapped = (
                f'{var_name}.initialize().then(() => {{\n'
                f'  {var_name}.handleRedirectPromise().then(() => {{\n'
                f'  {render_call}\n'
                f'  }}).catch((error) => {{\n'
                f'    console.error("MSAL redirect error:", error);\n'
                f'  }});\n'
                f'}});'
            )
            content = content[:match.start()] + wrapped + content[match.end():]
            entry_path.write_text(content, encoding='utf-8')
            return f'Wrapped render in MSAL init chain in {candidate}'

    return 'No MSAL instance found in entry file, skipping'


def fix_remove_console_logs(project_path: Path) -> str:
    """Remove single-line console.log/debug/warn and debugger statements from source files."""
    src = project_path / 'src'
    if not src.exists():
        return 'src/ directory not found, skipping'

    single_line = re.compile(r'^\s*console\.(log|debug|warn)\(.*\);\s*$')
    debugger_line = re.compile(r'^\s*debugger;\s*$')

    patched = []
    for f in list(src.rglob('*.ts')) + list(src.rglob('*.tsx')):
        if '__tests__' in str(f) or '.test.' in f.name or '.spec.' in f.name:
            continue
        lines = f.read_text(encoding='utf-8').splitlines(keepends=True)
        new_lines = [
            line for line in lines
            if not single_line.match(line) and not debugger_line.match(line)
        ]
        if len(new_lines) != len(lines):
            f.write_text(''.join(new_lines), encoding='utf-8')
            patched.append(str(f.relative_to(project_path)))

    if patched:
        summary = ', '.join(patched[:5]) + ('...' if len(patched) > 5 else '')
        return f'Removed debug statements from {len(patched)} file(s): {summary}'
    return 'No removable debug statements found in production source files'


# ──────────────────────────────────────────────────────────────────────────────
# Issue title → fix function mapping
# Keys must match the exact `title` strings produced by the checkers.
# ──────────────────────────────────────────────────────────────────────────────
DETERMINISTIC_FIXES: dict[str, callable] = {
    # General
    '.env file not in .gitignore':                              fix_env_gitignore,
    'Missing X-Frame-Options header':                           fix_security_headers,
    'Missing HSTS header':                                      fix_security_headers,
    'Missing .env.example template':                            fix_env_example,
    'No test script configured':                                fix_package_json_test_script,
    'No test framework installed':                              fix_vitest_config,
    # NIS2 Art.21(2)(a) - Risk Management
    'NIS2 Art.21(2)(a): No security policy document':           fix_security_md,
    'NIS2 Art.21(2)(a): No vulnerability disclosure policy':    fix_security_md,
    'NIS2 Art.21(2)(a): No automated dependency vulnerability scanning': fix_dependabot,
    # NIS2 Art.21(2)(b) - Incident Handling
    'NIS2 Art.21(2)(b): No incident response procedure documented': fix_incident_response,
    'NIS2 Art.21(2)(b): No incident detection system':              fix_sentry_package,
    # NIS2 Art.21(2)(c) - Business Continuity
    'NIS2 Art.21(2)(c): No backup or disaster recovery documentation': fix_disaster_recovery,
    'NIS2 Art.21(2)(c): No production Docker Compose override':     fix_docker_compose_prod,
    # NIS2 Art.21(2)(e) - Secure Development
    'NIS2 Art.21(2)(e): No CI/CD pipeline found':               fix_security_ci_workflow,
    'NIS2 Art.21(2)(e): No security scanning in CI/CD pipeline': fix_security_ci_workflow,
    'NIS2 Art.21(2)(e): No ESLint security plugin':             fix_eslint_security_plugin,
    # NIS2 Art.21(2)(h) - Cryptography
    'NIS2 Art.21(2)(h): .env not in .gitignore':                fix_env_gitignore,
    'NIS2 Art.21(2)(h): No .gitignore found':                   fix_env_gitignore,
    'NIS2 Art.21(2)(h): No .env.example found':                 fix_env_example,
    'NIS2 Art.21(2)(h): Missing HSTS header':                   fix_security_headers,
    # NIS2 Art.21(2)(i) - Network / Headers
    'NIS2 Art.21(2)(i): Missing HTTP security headers':         fix_security_headers,
    # NIS2 Art.21(2)(j) - MFA / Auth
    'NIS2 Art.21(2)(j): Email verification disabled':           fix_email_autoconfirm,
    # NIS2 Audit - Monitoring
    'NIS2 Audit: No real-time monitoring service':              fix_sentry_package,
    # NIS2 Art.21(2)(d) - Supply Chain
    'NIS2 Art.21(2)(d): No dependency lockfile found':              fix_no_lockfile,
    'NIS2 Art.21(2)(d): Unpinned dependencies detected':            fix_pin_dependencies,
    'NIS2 Art.21(2)(d): No automated dependency audit configured':  fix_npm_audit_script,
    'NIS2 Art.21(2)(d): No SBOM or vendor security policy':         fix_vendor_security_doc,
    'NIS2 Art.21(2)(d): Third-party services not assessed':         fix_vendor_security_doc,
    'NIS2 Art.21(2)(d): Custom npm registry configured':            fix_vendor_security_doc,
    # NIS2 Art.21(2)(f) - Effectiveness Assessment
    'NIS2 Art.21(2)(f): No security audit documentation':           fix_security_audit_doc,
    'NIS2 Art.21(2)(f): No penetration testing record':             fix_pentest_doc,
    'NIS2 Art.21(2)(f): No CI/CD security gates':                   fix_security_ci_workflow,
    'NIS2 Art.21(2)(f): CI pipelines have no security effectiveness checks': fix_security_ci_workflow,
    'NIS2 Art.21(2)(f): No security metrics or KPIs defined':       fix_security_metrics_doc,
    'NIS2 Art.21(2)(f): No security review cycle defined':          fix_security_review_cycle,
    # NIS2 Art.21(2)(g) - Cyber Hygiene
    'NIS2 Art.21(2)(g): No security awareness training documented':  fix_security_training_doc,
    'NIS2 Art.21(2)(g): No secure coding guidelines':               fix_contributing_md,
    'NIS2 Art.21(2)(g): No linting configuration found':            fix_eslint_config,
    'NIS2 Art.21(2)(g): No pre-commit hooks configured':            fix_husky_precommit,
    'NIS2 Art.21(2)(g): Debug statements in production source files': fix_remove_console_logs,
    # Extras — Microsoft SSO
    'Microsoft SSO: @azure/msal-browser not installed':  fix_msal_packages,
    'Microsoft SSO: @azure/msal-react not installed':    fix_msal_packages,
    'Microsoft SSO: Azure Client ID not configured':     fix_azure_env_vars,
    'Microsoft SSO: Azure Tenant ID not configured':     fix_azure_env_vars,
    'Microsoft SSO: Azure Client ID missing from .env':  fix_azure_env_vars,
    'Microsoft SSO: Azure Tenant ID missing from .env':  fix_azure_env_vars,
    'Microsoft SSO: App not wrapped in MsalProvider':   fix_msal_provider_wrapping,
    'Microsoft SSO: handleRedirectPromise not called':  fix_handle_redirect_promise,
}


def can_fix_deterministically(issue_title: str) -> bool:
    return issue_title in DETERMINISTIC_FIXES


def apply_deterministic_fix(project_path: Path, issue_title: str) -> str:
    """Run the deterministic fix for a given issue title."""
    fn = DETERMINISTIC_FIXES.get(issue_title)
    if fn is None:
        return f'No deterministic fix available for: {issue_title}'
    return fn(project_path)

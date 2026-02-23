"""
AI-powered fixes using the Claude API.
Groups multiple issues per file into a single API call to avoid conflicts.
"""
import os
import anthropic
from pathlib import Path


# Issues that require creating a brand-new file (no existing content to patch)
NEW_FILE_ISSUES = {
    'No error boundaries',
    'No test files found',
    'NIS2 Art.21(2)(e): No tests for authentication logic',
    # 'No test framework installed' is intentionally NOT here:
    # it has file_path='package.json' in the checker and is handled as an AI edit.
}

# Map issue title → specific instruction for Claude
ISSUE_INSTRUCTIONS: dict[str, str] = {
    'No code splitting implemented': (
        'Convert all page imports to use React.lazy() and wrap the route rendering '
        'in a <Suspense fallback={<div>Loading...</div>}> boundary.'
    ),
    'Auth tokens in localStorage': (
        'Change the Supabase client storage option from localStorage to use '
        'the default session storage (remove the explicit storage: localStorage line).'
    ),
    'Zod installed but not used': (
        'This file does not need changing — a new validation file will be created separately.'
    ),
    'Forms without validation schemas': (
        'Add a Zod schema for each form in this file and connect it to react-hook-form '
        'using zodResolver. Import z from "zod" and zodResolver from "@hookform/resolvers/zod".'
    ),
    'Silent error handling': (
        'Find every catch block that only calls console.error and add a toast.error() '
        'call after it so the user sees a notification. Import toast from "sonner" if not already imported.'
    ),
    'No error boundaries': (
        'Create a React class component called ErrorBoundary with componentDidCatch '
        'and a fallback UI. Export it as default.'
    ),
    'Login events not audited': (
        'After a successful signIn call, insert a row into the Supabase audit_events table '
        'with action="login" and the user id. Do the same after signOut with action="logout". '
        'Use a fire-and-forget pattern (no await needed).'
    ),
    'No error monitoring service': (
        'Add Sentry initialisation at the top of this file. '
        'Use Sentry.init({ dsn: import.meta.env.VITE_SENTRY_DSN }) so the DSN comes from env vars.'
    ),
    'No pagination on data queries': (
        'Add a simple page-based pagination state (currentPage, pageSize=20). '
        'Apply .range(offset, offset+pageSize-1) to every Supabase .select() call. '
        'Add Prev/Next buttons at the bottom of the list.'
    ),
    'Potential XSS: dangerouslySetInnerHTML used': (
        'Import DOMPurify from "dompurify" and wrap every dangerouslySetInnerHTML value '
        'with DOMPurify.sanitize(). Example: {{ __html: DOMPurify.sanitize(value) }}'
    ),

    # ── NIS2 Art.21(2)(a) ────────────────────────────────────────────────────
    'NIS2 Art.21(2)(a): SECURITY.md lacks disclosure procedure': (
        'Add a "## Reporting a Vulnerability" section that explains how to report '
        'privately (e.g. email security@example.com), the expected response SLA, '
        'and a "## Supported Versions" table.'
    ),

    # ── NIS2 Art.21(2)(b) ────────────────────────────────────────────────────
    'NIS2 Art.21(2)(b): Sentry not initialised in main.tsx': (
        'At the very top of this file (before the React root render), add: '
        'import * as Sentry from "@sentry/react"; '
        'Sentry.init({ dsn: import.meta.env.VITE_SENTRY_DSN, environment: import.meta.env.MODE }); '
        'Do not change anything else in the file.'
    ),
    'NIS2 Art.21(2)(b): Incident response doc missing reporting timeframes': (
        'Add a "## NIS2 Reporting Timeframes" section with a markdown table listing: '
        '24 hours → early warning to CSIRT, 72 hours → full incident report, '
        '1 month → final report with root cause analysis.'
    ),

    # ── NIS2 Art.21(2)(c) ────────────────────────────────────────────────────
    'NIS2 Art.21(2)(c): No database backup strategy': (
        'Add a backup service to docker-compose.yml that runs pg_dump daily. '
        'Use a cron-based container (e.g. prodrigestivill/postgres-backup-local image) '
        'with SCHEDULE=@daily and POSTGRES_DB/POSTGRES_HOST/POSTGRES_PASSWORD env vars. '
        'Mount a ./backups volume.'
    ),
    'NIS2 Art.21(2)(c): Only {count} service(s) have health checks': (
        'Add a healthcheck block to every service that is missing one. '
        'For the Postgres service use: test: ["CMD-SHELL", "pg_isready -U postgres"]. '
        'For the Kong/API service use: test: ["CMD", "curl", "-f", "http://localhost:8000/status"]. '
        'Set interval: 30s, timeout: 10s, retries: 3.'
    ),

    # ── NIS2 Art.21(2)(e) / network ──────────────────────────────────────────
    'NIS2 Art.21(2)(e): Database port directly exposed': (
        'Remove the "ports:" mapping that exposes 5432 on the postgres service. '
        'Database containers should only be reachable via the internal Docker network, '
        'not bound to a host port.'
    ),
    'NIS2 Art.21(2)(e): Supabase Studio exposed without dev restriction': (
        'Wrap the studio service port mapping with a profiles condition so it only '
        'starts in the dev profile. Add "profiles: [dev]" to the studio service, '
        'or remove the port binding entirely for production.'
    ),
    'NIS2 Art.21(2)(e): No rate limiting on API gateway': (
        'Add a rate-limiting plugin to the Kong configuration. '
        'Under the relevant service or globally, add a plugins entry: '
        'name: rate-limiting, config: { minute: 60, policy: local }. '
        'This limits each client to 60 requests per minute.'
    ),
    'NIS2 Art.21(2)(e): API routes allow anonymous access': (
        'Add an Authorization header requirement to the anonymous-access route rules. '
        'In the globalHeaders or per-route rules section, remove or restrict rules that '
        'allow unauthenticated access to /api/* paths by adding a rewrite or auth rule.'
    ),

    # ── NIS2 Art.21(2)(h) / crypto ───────────────────────────────────────────
    'NIS2 Art.21(2)(h): Hardcoded JWT tokens in kong.yml': (
        'Replace every hardcoded JWT string value with an environment variable reference. '
        'Use the Kong declarative config env var syntax: e.g. replace the literal token '
        'with !ENV KONG_ANON_KEY. Do this for every hardcoded key= or token= value found.'
    ),
    'NIS2 Art.21(2)(h): Auth tokens stored in localStorage': (
        'Remove the storage: localStorage option from the Supabase createClient call. '
        'Supabase defaults to sessionStorage/cookies which is more secure. '
        'Just delete the storage property from the options object.'
    ),
    'NIS2 Art.21(2)(h): Missing HSTS header': (
        'Add "Strict-Transport-Security": "max-age=31536000; includeSubDomains" '
        'to the globalHeaders section of staticwebapp.config.json.'
    ),
    'NIS2 Art.21(2)(h): CSP references stale Supabase URL': (
        'Find the Content-Security-Policy header value and replace the stale/placeholder '
        'Supabase project URL in the connect-src directive with the actual project URL '
        'from import.meta.env.VITE_SUPABASE_URL, or use a wildcard *.supabase.co for '
        'the connect-src value.'
    ),
    'NIS2 Art.21(2)(h): CSP contains unsafe-eval': (
        "Remove 'unsafe-eval' from the Content-Security-Policy header's script-src "
        "directive. If the application requires eval for a specific library, use a "
        "nonce-based approach instead."
    ),
    'NIS2 Art.21(2)(h): Possible hardcoded secret in source': (
        'Move the detected secret value to an environment variable. '
        'Replace the hardcoded string with import.meta.env.VITE_<NAME> and add the '
        'variable to .env and .env.example.'
    ),

    # ── NIS2 Art.21(2)(i) / access control ───────────────────────────────────
    'NIS2 Art.21(2)(i): Row Level Security not enabled': (
        'Add ALTER TABLE statements to enable Row Level Security on all application '
        'tables: ALTER TABLE <table_name> ENABLE ROW LEVEL SECURITY; '
        'Also add basic RLS policies, e.g.: CREATE POLICY "Users see own rows" ON <table> '
        'FOR ALL USING (auth.uid() = user_id);'
    ),
    'NIS2 Art.21(2)(i): Admin routes not confirmed as protected': (
        'Wrap every /admin/* Route element with a ProtectedRoute component that checks '
        'for admin role. Example: <Route path="/admin/*" element={<ProtectedRoute requireAdmin><AdminPage /></ProtectedRoute>} /> '
        'If ProtectedRoute does not exist, create a simple inline check: '
        'if (!user || user.role !== "admin") return <Navigate to="/" />;'
    ),

    # ── NIS2 Art.21(2)(j) / MFA ──────────────────────────────────────────────
    'NIS2 Art.21(2)(j): No MFA implemented': (
        'Add MFA enrolment support using the Supabase MFA API. '
        'Add an enrollMfa function that calls supabase.auth.mfa.enroll({ factorType: "totp" }) '
        'and a verifyMfa function that calls supabase.auth.mfa.challengeAndVerify({ factorId, code }). '
        'Export both from this hook.'
    ),
    'NIS2 Art.21(2)(j): No MFA challenge in sign-in flow': (
        'After a successful supabase.auth.signInWithPassword call, check if the user has '
        'MFA factors. Call supabase.auth.mfa.getAuthenticatorAssuranceLevel() and if '
        'nextLevel is "aal2", redirect the user to an MFA verification step before '
        'setting the authenticated state.'
    ),
    'NIS2 Art.21(2)(j): No minLength on password field': (
        'Find the password input field and add minLength={12} attribute to it. '
        'Also add a helper text below the field: "Password must be at least 12 characters."'
    ),
    'NIS2 Art.21(2)(j): JWT_EXP={exp}s exceeds 1 hour': (
        'Find the GOTRUE_JWT_EXP environment variable and set its value to 3600 (1 hour). '
        'This limits session token lifetime to a maximum of 1 hour.'
    ),
    'NIS2 Art.21(2)(j): No brute-force protection configured': (
        'Add GOTRUE_RATE_LIMIT_EMAIL_SENT=10 and GOTRUE_RATE_LIMIT_VERIFY=5 environment '
        'variables to the auth/supabase service in docker-compose.yml to enable '
        'built-in rate limiting on authentication attempts.'
    ),
    'NIS2 Art.21(2)(j): Email verification disabled': (
        'Find GOTRUE_MAILER_AUTOCONFIRM in docker-compose.yml and set it to "false". '
        'This ensures users must verify their email address before their account is active.'
    ),

    # ── NIS2 Art.21(2)(g) / cyber hygiene ────────────────────────────────────
    'NIS2 Art.21(2)(g): Default or weak database password in use': (
        'Find every default or weak password value in docker-compose.yml '
        '(e.g. "POSTGRES_PASSWORD: postgres", "POSTGRES_PASSWORD: password") '
        'and replace it with an environment variable reference: '
        '"POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}". '
        'Do this for every affected service (db, auth, etc). '
        'Add a comment above each replaced line: '
        '# Set POSTGRES_PASSWORD in .env to a random 24-char string'
    ),

    # ── NIS2 Art.21(2)(e) / network & headers ────────────────────────────────
    'NIS2 Art.21(2)(e): Missing HTTP security headers': (
        'Add the following headers to the globalHeaders section of staticwebapp.config.json: '
        '"X-Frame-Options": "DENY", '
        '"X-Content-Type-Options": "nosniff", '
        '"Referrer-Policy": "strict-origin-when-cross-origin", '
        '"Permissions-Policy": "geolocation=(), microphone=(), camera=()".'
    ),
    'NIS2 Art.21(2)(e): CORS allows all origins (*)': (
        'Replace the wildcard Access-Control-Allow-Origin: * header with a specific '
        'allowed origin. Use the production domain, e.g. "https://yourapp.azurestaticapps.net". '
        'If multiple origins are needed, implement origin validation in a custom route rule.'
    ),
    'NIS2 Art.21(2)(e): No Content-Security-Policy header': (
        'Add a Content-Security-Policy header to the globalHeaders section: '
        '"Content-Security-Policy": "default-src \'self\'; script-src \'self\'; '
        'connect-src \'self\' https://*.supabase.co; img-src \'self\' data: https:; '
        'style-src \'self\' \'unsafe-inline\'"'
    ),

    # ── NIS2 Audit / audit logging ────────────────────────────────────────────
    'NIS2 Audit: Audit logs may be mutable': (
        'Add a trigger to prevent UPDATE and DELETE on the audit_events table: '
        'CREATE OR REPLACE FUNCTION prevent_audit_mutation() RETURNS trigger AS $$ '
        'BEGIN RAISE EXCEPTION \'Audit log is immutable\'; END; $$ LANGUAGE plpgsql; '
        'CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON audit_events '
        'FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();'
    ),
    'NIS2 Audit: No audit log retention policy': (
        'Add a pg_cron or scheduled function to delete audit_events older than 90 days: '
        'CREATE OR REPLACE FUNCTION purge_old_audit_logs() RETURNS void AS $$ '
        'BEGIN DELETE FROM audit_events WHERE created_at < NOW() - INTERVAL \'90 days\'; END; '
        '$$ LANGUAGE plpgsql; '
        'Then schedule it: SELECT cron.schedule(\'purge-audit\', \'0 2 * * *\', \'SELECT purge_old_audit_logs()\');'
    ),
    'NIS2 Audit: Audit log export button has no implementation': (
        'Implement the export button handler to fetch all audit_events and download as CSV. '
        'Query: const { data } = await supabase.from("audit_events").select("*").order("created_at", { ascending: false }); '
        'Convert to CSV: const csv = [Object.keys(data[0]).join(","), ...data.map(r => Object.values(r).join(","))].join("\\n"); '
        'Trigger download: const blob = new Blob([csv], { type: "text/csv" }); '
        'const url = URL.createObjectURL(blob); '
        'const a = document.createElement("a"); a.href = url; a.download = "audit-log.csv"; a.click();'
    ),
    'NIS2 Audit: Login events not recorded in audit log': (
        'After every successful supabase.auth.signInWithPassword call, insert a row: '
        'supabase.from("audit_events").insert({ action: "login", user_id: data.user.id, '
        'ip_address: null, metadata: {} }); '
        'Use fire-and-forget (no await).'
    ),
    'NIS2 Audit: Logout events not recorded in audit log': (
        'Before calling supabase.auth.signOut(), get the current user with '
        'supabase.auth.getUser() and insert a row: '
        'supabase.from("audit_events").insert({ action: "logout", user_id: user.id, '
        'ip_address: null, metadata: {} }); '
        'Use fire-and-forget (no await).'
    ),
    'NIS2 Audit: Failed login attempts not logged': (
        'In the catch block of supabase.auth.signInWithPassword, before (or after) any '
        'existing error handling, insert a row: '
        'supabase.from("audit_events").insert({ action: "failed_login", user_id: null, '
        'ip_address: null, metadata: { error: error.message } }); '
        'Use fire-and-forget (no await, no try/catch needed).'
    ),
}


# Prefix-based fallback for issue titles that contain dynamic values (e.g. measured numbers)
_ISSUE_INSTRUCTION_PREFIXES: list[tuple[str, str]] = [
    (
        'NIS2 Art.21(2)(j): Password minLength is ',
        'Find the password input field and set minLength to 12. '
        'Add helper text: "Password must be at least 12 characters."',
    ),
    (
        'NIS2 Art.21(2)(j): JWT_EXP=',
        'Find the GOTRUE_JWT_EXP environment variable and set its value to 3600 (1 hour).',
    ),
    (
        'NIS2 Art.21(2)(c): Only ',
        'Add a healthcheck block to every service that is missing one. '
        'For Postgres: test: ["CMD-SHELL", "pg_isready -U postgres"], interval: 30s, timeout: 10s, retries: 3. '
        'For Kong/API: test: ["CMD", "curl", "-f", "http://localhost:8000/status"].',
    ),
]


def _get_instruction(issue: dict) -> str:
    title = issue['title']
    if title in ISSUE_INSTRUCTIONS:
        return ISSUE_INSTRUCTIONS[title]
    for prefix, instruction in _ISSUE_INSTRUCTION_PREFIXES:
        if title.startswith(prefix):
            return instruction
    return issue.get('fix', 'Apply the suggested fix.')


def _build_prompt(file_path: str, file_extension: str, content: str, issues: list[dict]) -> str:
    issue_lines = '\n'.join(
        f'  {i+1}. [{iss["severity"].upper()}] {iss["title"]}\n'
        f'     Description: {iss["description"]}\n'
        f'     Instruction: {_get_instruction(iss)}'
        for i, iss in enumerate(issues)
    )

    return f"""You are a senior React/TypeScript engineer fixing production code issues.

FILE: {file_path}

ISSUES TO FIX (fix ALL of them):
{issue_lines}

CURRENT FILE CONTENT:
```{file_extension}
{content}
```

RULES:
- Fix every issue listed above
- Do NOT break any existing functionality
- Do NOT add unrelated changes, comments, or console.logs
- Do NOT wrap your response in markdown code blocks
- Return ONLY the complete, fixed file content — nothing else"""


def _build_new_file_prompt(issue: dict, project_path: Path) -> tuple[str, str]:
    """Returns (suggested_path, prompt) for issues that need a brand-new file."""
    title = issue['title']

    if title == 'No error boundaries':
        path = 'src/components/ErrorBoundary.tsx'
        prompt = (
            'Write a complete React TypeScript ErrorBoundary class component.\n'
            'It should catch any render error and display a friendly fallback UI.\n'
            'Export it as default.\n'
            'Return ONLY the file content, no markdown, no explanation.'
        )
        return path, prompt

    if title == 'No test files found':
        # Collect existing source files to give Claude context
        src_dir = project_path / 'src'
        src_files: list[str] = []
        if src_dir.exists():
            for f in sorted(src_dir.rglob('*.tsx')):
                rel = f.relative_to(project_path)
                if not any(part.startswith('.') for part in rel.parts):
                    src_files.append(str(rel))
        src_listing = '\n'.join(f'  {p}' for p in src_files[:20]) or '  (no .tsx files found)'

        path = 'src/__tests__/App.test.tsx'
        prompt = (
            'Write a comprehensive React TypeScript test file using Vitest and @testing-library/react.\n'
            'The project has these source files:\n'
            f'{src_listing}\n\n'
            'Requirements:\n'
            '- Import from "vitest" (describe, it, expect, vi)\n'
            '- Import from "@testing-library/react" (render, screen, fireEvent, waitFor)\n'
            '- Write at least 5 meaningful tests covering: component rendering, user interactions, '
            'and basic auth flow (if useAuth or Auth component exists).\n'
            '- Use realistic assertions (screen.getByText, screen.getByRole, etc.)\n'
            '- Mock supabase with vi.mock("@/integrations/supabase/client")\n'
            '- Export nothing — this is a test file only.\n'
            'Return ONLY the file content, no markdown, no explanation.'
        )
        return path, prompt

    if title == 'NIS2 Art.21(2)(e): No tests for authentication logic':
        # Read useAuth hook if it exists to give Claude real context
        use_auth_path = project_path / 'src' / 'hooks' / 'useAuth.tsx'
        auth_page_path = project_path / 'src' / 'pages' / 'Auth.tsx'
        context_parts = []
        for p in (use_auth_path, auth_page_path):
            if p.exists():
                rel = p.relative_to(project_path)
                context_parts.append(f'// {rel}\n{p.read_text(encoding="utf-8")[:2000]}')
        context = '\n\n'.join(context_parts) or '// No auth source files found — write generic tests.'

        path = 'src/hooks/__tests__/useAuth.test.tsx'
        prompt = (
            'Write a Vitest + @testing-library/react test file for authentication logic.\n\n'
            'RELEVANT SOURCE FILES:\n'
            f'{context}\n\n'
            'Requirements:\n'
            '- File path: src/hooks/__tests__/useAuth.test.tsx\n'
            '- Import from "vitest" (describe, it, expect, vi, beforeEach)\n'
            '- Mock supabase with vi.mock("@/integrations/supabase/client")\n'
            '- Write at least 6 tests covering:\n'
            '  1. Successful sign-in sets the user state\n'
            '  2. Failed sign-in (wrong password) surfaces an error\n'
            '  3. Sign-out clears the user state\n'
            '  4. Session is loaded on mount (initial auth state)\n'
            '  5. MFA enrolment function is exported (if present in source)\n'
            '  6. Audit log insert is called after sign-in (if present in source)\n'
            '- Export nothing — test file only.\n'
            'Return ONLY the file content, no markdown, no explanation.'
        )
        return path, prompt

    # Generic fallback
    return '', ''


class AIFixError(Exception):
    """Raised when the Claude API call fails."""
    pass


def _call_claude(client: anthropic.Anthropic, model: str, max_tokens: int, prompt: str) -> str:
    """Call Claude and handle common API errors with friendly messages."""
    import time
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                model=model,
                max_tokens=max_tokens,
                messages=[{'role': 'user', 'content': prompt}],
            )
            return response.content[0].text.strip()
        except anthropic.AuthenticationError:
            raise AIFixError('Invalid API key. Check your ANTHROPIC_API_KEY environment variable.')
        except anthropic.BadRequestError as e:
            msg = str(e)
            if 'credit balance is too low' in msg or 'insufficient_quota' in msg.lower():
                raise AIFixError(
                    'Your Anthropic account has no credits.\n'
                    '  → Add credits at: https://console.anthropic.com/settings/billing\n'
                    '  → Free tier: $5 on sign-up. API calls for this tool cost < $0.01 each.'
                )
            raise AIFixError(f'API bad request: {e}')
        except anthropic.RateLimitError:
            raise AIFixError('Rate limit hit. Wait a moment and try again.')
        except anthropic.APIConnectionError:
            raise AIFixError('Cannot reach Anthropic API. Check your internet connection.')
        except anthropic.APIStatusError as e:
            if e.status_code == 529 and attempt < max_retries - 1:
                wait = 10 * (attempt + 1)
                print(f'  ⚠  Anthropic API overloaded, retrying in {wait}s '
                      f'(attempt {attempt + 1}/{max_retries})...')
                time.sleep(wait)
                continue
            raise AIFixError(
                f'Anthropic API overloaded (529). Try again in a minute.'
            ) from e


def _strip_fences(text: str) -> str:
    """Remove accidental markdown code fences Claude sometimes adds."""
    if text.startswith('```'):
        lines = text.splitlines()
        return '\n'.join(lines[1:-1] if lines[-1].strip() == '```' else lines[1:])
    return text


def fix_file_with_claude(
    project_path: Path,
    file_path: str,
    issues: list[dict],
    model: str = 'claude-haiku-4-5-20251001',
) -> str:
    """
    Send one file + all its issues to Claude.
    Returns the fixed file content as a string.
    Raises AIFixError on API failure.
    """
    client = anthropic.Anthropic(api_key=os.environ.get('ANTHROPIC_API_KEY'))

    full_path = project_path / file_path
    content = full_path.read_text(encoding='utf-8') if full_path.exists() else ''
    ext = Path(file_path).suffix.lstrip('.')

    prompt = _build_prompt(file_path, ext, content, issues)
    return _strip_fences(_call_claude(client, model, 8096, prompt))


def create_new_file_with_claude(
    project_path: Path,
    issue: dict,
    model: str = 'claude-haiku-4-5-20251001',
) -> tuple[str, str]:
    """
    For issues that need a new file (e.g. ErrorBoundary).
    Returns (relative_file_path, file_content).
    Raises AIFixError on API failure.
    """
    client = anthropic.Anthropic(api_key=os.environ.get('ANTHROPIC_API_KEY'))

    file_path, prompt = _build_new_file_prompt(issue, project_path)
    if not file_path:
        return '', ''

    content = _strip_fences(_call_claude(client, model, 4096, prompt))

    return file_path, content


def needs_new_file(issue_title: str) -> bool:
    return issue_title in NEW_FILE_ISSUES

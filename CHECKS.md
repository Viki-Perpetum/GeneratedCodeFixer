# Lovable Analyzer — Overzicht van alle checks en fixes

Dit document beschrijft alle checks die de analyzer uitvoert en welke fixes de fixer kan toepassen.

**Legenda fix-type:**
- 🔧 **Deterministic** — Veilige, voorspelbare Python fix (geen AI nodig)
- 🤖 **AI** — Claude API genereert of past code aan
- 📝 **AI (new file)** — Claude genereert een volledig nieuw bestand
- ❌ **Geen fix** — Handmatig actie vereist of niet automatiseerbaar

---

## a) General — Codekwaliteit

### Security (`checks/security.py`)

| Check | Severity | Fix |
|---|---|---|
| Hardcoded secret in source code | critical | 🔧 |
| `.env` file not in `.gitignore` | critical | 🔧 |
| Missing `X-Frame-Options` header | medium | 🔧 |
| Missing `X-Content-Type-Options` header | medium | 🔧 |
| Missing `Strict-Transport-Security` header | medium | 🔧 |
| Auth token stored in `localStorage` | high | 🤖 |
| `dangerouslySetInnerHTML` usage (XSS risk) | high | 🤖 |
| PostgreSQL port 5432 exposed publicly | high | 🤖 |

### Testing (`checks/testing.py`)

| Check | Severity | Fix |
|---|---|---|
| No test files found | critical | 📝 |
| No test framework installed | high | 🔧 |
| No test script configured in `package.json` | medium | 🔧 |
| No CI/CD workflow found | medium | ❌ |
| CI/CD workflows don't run tests | medium | ❌ |
| No E2E testing framework | low | ❌ |

### Performance (`checks/performance.py`)

| Check | Severity | Fix |
|---|---|---|
| No code splitting implemented | high | 🤖 |
| `lazy()` without `<Suspense>` boundary | medium | 🤖 |
| Limited use of memoization | medium | ❌ |
| No pagination on data queries | medium | 🤖 |
| No bundle size analyzer | low | ❌ |

### Validation (`checks/validation.py`)

| Check | Severity | Fix |
|---|---|---|
| Forms without Zod validation schemas | high | 🤖 |
| Silent error handling (alleen `console.error`) | medium | 🤖 |
| No error boundaries | medium | 📝 |

### Infrastructure (`checks/infrastructure.py`)

| Check | Severity | Fix |
|---|---|---|
| Missing `.env.example` template | high | 🔧 |
| Hardcoded database password | critical | 🤖 |
| Internal services exposed to host | medium | 🤖 |
| CORS not explicitly configured | low | 🤖 |

### Audit (`checks/audit.py`)

| Check | Severity | Fix |
|---|---|---|
| No error monitoring service (Sentry) | medium | 🤖 |
| Login events not audited | high | 🤖 |
| `console.log` statements in production code | low | ❌ |

---

## b) NIS2 — Article 21 Compliance

### Art.21(2)(a) — Risk Management & Security Policies

| Check | Severity | Fix |
|---|---|---|
| No security policy document (`SECURITY.md`) | medium | 🔧 |
| No vulnerability disclosure policy | medium | 🔧 |
| `SECURITY.md` lacks disclosure procedure | low | 🤖 |
| No automated dependency vulnerability scanning | medium | 🔧 |

### Art.21(2)(b) — Incident Handling

| Check | Severity | Fix |
|---|---|---|
| No incident detection system (Sentry) | high | 🔧 |
| Sentry not initialised in `main.tsx` | medium | 🤖 |
| No incident response procedure documented | high | 🔧 |
| Incident response doc missing NIS2 reporting timeframes | medium | 🤖 |

### Art.21(2)(c) — Business Continuity & Disaster Recovery

| Check | Severity | Fix |
|---|---|---|
| No database backup strategy | high | 🤖 |
| No backup/disaster recovery documentation | medium | 🔧 |
| Services missing health checks | medium | 🤖 |
| No production Docker Compose override | medium | 🔧 |

### Art.21(2)(d) — Supply Chain Security

| Check | Severity | Fix |
|---|---|---|
| No dependency lockfile found | high | 🔧 |
| Unpinned (wildcard) dependencies | medium | 🔧 |
| No automated dependency audit (`npm audit`) | medium | 🔧 |
| No SBOM or vendor security policy | high | 🔧 |
| Third-party services not assessed | medium | 🔧 |
| Custom npm registry configured | medium | 🔧 |

### Art.21(2)(e) Network — Network Security

| Check | Severity | Fix |
|---|---|---|
| Database port directly exposed | high | 🤖 |
| Supabase Studio exposed without dev restriction | medium | 🤖 |
| No rate limiting on API gateway | high | 🤖 |
| Missing HTTP security headers | high | 🔧 |
| CORS allows all origins (`*`) | high | 🤖 |
| API routes allow anonymous access | medium | 🤖 |
| No `Content-Security-Policy` header | high | 🤖 |

### Art.21(2)(e) Dev — Secure Development

| Check | Severity | Fix |
|---|---|---|
| No CI/CD pipeline found | high | 🔧 |
| No security scanning in CI/CD pipeline | high | 🔧 |
| No ESLint security plugin | low | 🔧 |
| No tests for authentication logic | medium | 📝 |
| `console.log` in production source files | low | ❌ |

### Art.21(2)(f) — Effectiveness Assessment

| Check | Severity | Fix |
|---|---|---|
| No security audit documentation | high | 🔧 |
| No penetration testing record | medium | 🔧 |
| No CI/CD security gates | high | 🔧 |
| No security metrics or KPIs defined | low | 🔧 |
| No security review cycle defined | low | 🔧 |

### Art.21(2)(g) — Basic Cyber Hygiene & Training

| Check | Severity | Fix |
|---|---|---|
| Default/weak database password in use | critical | 🤖 |
| No security awareness training documented | medium | 🔧 |
| No secure coding guidelines (`CONTRIBUTING.md`) | low | 🔧 |
| No linting configuration found | medium | 🔧 |
| No pre-commit hooks configured (Husky) | low | 🔧 |
| Debug statements in production source files | low | 🔧 |

### Art.21(2)(h) — Cryptography & Data Protection

| Check | Severity | Fix |
|---|---|---|
| `.env` not in `.gitignore` | critical | 🔧 |
| Possible hardcoded secret in source code | critical | 🤖 |
| Hardcoded JWT tokens in `kong.yml` | critical | 🤖 |
| No `.env.example` found | low | 🔧 |
| Auth tokens stored in `localStorage` | high | 🤖 |
| Missing HSTS header | high | 🔧 |
| CSP references stale Supabase URL | medium | 🤖 |
| CSP contains `unsafe-eval` | high | 🤖 |

### Art.21(2)(i) — Access Control

| Check | Severity | Fix |
|---|---|---|
| Row Level Security not enabled | critical | 🤖 |
| Admin routes not confirmed as protected | high | 🤖 |
| `SERVICE_ROLE_KEY` referenced in frontend code | critical | ❌ |
| No access review mechanism found | medium | ❌ |

### Art.21(2)(j) — MFA & Authentication Security

| Check | Severity | Fix |
|---|---|---|
| No MFA implemented | critical | 🤖 |
| No MFA challenge in sign-in flow | critical | 🤖 |
| MFA enrollment component missing | critical | 📝 |
| MFA challenge component missing | critical | 📝 |
| MFA enrollment not connected to any page | critical | 🤖 |
| MFA challenge not wired into router | critical | 🤖 |
| MFA setup not reachable from navigation | critical | 🤖 |
| No `minLength` on password field (min 12) | high | 🤖 |
| JWT expiration exceeds 1 hour | medium | 🤖 |
| No brute-force protection configured | high | 🤖 |
| Email verification disabled | high | 🔧 |

### NIS2 Audit — Audit Logging & Monitoring

| Check | Severity | Fix |
|---|---|---|
| `audit_events` table not defined in migrations | critical | 📝 |
| Audit log never written (no insert calls) | critical | 🤖 |
| Login events not recorded in audit log | high | 🤖 |
| Logout events not recorded in audit log | high | 🤖 |
| Failed login attempts not logged | high | 🤖 |
| Audit logs may be mutable (no immutability trigger) | high | 🤖 |
| No audit log retention policy | medium | 🤖 |
| Audit log export button has no implementation | medium | 🤖 |
| No real-time monitoring service | high | 🔧 |

---

## c) Extras — Optionele checks

### Microsoft SSO — Azure AD / Entra ID (`checks/extras/microsoft_sso.py`)

| Check | Severity | Fix | Manual steps |
|---|---|---|---|
| `@azure/msal-browser` not installed | critical | 🔧 | — |
| `@azure/msal-react` not installed | high | 🔧 | — |
| Azure Client ID not configured | critical | 🔧 | Azure Portal: App Registration aanmaken |
| Azure Tenant ID not configured | high | 🔧 | Azure Portal: Tenant ID opzoeken |
| Azure env vars contain placeholder values | high | ❌ | Azure Portal: echte credentials invullen |
| No MSAL configuration found (`authConfig.ts`) | critical | 📝 | — |
| App not wrapped in `<MsalProvider>` | high | 🔧 | — |
| No `useMsal` hook found | high | 📝 | — |
| No login method invoked (`loginPopup`/`loginRedirect`) | high | 🤖 | — |
| Login button component not used in any page | medium | 🤖 | — |
| No `redirectUri` configured in MSAL config | medium | 🤖 | Azure Portal: redirect URI toevoegen |
| Auth tokens manually stored in `localStorage` | high | 🤖 | — |
| MSAL `cacheLocation` set to `localStorage` | medium | 🤖 | — |

### Handmatige stappen voor werkende Microsoft SSO

Na het draaien van de fixer moet je nog het volgende handmatig doen:

1. **Azure Portal** — App Registration aanmaken
   - Ga naar https://portal.azure.com → Azure Active Directory → App registrations
   - Klik "New registration", kies single-/multi-tenant
   - Redirect URI: `http://localhost:5173` (SPA type)
   - Kopieer de **Application (client) ID** en **Directory (tenant) ID**

2. **`.env` invullen** — Echte waarden zetten
   ```
   VITE_AZURE_CLIENT_ID=<jouw-client-id>
   VITE_AZURE_TENANT_ID=<jouw-tenant-id>
   VITE_AZURE_REDIRECT_URI=http://localhost:5173
   ```

3. **Production redirect URI** — In Azure Portal ook de productie-URL toevoegen

> **Note:** `main.tsx` wrappen in `<MsalProvider>` en het plaatsen van de login button worden automatisch gedaan door de fixer (🔧 deterministic / 🤖 AI fix).

---

## Scoring

Elke check die een issue vindt verlaagt de categorie-score:

| Severity | Score penalty |
|---|---|
| Critical | −20 punten |
| High | −10 punten |
| Medium | −5 punten |
| Low | −2 punten |

De overall score per rapport is het gemiddelde van alle categorie-scores.

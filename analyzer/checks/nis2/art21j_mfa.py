"""
NIS2 Article 21(2)(j) - Multi-Factor Authentication & Secured Communications

Requires: use of MFA or continuous authentication solutions,
secured voice/video/text communications, and strong access controls.
"""
import re
from ..base import BaseChecker


class Art21jChecker(BaseChecker):
    """NIS2 Art.21(2)(j) - MFA & Authentication Security"""

    def run(self):
        self._check_mfa_implemented()
        self._check_mfa_challenge_on_login()
        self._check_mfa_enrollment_component()
        self._check_mfa_challenge_component()
        self._check_mfa_enrollment_wired()
        self._check_mfa_challenge_wired()
        self._check_mfa_navigation_accessible()
        self._check_password_minimum_length()
        self._check_password_complexity_validation()
        self._check_session_timeout_configured()
        self._check_jwt_expiry_reasonable()
        self._check_account_lockout_on_failed_attempts()
        self._check_email_autoconfirm_disabled()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _auth_content(self):
        return self.read_file('src/hooks/useAuth.tsx')

    def _auth_page_content(self):
        return self.read_file('src/pages/Auth.tsx')

    def _all_src(self):
        files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        return '\n'.join(self.read_file(f) for f in files)

    def _check_mfa_implemented(self):
        content = self._auth_content()
        has_mfa = 'mfa' in content.lower() or 'totp' in content.lower() or 'enrollFactor' in content
        if not has_mfa:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): No MFA implemented',
                'Multi-factor authentication is mandatory under NIS2. No TOTP or MFA enrolment found '
                'in useAuth.tsx. The fixer updates the hook AND generates the required UI components.',
                file_path='src/hooks/useAuth.tsx',
                fix='Add supabase.auth.mfa.enroll() and challengeAndVerify() to the sign-in flow.',
                manual_steps=(
                    '1. Enable MFA in your Supabase instance:\n'
                    '   • Local stack: add GOTRUE_MFA_TOTP_ENABLED: "true" in docker-compose.yml,\n'
                    '     then run: docker compose up -d --force-recreate\n'
                    '   • Supabase cloud: Dashboard → Authentication → Policies → enable MFA\n'
                    '2. Add <MFAEnrollment /> to your user settings/profile page\n'
                    '3. After login, check session assurance level and redirect to <MFAChallenge />\n'
                    '   if the user has MFA enabled but has not yet completed the challenge'
                )
            )

    def _check_mfa_challenge_on_login(self):
        content = self._auth_content()
        has_challenge = 'challengeAndVerify' in content or 'challenge' in content.lower()
        if not has_challenge:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): No MFA challenge in sign-in flow',
                'No MFA challenge triggered after password verification.',
                file_path='src/hooks/useAuth.tsx',
                fix='Add supabase.auth.mfa.challengeAndVerify() after password login.',
                manual_steps=(
                    '1. After signIn() succeeds, check session.user.factors array\n'
                    '2. If the user has TOTP factors, redirect them to your MFA challenge route\n'
                    '3. Only grant access to protected routes after MFA is verified'
                )
            )

    def _check_mfa_enrollment_component(self):
        """MFA enrollment UI must exist so users can register their TOTP device."""
        has_enroll = any(self.file_exists(p) for p in (
            'src/components/auth/MFAEnrollment.tsx',
            'src/components/MFAEnrollment.tsx',
            'src/components/auth/MfaEnrollment.tsx',
            'src/pages/MFASetup.tsx',
        )) or any(
            'mfa' in f.name.lower() and 'enroll' in f.name.lower()
            for f in self.find_files('src/**/*.tsx')
        )
        if not has_enroll:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): MFA enrollment component missing',
                'No MFA enrollment UI found. The fixer will generate '
                'src/components/auth/MFAEnrollment.tsx AND wire it into your settings page.',
                fix='Generate src/components/auth/MFAEnrollment.tsx with Supabase TOTP enrollment.'
            )

    def _check_mfa_challenge_component(self):
        """MFA challenge UI must exist for the login flow to enforce MFA."""
        has_challenge_ui = any(self.file_exists(p) for p in (
            'src/components/auth/MFAChallenge.tsx',
            'src/components/MFAChallenge.tsx',
            'src/components/auth/MfaChallenge.tsx',
            'src/pages/MFAChallenge.tsx',
        )) or any(
            'mfa' in f.name.lower() and ('challenge' in f.name.lower() or 'verify' in f.name.lower())
            for f in self.find_files('src/**/*.tsx')
        )
        if not has_challenge_ui:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): MFA challenge component missing',
                'No MFA challenge/verify UI found. The fixer will generate '
                'src/components/auth/MFAChallenge.tsx AND wire it into your router.',
                fix='Generate src/components/auth/MFAChallenge.tsx with TOTP code verification.'
            )

    def _check_mfa_enrollment_wired(self):
        """MFAEnrollment must be imported somewhere in the app, not just exist as a file."""
        component_file_names = {'MFAEnrollment.tsx', 'MfaEnrollment.tsx'}
        has_file = any(self.file_exists(p) for p in (
            'src/components/auth/MFAEnrollment.tsx',
            'src/components/MFAEnrollment.tsx',
            'src/components/auth/MfaEnrollment.tsx',
            'src/pages/MFASetup.tsx',
        ))
        if not has_file:
            return  # handled by _check_mfa_enrollment_component

        all_tsx = self.find_files('src/**/*.tsx')
        # Require actual JSX usage (<MFAEnrollment), not just an import, in a non-admin file
        is_used_in_user_page = any(
            '<MFAEnrollment' in self.read_file(f)
            for f in all_tsx
            if f.name not in component_file_names
            and 'admin' not in str(f).lower()
        )
        if not is_used_in_user_page:
            # Prefer non-admin settings pages; if none, fall back to App.tsx
            settings_file = next((
                p for p in (
                    'src/pages/Settings.tsx', 'src/pages/Profile.tsx',
                    'src/pages/Account.tsx', 'src/pages/UserSettings.tsx',
                    'src/pages/Security.tsx',
                )
                if self.file_exists(p)
            ), None)
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): MFA enrollment not connected to any page',
                'MFAEnrollment.tsx is not rendered in any user-accessible page '
                '(admin pages do not count — regular users cannot reach them). '
                'The fixer will add it to a user-facing settings or security page.',
                file_path=settings_file or 'src/App.tsx',
                fix='Import <MFAEnrollment /> and render it visibly in a non-admin user page.'
            )

    def _check_mfa_challenge_wired(self):
        """MFAChallenge must be in a route, not just exist as a file."""
        component_file_names = {'MFAChallenge.tsx', 'MfaChallenge.tsx'}
        has_file = any(self.file_exists(p) for p in (
            'src/components/auth/MFAChallenge.tsx',
            'src/components/MFAChallenge.tsx',
            'src/components/auth/MfaChallenge.tsx',
            'src/pages/MFAChallenge.tsx',
        ))
        if not has_file:
            return  # handled by _check_mfa_challenge_component

        all_tsx = self.find_files('src/**/*.tsx')
        is_used = any(
            'MFAChallenge' in self.read_file(f)
            for f in all_tsx
            if f.name not in component_file_names
        )
        if not is_used:
            router_file = next((
                p for p in (
                    'src/App.tsx', 'src/router.tsx',
                    'src/routes.tsx', 'src/main.tsx',
                )
                if self.file_exists(p)
            ), None)
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): MFA challenge not wired into router',
                'MFAChallenge.tsx exists but is not in any route. '
                'After password login, users bypass MFA entirely.',
                file_path=router_file or 'src/App.tsx',
                fix='Add a /mfa-challenge route rendering <MFAChallenge />. '
                    'After signIn(), redirect there if session.user.factors.length > 0.'
            )

    def _check_mfa_navigation_accessible(self):
        """MFA setup must be reachable from navigation for ALL users — not just admins."""
        has_file = any(self.file_exists(p) for p in (
            'src/components/auth/MFAEnrollment.tsx',
            'src/components/MFAEnrollment.tsx',
        ))
        if not has_file:
            return

        # Find the sidebar/nav component
        nav_file = next((
            p for p in (
                'src/components/layout/AppSidebar.tsx',
                'src/components/layout/Sidebar.tsx',
                'src/components/layout/Navbar.tsx',
                'src/components/layout/AppLayout.tsx',
                'src/components/Navbar.tsx',
                'src/components/Sidebar.tsx',
            )
            if self.file_exists(p)
        ), None)

        nav_content = self.read_file(nav_file) if nav_file else ''
        has_nav_link = any(k in nav_content.lower() for k in (
            'mfa', 'security', '/settings', '/profile', '/account', 'two-factor', '2fa',
        ))

        # Also accept a dedicated non-admin route in App.tsx that renders MFAEnrollment
        app_content = self.read_file('src/App.tsx')
        has_mfa_route = (
            any(f'path="/{k}"' in app_content or f"path='/{k}'" in app_content
                for k in ('security', 'profile', 'account'))
            and 'MFAEnrollment' in app_content
        )

        if not has_nav_link and not has_mfa_route:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(j): MFA setup not reachable from navigation',
                'MFAEnrollment exists but no navigation link leads a regular user to it. '
                'Users cannot enable MFA because the page is not accessible from the UI. '
                'The fixer will add a Security Settings link to the sidebar and a /security route.',
                file_path=nav_file or 'src/App.tsx',
                fix='Add a "Security" nav item to the sidebar linking to /security, '
                    'and a /security route in App.tsx that renders <MFAEnrollment />.'
            )

    def _check_password_minimum_length(self):
        content = self._auth_page_content()
        min_lengths = re.findall(r'minLength[=\s{:]+["\']?(\d+)', content)
        lengths = [int(x) for x in min_lengths]
        if not lengths:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(j): No minLength on password field',
                'No minLength attribute found on password input in Auth.tsx.',
                file_path='src/pages/Auth.tsx',
                fix='Set minLength={12} on the password input field.'
            )
        elif max(lengths) < 12:
            self.add_issue(
                'high',
                f'NIS2 Art.21(2)(j): Password minLength is {max(lengths)}, must be >= 12',
                'NIS2 recommends a minimum password length of 12 characters.',
                file_path='src/pages/Auth.tsx',
                fix='Set minLength={12} on the password input and add a Zod schema with complexity rules.'
            )

    def _check_password_complexity_validation(self):
        content = self._all_src()
        has_complexity = (
            bool(re.search(r'[A-Z].*[0-9]|[0-9].*[A-Z]|(?=.*\W)', content))
            or 'uppercase' in content.lower()
            or 'special' in content.lower()
            or bool(re.search(r'z\.string\(\).*regex|password.*regex', content))
        )
        if not has_complexity:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(j): No password complexity validation',
                'No complexity rules found for passwords (uppercase, number, special character).',
                fix='Require uppercase, lowercase, number, and special character in password validation.'
            )

    def _check_session_timeout_configured(self):
        content = self._all_src()
        has_timeout = any(k in content.lower() for k in ('idle', 'timeout', 'inactivity')) \
                      or 'useIdleTimer' in content
        if not has_timeout:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(j): No session idle timeout',
                'No session idle timeout found. Sessions must expire after inactivity.',
                fix='Implement auto-logout after inactivity (e.g. 15-30 minutes) using useIdleTimer.'
            )

    def _check_jwt_expiry_reasonable(self):
        dc = self.read_file('docker-compose.yml')
        for exp in re.findall(r'JWT_EXP[:\s=]+["\']?(\d+)', dc):
            if int(exp) > 3600:
                self.add_issue(
                    'medium',
                    f'NIS2 Art.21(2)(j): JWT_EXP={exp}s exceeds 1 hour',
                    'Long-lived JWTs increase the window of opportunity after token compromise.',
                    file_path='docker-compose.yml',
                    fix='Set JWT_EXP to 3600 (1 hour) or less and use refresh tokens.'
                )

    def _check_account_lockout_on_failed_attempts(self):
        dc = self.read_file('docker-compose.yml')
        has_rate_limit = (
            'GOTRUE_RATE_LIMIT' in dc
            or 'rate_limit' in dc.lower()
            or 'MAX_FAILED_ATTEMPTS' in dc
        )
        if not has_rate_limit:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(j): No brute-force protection configured',
                'No account lockout or rate limiting for failed login attempts.',
                file_path='docker-compose.yml',
                fix='Add GOTRUE_RATE_LIMIT_EMAIL_SENT or configure Kong rate-limiting plugin.'
            )

    def _check_email_autoconfirm_disabled(self):
        dc = self.read_file('docker-compose.yml')
        if 'GOTRUE_MAILER_AUTOCONFIRM: "true"' in dc or "GOTRUE_MAILER_AUTOCONFIRM: 'true'" in dc:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(j): Email verification disabled',
                'GOTRUE_MAILER_AUTOCONFIRM is true — anyone can register without a valid email.',
                file_path='docker-compose.yml',
                fix='Set GOTRUE_MAILER_AUTOCONFIRM: "false" and configure an email provider.'
            )
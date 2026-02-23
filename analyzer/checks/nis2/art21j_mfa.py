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
                'Multi-factor authentication is mandatory under NIS2. No TOTP or MFA enrolment found.',
                file_path='src/hooks/useAuth.tsx',
                fix='Add supabase.auth.mfa.enroll() and challengeAndVerify() to the sign-in flow.'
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
                fix='Add supabase.auth.mfa.challengeAndVerify() after password login.'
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
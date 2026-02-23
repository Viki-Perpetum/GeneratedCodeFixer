"""
NIS2 Article 21(2)(e) - Security in Network and Information Systems
NIS2 Article 21(2)(i) - Secured Communications

Requires: network security controls, access restrictions,
rate limiting, and secure communication channels.
"""
from ..base import BaseChecker


class Art21eNetworkChecker(BaseChecker):
    """NIS2 Art.21(2)(e)/(i) - Network Security & Secured Communications"""

    def run(self):
        self._check_database_port_not_exposed()
        self._check_studio_not_exposed_in_production()
        self._check_rate_limiting_configured()
        self._check_security_headers_present()
        self._check_cors_not_wildcard()
        self._check_api_routes_not_publicly_open()
        self._check_content_security_policy_present()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_database_port_not_exposed(self):
        dc = self.read_file('docker-compose.yml')
        if '5432:5432' in dc:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(e): Database port directly exposed',
                'PostgreSQL port 5432 is exposed — allows bypassing the API gateway and all RLS policies.',
                file_path='docker-compose.yml',
                fix='Remove the "5432:5432" ports mapping from the db service.'
            )

    def _check_studio_not_exposed_in_production(self):
        dc = self.read_file('docker-compose.yml')
        if '3000:3000' in dc:
            if 'profiles:' not in dc and 'STUDIO_' not in dc:
                self.add_issue(
                    'medium',
                    'NIS2 Art.21(2)(e): Supabase Studio exposed without dev restriction',
                    'Studio (port 3000) exposes the full database admin UI. '
                    'Must be restricted to development only.',
                    file_path='docker-compose.yml',
                    fix='Add a Docker Compose profile (e.g. profiles: [dev]) to the studio service.'
                )

    def _check_rate_limiting_configured(self):
        kong = self.read_file('volumes/api/kong.yml')
        if kong and 'rate-limiting' not in kong and 'rate_limiting' not in kong:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(e): No rate limiting on API gateway',
                'Kong has no rate-limiting plugin. API is vulnerable to brute-force and DoS attacks.',
                file_path='volumes/api/kong.yml',
                fix='Add the rate-limiting plugin to Kong auth and rest service routes.'
            )

    def _check_security_headers_present(self):
        if not self.file_exists('staticwebapp.config.json'):
            return
        import json
        try:
            config = json.loads(self.read_file('staticwebapp.config.json'))
        except (json.JSONDecodeError, ValueError):
            return
        headers = config.get('globalHeaders', {})
        missing = []
        if 'X-Frame-Options' not in headers:
            missing.append('X-Frame-Options (prevents clickjacking)')
        if 'X-Content-Type-Options' not in headers:
            missing.append('X-Content-Type-Options (prevents MIME sniffing)')
        if 'Strict-Transport-Security' not in headers:
            missing.append('Strict-Transport-Security (enforces HTTPS)')
        if missing:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(i): Missing HTTP security headers',
                f'Missing headers: {", ".join(missing)}',
                file_path='staticwebapp.config.json',
                fix='Add the missing headers to globalHeaders in staticwebapp.config.json.'
            )

    def _check_cors_not_wildcard(self):
        if not self.file_exists('staticwebapp.config.json'):
            return
        import json
        try:
            config = json.loads(self.read_file('staticwebapp.config.json'))
        except (json.JSONDecodeError, ValueError):
            return
        cors = config.get('globalHeaders', {}).get('Access-Control-Allow-Origin', '')
        if cors == '*':
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(i): CORS allows all origins (*)',
                'Wildcard CORS allows any site to make credentialed requests.',
                file_path='staticwebapp.config.json',
                fix='Restrict Access-Control-Allow-Origin to specific allowed domains.'
            )

    def _check_api_routes_not_publicly_open(self):
        if not self.file_exists('staticwebapp.config.json'):
            return
        import json
        try:
            config = json.loads(self.read_file('staticwebapp.config.json'))
        except (json.JSONDecodeError, ValueError):
            return
        for route in config.get('routes', []):
            if route.get('route') == '/api/*':
                if 'anonymous' in route.get('allowedRoles', []):
                    self.add_issue(
                        'medium',
                        'NIS2 Art.21(2)(e): API routes allow anonymous access',
                        '/api/* allows unauthenticated requests in staticwebapp.config.json.',
                        file_path='staticwebapp.config.json',
                        fix='Restrict /api/* to "authenticated" role only.'
                    )

    def _check_content_security_policy_present(self):
        if not self.file_exists('staticwebapp.config.json'):
            return
        import json
        try:
            config = json.loads(self.read_file('staticwebapp.config.json'))
        except (json.JSONDecodeError, ValueError):
            return
        headers = config.get('globalHeaders', {})
        has_csp = any('content-security-policy' in k.lower() for k in headers)
        if not has_csp:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(i): No Content-Security-Policy header',
                'CSP is essential to prevent XSS attacks.',
                file_path='staticwebapp.config.json',
                fix='Add a Content-Security-Policy header to globalHeaders.'
            )

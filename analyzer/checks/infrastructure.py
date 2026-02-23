"""Infrastructure checker - analyzes deployment and infrastructure config"""
from .base import BaseChecker


class InfrastructureChecker(BaseChecker):
    """Checks for infrastructure and deployment issues"""

    def run(self):
        """Run all infrastructure checks"""
        self.check_env_template()
        self.check_docker_security()
        self.check_dependency_vulnerabilities()
        self.check_cors_config()

        return {
            'summary': self.get_summary(),
            'issues': self.issues
        }

    def check_env_template(self):
        """Check for .env.example template"""
        has_env = self.file_exists('.env')
        has_env_example = self.file_exists('.env.example')

        if has_env and not has_env_example:
            self.add_issue(
                'high',
                'Missing .env.example template',
                '.env file exists but no .env.example template for developers.',
                fix='Create .env.example with placeholder values (no real secrets)'
            )

    def check_docker_security(self):
        """Check Docker configuration security"""
        if self.file_exists('docker-compose.yml'):
            content = self.read_file('docker-compose.yml')

            # Check for hardcoded passwords
            if 'POSTGRES_PASSWORD:' in content and '${' not in content:
                self.add_issue(
                    'critical',
                    'Hardcoded database password',
                    'Database password is hardcoded in docker-compose.yml instead of using environment variables.',
                    file_path='docker-compose.yml',
                    fix='Use ${POSTGRES_PASSWORD} from .env file'
                )

            # Check for privileged containers
            if 'privileged: true' in content:
                self.add_issue(
                    'high',
                    'Privileged container detected',
                    'Container running in privileged mode is a security risk.',
                    file_path='docker-compose.yml',
                    fix='Remove privileged: true unless absolutely necessary'
                )

            # Check for exposed ports
            exposed_ports = []
            if '5432:5432' in content:
                exposed_ports.append('PostgreSQL (5432)')
            if '6379:6379' in content:
                exposed_ports.append('Redis (6379)')

            if exposed_ports:
                self.add_issue(
                    'medium',
                    'Internal services exposed',
                    f'Internal services are exposed: {", ".join(exposed_ports)}. Should only expose through gateway.',
                    file_path='docker-compose.yml',
                    fix='Remove port mappings, access only through Kong/nginx'
                )

    def check_dependency_vulnerabilities(self):
        """Check for outdated/vulnerable dependencies"""
        if self.file_exists('package-lock.json'):
            self.add_issue(
                'low',
                'Run npm audit',
                'Recommend running npm audit to check for known vulnerabilities.',
                fix='Run: npm audit fix'
            )

    def check_cors_config(self):
        """Check CORS configuration"""
        if self.file_exists('staticwebapp.config.json'):
            content = self.read_file('staticwebapp.config.json')

            if 'Access-Control-Allow-Origin' not in content:
                self.add_issue(
                    'low',
                    'CORS not explicitly configured',
                    'CORS policy not explicitly defined. May cause issues in production.',
                    file_path='staticwebapp.config.json',
                    fix='Add explicit CORS headers for API routes'
                )

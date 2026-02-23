"""Testing checker - analyzes test coverage and configuration"""
from .base import BaseChecker
import json


class TestingChecker(BaseChecker):
    """Checks for testing infrastructure and coverage"""

    def run(self):
        """Run all testing checks"""
        self.check_test_files()
        self.check_test_framework()
        self.check_ci_testing()
        self.check_e2e_tests()

        return {
            'summary': self.get_summary(),
            'issues': self.issues
        }

    def check_test_files(self):
        """Check for existence of test files"""
        src_files = list(self.find_files('src/**/*.tsx')) + list(self.find_files('src/**/*.ts'))
        test_files = list(self.find_files('src/**/*.test.ts*')) + list(self.find_files('src/**/*.spec.ts*'))

        # Exclude type definition files
        src_files = [f for f in src_files if not f.name.endswith('.d.ts')]

        if len(test_files) == 0:
            self.add_issue(
                'critical',
                'No test files found',
                f'Found {len(src_files)} source files but 0 test files. Test coverage is 0%.',
                fix='Add test files: install vitest, @testing-library/react, create __tests__ directories'
            )
        elif len(test_files) < len(src_files) * 0.3:
            coverage_pct = (len(test_files) / len(src_files) * 100) if src_files else 0
            self.add_issue(
                'high',
                'Low test coverage',
                f'Only {len(test_files)} test files for {len(src_files)} source files ({coverage_pct:.1f}% file coverage). Aim for at least 30%.',
                fix='Create test files for critical components: hooks, utilities, API calls'
            )

    def check_test_framework(self):
        """Check if test framework is configured"""
        if self.file_exists('package.json'):
            content = self.read_file('package.json')
            pkg = json.loads(content)

            dev_deps = pkg.get('devDependencies', {})
            scripts = pkg.get('scripts', {})

            has_test_framework = any(fw in dev_deps for fw in ['vitest', 'jest', '@testing-library/react'])
            has_test_script = 'test' in scripts

            if not has_test_framework:
                self.add_issue(
                    'high',
                    'No test framework installed',
                    'No testing framework (vitest, jest) found in devDependencies.',
                    file_path='package.json',
                    fix='Install: npm install -D vitest @testing-library/react @testing-library/jest-dom'
                )

            if not has_test_script:
                self.add_issue(
                    'medium',
                    'No test script configured',
                    'No "test" script found in package.json scripts.',
                    file_path='package.json',
                    fix='Add "test": "vitest" to scripts section'
                )

            # Check for vitest config
            if 'vitest' in dev_deps and not self.file_exists('vitest.config.ts'):
                self.add_issue(
                    'medium',
                    'Missing vitest configuration',
                    'Vitest is installed but no vitest.config.ts found.',
                    fix='Create vitest.config.ts with proper React testing setup'
                )

    def check_ci_testing(self):
        """Check for CI/CD test automation"""
        github_workflows = list(self.find_files('.github/workflows/*.yml')) + \
                          list(self.find_files('.github/workflows/*.yaml'))

        if not github_workflows:
            self.add_issue(
                'medium',
                'No CI/CD workflow found',
                'No GitHub Actions workflows found. Tests are not automated.',
                fix='Create .github/workflows/test.yml to run tests on push/PR'
            )
        else:
            # Check if any workflow runs tests
            has_test_workflow = False
            for workflow_file in github_workflows:
                content = self.read_file(workflow_file.relative_to(self.project_path))
                if 'npm test' in content or 'npm run test' in content or 'vitest' in content:
                    has_test_workflow = True
                    break

            if not has_test_workflow:
                self.add_issue(
                    'medium',
                    'CI/CD workflows don\'t run tests',
                    'GitHub Actions workflows exist but none run tests.',
                    fix='Add test step to workflow: run: npm test'
                )

    def check_e2e_tests(self):
        """Check for E2E testing setup"""
        e2e_tools = ['playwright', 'cypress', '@playwright/test']

        if self.file_exists('package.json'):
            content = self.read_file('package.json')
            pkg = json.loads(content)
            dev_deps = pkg.get('devDependencies', {})

            has_e2e = any(tool in dev_deps for tool in e2e_tools)

            if not has_e2e:
                self.add_issue(
                    'low',
                    'No E2E testing framework',
                    'No end-to-end testing framework (Playwright, Cypress) found.',
                    fix='Install Playwright: npm install -D @playwright/test'
                )

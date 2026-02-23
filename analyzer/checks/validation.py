"""Validation checker - analyzes input validation and error handling"""
from .base import BaseChecker
import json


class ValidationChecker(BaseChecker):
    """Checks for input validation and error handling"""

    def run(self):
        """Run all validation checks"""
        self.check_zod_usage()
        self.check_form_validation()
        self.check_error_handling()
        self.check_error_boundaries()

        return {
            'summary': self.get_summary(),
            'issues': self.issues
        }

    def check_zod_usage(self):
        """Check if Zod is installed but unused"""
        if self.file_exists('package.json'):
            content = self.read_file('package.json')
            pkg = json.loads(content)

            has_zod = 'zod' in pkg.get('dependencies', {})

            if has_zod:
                # Check if it's actually used
                zod_imports = 0
                for ts_file in self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx'):
                    content = self.read_file(ts_file.relative_to(self.project_path))
                    if 'from "zod"' in content or "from 'zod'" in content:
                        zod_imports += 1

                if zod_imports == 0:
                    self.add_issue(
                        'high',
                        'Zod installed but not used',
                        'Zod is in dependencies but no validation schemas found. No input validation implemented.',
                        file_path='package.json',
                        fix='Create validation schemas in src/lib/validation/ for forms and API inputs'
                    )

    def check_form_validation(self):
        """Check for form validation implementation"""
        form_pages = list(self.find_files('src/pages/**/*.tsx'))
        forms_without_validation = 0

        for page_file in form_pages:
            content = self.read_file(page_file.relative_to(self.project_path))

            # Check if page has forms
            has_form = '<form' in content.lower() or 'onSubmit' in content

            if has_form:
                # Check for validation
                has_validation = any(keyword in content for keyword in [
                    'zodResolver', 'yupResolver', 'schema', 'validate', 'z.object'
                ])

                if not has_validation:
                    forms_without_validation += 1

        if forms_without_validation > 0:
            self.add_issue(
                'high',
                'Forms without validation schemas',
                f'Found {forms_without_validation} forms without validation schemas. Relying only on HTML5 validation.',
                fix='Create Zod schemas and use with react-hook-form resolver'
            )

    def check_error_handling(self):
        """Check error handling patterns"""
        # Check for console.error vs proper error handling
        console_errors = 0
        toast_errors = 0

        for ts_file in self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx'):
            content = self.read_file(ts_file.relative_to(self.project_path))

            console_errors += content.count('console.error')
            toast_errors += content.count('toast.error')

        if console_errors > toast_errors * 2:
            self.add_issue(
                'medium',
                'Poor error handling UX',
                f'Found {console_errors} console.error calls but only {toast_errors} user-facing error messages. Users don\'t see errors.',
                fix='Replace console.error with toast notifications using sonner'
            )

        # Check for try-catch without user feedback
        for ts_file in self.find_files('src/pages/**/*.tsx'):
            content = self.read_file(ts_file.relative_to(self.project_path))

            try_blocks = content.count('try {')
            catch_blocks = content.count('} catch')

            if try_blocks > 0:
                # Check if catch blocks have user feedback
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if 'catch' in line and i < len(lines) - 3:
                        catch_block = '\n'.join(lines[i:i+5])
                        if 'console.error' in catch_block and 'toast' not in catch_block:
                            self.add_issue(
                                'medium',
                                'Silent error handling',
                                'Errors are caught but only logged to console. Users are not notified.',
                                file_path=str(ts_file.relative_to(self.project_path)),
                                fix='Add toast.error() to show users what went wrong'
                            )
                            break

    def check_error_boundaries(self):
        """Check for React error boundaries"""
        has_error_boundary = False

        for tsx_file in self.find_files('src/**/*.tsx'):
            content = self.read_file(tsx_file.relative_to(self.project_path))
            if 'ErrorBoundary' in content or 'componentDidCatch' in content:
                has_error_boundary = True
                break

        if not has_error_boundary:
            self.add_issue(
                'medium',
                'No error boundaries',
                'No React error boundaries found. Unhandled errors will crash the entire app.',
                fix='Create ErrorBoundary component and wrap route components'
            )

"""Performance checker - analyzes performance optimizations"""
from .base import BaseChecker
import json


class PerformanceChecker(BaseChecker):
    """Checks for performance issues and optimizations"""

    def run(self):
        """Run all performance checks"""
        self.check_code_splitting()
        self.check_lazy_loading()
        self.check_performance_hooks()
        self.check_bundle_optimization()
        self.check_pagination()

        return {
            'summary': self.get_summary(),
            'issues': self.issues
        }

    def check_code_splitting(self):
        """Check for route-based code splitting"""
        if self.file_exists('src/App.tsx'):
            content = self.read_file('src/App.tsx')

            # Check if React.lazy is used
            if 'React.lazy' not in content and 'lazy(' not in content:
                # Count direct imports of pages
                page_imports = content.count('from "@/pages/')

                if page_imports > 3:
                    self.add_issue(
                        'high',
                        'No code splitting implemented',
                        f'Found {page_imports} page imports without lazy loading. This increases initial bundle size.',
                        file_path='src/App.tsx',
                        fix='Use React.lazy(() => import("@/pages/...")) for route components'
                    )

    def check_lazy_loading(self):
        """Check for Suspense boundaries"""
        if self.file_exists('src/App.tsx'):
            content = self.read_file('src/App.tsx')

            has_lazy = 'React.lazy' in content or 'lazy(' in content
            has_suspense = 'Suspense' in content

            if has_lazy and not has_suspense:
                self.add_issue(
                    'medium',
                    'lazy() without Suspense',
                    'React.lazy is used but no Suspense boundary found. This will cause errors.',
                    file_path='src/App.tsx',
                    fix='Wrap lazy-loaded components with <Suspense fallback={...}>'
                )

    def check_performance_hooks(self):
        """Check for performance optimization hooks usage"""
        tsx_files = list(self.find_files('src/**/*.tsx'))

        files_with_memo = 0
        files_with_callback = 0

        for tsx_file in tsx_files:
            content = self.read_file(tsx_file.relative_to(self.project_path))

            if 'useMemo' in content or 'React.memo' in content:
                files_with_memo += 1
            if 'useCallback' in content:
                files_with_callback += 1

        if len(tsx_files) > 10 and files_with_memo < 3:
            self.add_issue(
                'medium',
                'Limited use of memoization',
                f'Only {files_with_memo} out of {len(tsx_files)} components use memoization. Consider React.memo, useMemo for expensive computations.',
                fix='Add useMemo for expensive calculations, React.memo for pure components'
            )

    def check_bundle_optimization(self):
        """Check for bundle optimization configuration"""
        if self.file_exists('vite.config.ts'):
            content = self.read_file('vite.config.ts')

            # Check for build optimizations
            if 'build:' not in content and 'build {' not in content:
                self.add_issue(
                    'medium',
                    'No build optimization config',
                    'vite.config.ts has no build optimization settings.',
                    file_path='vite.config.ts',
                    fix='Add build.rollupOptions.output.manualChunks for vendor splitting'
                )

        # Check for bundle analyzer
        if self.file_exists('package.json'):
            content = self.read_file('package.json')
            pkg = json.loads(content)

            if 'rollup-plugin-visualizer' not in pkg.get('devDependencies', {}):
                self.add_issue(
                    'low',
                    'No bundle size analyzer',
                    'No tool to analyze bundle size. Hard to identify bloat.',
                    fix='Install: npm install -D rollup-plugin-visualizer'
                )

    def check_pagination(self):
        """Check for pagination in list views"""
        # Check admin pages that load large datasets
        admin_pages = list(self.find_files('src/pages/admin/*.tsx'))

        for page_file in admin_pages:
            content = self.read_file(page_file.relative_to(self.project_path))

            # Check for .select() without .limit() or pagination
            if '.select(' in content:
                has_limit = '.limit(' in content
                has_pagination = 'pagination' in content.lower() or 'offset' in content

                if not has_limit and not has_pagination:
                    self.add_issue(
                        'medium',
                        'No pagination on data queries',
                        'Database queries without pagination can cause performance issues with large datasets.',
                        file_path=str(page_file.relative_to(self.project_path)),
                        fix='Add .limit() and offset-based pagination or use infinite scroll'
                    )

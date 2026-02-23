"""
NIS2 Article 21(2)(i) - Human Resources Security, Access Control & Asset Management

Requires: access control policies, least privilege principle,
privileged access management, asset inventory, and regular access reviews.
"""
from ..base import BaseChecker


class Art21iChecker(BaseChecker):
    """NIS2 Art.21(2)(i) - Access Control & Human Resources Security"""

    def run(self):
        self._check_rbac_implemented()
        self._check_rls_enabled_on_sensitive_tables()
        self._check_admin_routes_protected()
        self._check_access_review_schedule_exists()
        self._check_inactive_accounts_handled()
        self._check_service_role_key_not_in_frontend()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _all_src(self):
        files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        return '\n'.join(self.read_file(f) for f in files)

    def _schema(self):
        return self.read_file('volumes/db/init/99-app-schema.sql')

    def _check_rbac_implemented(self):
        content = self._all_src()
        has_rbac = any(k in content for k in ('appRoles', 'user_roles', 'isGlobalAdmin', 'AppRole'))
        if not has_rbac:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(i): No role-based access control found',
                'No RBAC implementation detected in source code.',
                fix='Implement RBAC with clearly defined roles and permissions.'
            )

    def _check_rls_enabled_on_sensitive_tables(self):
        schema = self._schema()
        if not schema:
            return
        if 'ENABLE ROW LEVEL SECURITY' not in schema and 'enable row level security' not in schema.lower():
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(i): Row Level Security not enabled',
                'No ENABLE ROW LEVEL SECURITY found in schema. Sensitive tables are unprotected.',
                file_path='volumes/db/init/99-app-schema.sql',
                fix='Add ENABLE ROW LEVEL SECURITY to all sensitive tables (profiles, user_roles, resources, audit_events).'
            )

    def _check_admin_routes_protected(self):
        app = self.read_file('src/App.tsx')
        if not app:
            return
        admin_route_count = app.count('/admin/')
        protected_route_count = app.count('ProtectedRoute')
        if not (protected_route_count > 0 and admin_route_count > 0):
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(i): Admin routes not confirmed as protected',
                'Admin routes not verified to be inside ProtectedRoute in App.tsx.',
                file_path='src/App.tsx',
                fix='Wrap all /admin/* routes in a ProtectedRoute that checks for admin role.'
            )

    def _check_access_review_schedule_exists(self):
        schema = self._schema()
        has_review = 'review_schedules' in schema or (
            'review' in schema.lower() and schema
        )
        if not has_review:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(i): No access review mechanism found',
                'No access review scheduling found. NIS2 requires periodic access reviews.',
                fix='Implement periodic reviews: Critical resources every 90 days, others annually.'
            )

    def _check_inactive_accounts_handled(self):
        schema = self._schema()
        content = self._all_src()
        has_active_flag = any(k in schema for k in ('is_active',)) or \
                          any(k in content for k in ('is_active', 'isActive', 'deactivate'))
        if not has_active_flag:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(i): No mechanism to disable inactive accounts',
                'No is_active flag or account deactivation mechanism found.',
                fix='Add is_active flag to profiles table and implement account deactivation.'
            )

    def _check_service_role_key_not_in_frontend(self):
        content = self._all_src()
        if 'SERVICE_ROLE_KEY' in content or 'service_role' in content:
            self.add_issue(
                'critical',
                'NIS2 Art.21(2)(i): SERVICE_ROLE_KEY referenced in frontend code',
                'Service role key bypasses all RLS policies. Must never be used in browser-side code.',
                fix='Remove SERVICE_ROLE_KEY from all frontend code immediately.'
            )

"""
Extras — Microsoft SSO (Azure AD / Entra ID) Audit

Checks whether the project has a complete Microsoft SSO integration:
MSAL packages, Azure AD configuration, login components, redirect URIs,
and secure token handling.
"""
import json
import re
from ..base import BaseChecker


class MicrosoftSsoChecker(BaseChecker):
    """Full Microsoft SSO audit for Lovable React projects."""

    def run(self):
        self._check_msal_packages()
        self._check_azure_env_vars()
        self._check_env_placeholder_values()
        self._check_msal_config()
        self._check_msal_provider_wrapping()
        self._check_sso_login_components()
        self._check_login_button_used()
        self._check_redirect_uri()
        self._check_token_storage()
        return {'summary': self.get_summary(), 'issues': self.issues}

    # ------------------------------------------------------------------
    # 1. MSAL packages in package.json
    # ------------------------------------------------------------------
    def _check_msal_packages(self):
        pkg = self.read_file('package.json')
        if not pkg:
            self.add_issue(
                'critical',
                'Microsoft SSO: No package.json found',
                'Cannot verify MSAL dependencies without a package.json.',
                fix='Ensure the project root contains a package.json.'
            )
            return

        try:
            data = json.loads(pkg)
        except (json.JSONDecodeError, ValueError):
            self.add_issue(
                'critical',
                'Microsoft SSO: Invalid package.json',
                'package.json is not valid JSON — cannot check MSAL dependencies.',
                file_path='package.json',
                fix='Fix the JSON syntax in package.json.'
            )
            return

        all_deps = {**data.get('dependencies', {}), **data.get('devDependencies', {})}

        if '@azure/msal-browser' not in all_deps:
            self.add_issue(
                'critical',
                'Microsoft SSO: @azure/msal-browser not installed',
                'The core MSAL browser library is required for Microsoft SSO.',
                file_path='package.json',
                fix='Run: npm install @azure/msal-browser @azure/msal-react'
            )

        if '@azure/msal-react' not in all_deps:
            self.add_issue(
                'high',
                'Microsoft SSO: @azure/msal-react not installed',
                '@azure/msal-react provides React hooks and components for MSAL integration.',
                file_path='package.json',
                fix='Run: npm install @azure/msal-react'
            )

    # ------------------------------------------------------------------
    # 2. Azure AD environment variables
    # ------------------------------------------------------------------
    def _check_azure_env_vars(self):
        env_content = ''
        for env_file in ['.env.example', '.env.local', '.env']:
            content = self.read_file(env_file)
            if content:
                env_content += content + '\n'

        client_id_patterns = [
            'VITE_AZURE_CLIENT_ID',
            'VITE_MSAL_CLIENT_ID',
            'REACT_APP_AZURE_CLIENT_ID',
            'AZURE_CLIENT_ID',
        ]
        tenant_patterns = [
            'VITE_AZURE_TENANT_ID',
            'VITE_MSAL_TENANT_ID',
            'REACT_APP_AZURE_TENANT_ID',
            'AZURE_TENANT_ID',
        ]

        has_client_id = any(p in env_content for p in client_id_patterns)
        has_tenant_id = any(p in env_content for p in tenant_patterns)

        if not has_client_id:
            self.add_issue(
                'critical',
                'Microsoft SSO: Azure Client ID not configured',
                'No VITE_AZURE_CLIENT_ID (or equivalent) found in environment files. '
                'This is required for MSAL to authenticate with Azure AD.',
                fix='Add VITE_AZURE_CLIENT_ID=<your-app-registration-client-id> to .env '
                    'and document it in .env.example.',
                manual_steps=(
                    '1. Go to https://portal.azure.com → Azure Active Directory → App registrations\n'
                    '2. Click "New registration"\n'
                    '3. Name: your app name, Supported account types: choose single/multi-tenant\n'
                    '4. Redirect URI: select "Single-page application (SPA)", enter http://localhost:5173\n'
                    '5. Click "Register"\n'
                    '6. Copy the "Application (client) ID" from the Overview page\n'
                    '7. Paste it as VITE_AZURE_CLIENT_ID in your .env file'
                )
            )

        if not has_tenant_id:
            self.add_issue(
                'high',
                'Microsoft SSO: Azure Tenant ID not configured',
                'No VITE_AZURE_TENANT_ID (or equivalent) found in environment files. '
                'Without a tenant ID the app defaults to the "common" endpoint which '
                'allows any Microsoft account to sign in.',
                fix='Add VITE_AZURE_TENANT_ID=<your-tenant-id> to .env for single-tenant apps, '
                    'or explicitly set "common" / "organizations" if multi-tenant is intended.',
                manual_steps=(
                    '1. Go to https://portal.azure.com → Azure Active Directory → Overview\n'
                    '2. Copy the "Tenant ID"\n'
                    '3. Paste it as VITE_AZURE_TENANT_ID in your .env file\n'
                    '   (or use "common" for multi-tenant, "organizations" for any org account)'
                )
            )

    # ------------------------------------------------------------------
    # 2b. Check for placeholder values in .env
    # ------------------------------------------------------------------
    def _check_env_placeholder_values(self):
        env_content = self.read_file('.env')
        if not env_content:
            return

        placeholder_patterns = [
            'your_azure_', 'your_client_id', 'your_tenant_id',
            'REPLACE_ME', 'TODO', 'xxx', '<your-',
        ]

        for pattern in placeholder_patterns:
            if pattern.lower() in env_content.lower():
                # Check if it's specifically an Azure-related placeholder
                for line in env_content.splitlines():
                    if 'AZURE' in line.upper() and pattern.lower() in line.lower():
                        self.add_issue(
                            'high',
                            'Microsoft SSO: Azure env vars contain placeholder values',
                            'The .env file contains placeholder values for Azure configuration. '
                            'SSO will not work until real values from the Azure Portal are filled in.',
                            file_path='.env',
                            fix='Replace placeholder values with real Azure AD credentials.',
                            manual_steps=(
                                '1. Go to https://portal.azure.com → Azure Active Directory\n'
                                '2. → App registrations → your app\n'
                                '3. Copy "Application (client) ID" → paste as VITE_AZURE_CLIENT_ID\n'
                                '4. Copy "Directory (tenant) ID" → paste as VITE_AZURE_TENANT_ID\n'
                                '5. Under "Authentication" → add redirect URI: http://localhost:5173'
                            )
                        )
                        return

    # ------------------------------------------------------------------
    # 3. MSAL configuration object
    # ------------------------------------------------------------------
    def _check_msal_config(self):
        source_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        msal_config_found = False

        for f in source_files:
            content = self.read_file(f)
            if 'PublicClientApplication' in content or 'msalConfig' in content or 'MsalProvider' in content:
                msal_config_found = True
                break

        if not msal_config_found:
            self.add_issue(
                'critical',
                'Microsoft SSO: No MSAL configuration found',
                'No PublicClientApplication, msalConfig, or MsalProvider found in source files. '
                'MSAL must be initialized with an auth configuration.',
                fix='Create an authConfig.ts with msalConfig and wrap your app in <MsalProvider>. '
                    'See: https://learn.microsoft.com/en-us/entra/identity-platform/tutorial-single-page-app-react-register-app',
                manual_steps=(
                    '1. After the fixer creates src/authConfig.ts, wrap your app in <MsalProvider>:\n'
                    '   In main.tsx, add:\n'
                    '     import { PublicClientApplication } from "@azure/msal-browser";\n'
                    '     import { MsalProvider } from "@azure/msal-react";\n'
                    '     import { msalConfig } from "./authConfig";\n'
                    '     const msalInstance = new PublicClientApplication(msalConfig);\n'
                    '   Then wrap <App /> with <MsalProvider instance={msalInstance}>'
                )
            )

    # ------------------------------------------------------------------
    # 3b. MsalProvider wrapping the app
    # ------------------------------------------------------------------
    def _check_msal_provider_wrapping(self):
        # Only check if MSAL config exists (otherwise the config check already fires)
        source_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        has_config = any(
            'msalConfig' in self.read_file(f) or 'PublicClientApplication' in self.read_file(f)
            for f in source_files
        )
        if not has_config:
            return  # _check_msal_config will already flag this

        # Check main.tsx and App.tsx for MsalProvider
        for entry_file in ['src/main.tsx', 'src/index.tsx', 'src/App.tsx']:
            content = self.read_file(entry_file)
            if content and 'MsalProvider' in content:
                return  # All good

        self.add_issue(
            'high',
            'Microsoft SSO: App not wrapped in MsalProvider',
            'MSAL configuration exists but the app is not wrapped in <MsalProvider>. '
            'Without this, useMsal() and other MSAL React hooks will throw errors.',
            file_path='src/main.tsx',
            fix='Wrap <App /> in <MsalProvider instance={msalInstance}> in main.tsx.',
            manual_steps=(
                'In src/main.tsx, add the following:\n'
                '\n'
                '  import { PublicClientApplication } from "@azure/msal-browser";\n'
                '  import { MsalProvider } from "@azure/msal-react";\n'
                '  import { msalConfig } from "./authConfig";\n'
                '\n'
                '  const msalInstance = new PublicClientApplication(msalConfig);\n'
                '\n'
                'Then change the render to:\n'
                '  <MsalProvider instance={msalInstance}>\n'
                '    <App />\n'
                '  </MsalProvider>'
            )
        )

    # ------------------------------------------------------------------
    # 4. SSO login components (useMsal, loginPopup/loginRedirect)
    # ------------------------------------------------------------------
    def _check_sso_login_components(self):
        source_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        has_use_msal = False
        has_login_method = False

        for f in source_files:
            content = self.read_file(f)
            if 'useMsal' in content or 'useIsAuthenticated' in content:
                has_use_msal = True
            if 'loginPopup' in content or 'loginRedirect' in content or 'ssoSilent' in content:
                has_login_method = True

        if not has_use_msal:
            self.add_issue(
                'high',
                'Microsoft SSO: No useMsal hook found',
                'No component uses the useMsal or useIsAuthenticated hooks. '
                'These are needed to trigger login and access the auth state.',
                fix='Import { useMsal } from "@azure/msal-react" in your login component.',
                manual_steps=(
                    'After the fixer generates MicrosoftLoginButton.tsx:\n'
                    '1. Import it in your login page or navbar:\n'
                    '   import { MicrosoftLoginButton } from "./components/auth/MicrosoftLoginButton";\n'
                    '2. Add <MicrosoftLoginButton /> to your JSX\n'
                    '3. Make sure <MsalProvider> wraps the app in main.tsx (see MsalProvider check)'
                )
            )

        if not has_login_method:
            self.add_issue(
                'high',
                'Microsoft SSO: No login method invoked',
                'No call to loginPopup, loginRedirect, or ssoSilent found. '
                'Users cannot sign in via Microsoft without an explicit login trigger.',
                fix='Call instance.loginPopup() or instance.loginRedirect() on your sign-in button.'
            )

    # ------------------------------------------------------------------
    # 4b. Login button actually used in a page
    # ------------------------------------------------------------------
    def _check_login_button_used(self):
        source_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')

        # Check if any component with loginPopup/loginRedirect exists
        login_component_exists = False
        login_component_imported = False

        for f in source_files:
            content = self.read_file(f)
            fname = str(f.relative_to(self.project_path))

            # Check if a login component file exists
            if 'loginPopup' in content or 'loginRedirect' in content:
                login_component_exists = True

            # Check if MicrosoftLoginButton is imported somewhere (not in its own file)
            if 'MicrosoftLoginButton' in content and 'MicrosoftLoginButton.tsx' not in fname:
                login_component_imported = True

        if login_component_exists and not login_component_imported:
            self.add_issue(
                'medium',
                'Microsoft SSO: Login button component not used in any page',
                'A Microsoft login component exists but is not imported in any page. '
                'Users have no way to trigger Microsoft SSO.',
                fix='Import and render MicrosoftLoginButton in your login page or header.',
                manual_steps=(
                    '1. Open your login page (e.g. src/pages/Auth.tsx or src/pages/Login.tsx)\n'
                    '2. Add: import { MicrosoftLoginButton } from "../components/auth/MicrosoftLoginButton";\n'
                    '3. Add <MicrosoftLoginButton /> next to your existing login form\n'
                    '4. Or add it to your header/navbar for a persistent sign-in option'
                )
            )

    # ------------------------------------------------------------------
    # 5. OAuth redirect URI configuration
    # ------------------------------------------------------------------
    def _check_redirect_uri(self):
        source_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')
        redirect_found = False

        for f in source_files:
            content = self.read_file(f)
            if re.search(r'redirectUri\s*:', content):
                redirect_found = True
                break

        if not redirect_found:
            self.add_issue(
                'medium',
                'Microsoft SSO: No redirectUri configured in MSAL config',
                'No explicit redirectUri found in source code. MSAL defaults to the '
                'current page URL, which may cause issues in production or with '
                'Azure AD app registration.',
                fix='Set redirectUri in your msalConfig auth section, e.g. '
                    '"redirectUri: import.meta.env.VITE_REDIRECT_URI || window.location.origin"',
                manual_steps=(
                    '1. In your Azure Portal App Registration → Authentication\n'
                    '2. Add ALL redirect URIs your app uses:\n'
                    '   • Development: http://localhost:5173\n'
                    '   • Production: https://your-app.azurestaticapps.net\n'
                    '3. Make sure the redirectUri in authConfig.ts matches exactly'
                )
            )

    # ------------------------------------------------------------------
    # 6. Token storage — should not use localStorage directly
    # ------------------------------------------------------------------
    def _check_token_storage(self):
        source_files = self.find_files('src/**/*.ts') + self.find_files('src/**/*.tsx')

        for f in source_files:
            content = self.read_file(f)
            # Check for manual token storage in localStorage (outside of MSAL)
            if re.search(r'localStorage\s*\.\s*setItem\s*\(\s*["\'].*(?:token|access_token|id_token|msal)', content, re.IGNORECASE):
                self.add_issue(
                    'high',
                    'Microsoft SSO: Auth tokens manually stored in localStorage',
                    f'File {f.relative_to(self.project_path)} manually stores tokens in localStorage. '
                    'MSAL manages token caching internally — manual storage increases XSS risk.',
                    file_path=str(f.relative_to(self.project_path)),
                    fix='Remove manual localStorage token storage. Use MSAL\'s built-in '
                        'acquireTokenSilent() to retrieve cached tokens.'
                )
                return

        # Check MSAL cacheLocation setting
        for f in source_files:
            content = self.read_file(f)
            if re.search(r'cacheLocation\s*:\s*["\']localStorage["\']', content):
                self.add_issue(
                    'medium',
                    'Microsoft SSO: MSAL cacheLocation set to localStorage',
                    'MSAL is configured to cache tokens in localStorage. '
                    'sessionStorage is more secure as it is not accessible across tabs '
                    'and is cleared when the browser is closed.',
                    file_path=str(f.relative_to(self.project_path)),
                    fix='Set cacheLocation: "sessionStorage" in your msalConfig cache section.'
                )
                return

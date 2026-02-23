"""Security checks for Lovable-generated React projects."""
import re
from .base import BaseChecker


class SecurityChecker(BaseChecker):
    """Checks for common security vulnerabilities"""

    def run(self):
        self._check_hardcoded_secrets()
        self._check_env_in_git()
        self._check_security_headers()
        self._check_localstorage_auth()
        self._check_xss()
        self._check_db_port_exposed()
        return {"summary": self.get_summary(), "issues": self.issues}

    def _check_hardcoded_secrets(self):
        patterns = [
            (r'''(password|secret|api_key|apikey)\s*[=:]\s*["'][^"']{8,}''', "Hardcoded secret in source"),
            (r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}", "Hardcoded JWT token"),
        ]
        for ts_file in self.find_files("src/**/*.ts") + self.find_files("src/**/*.tsx"):
            content = self.read_file(ts_file.relative_to(self.project_path))
            for pattern, label in patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    self.add_issue(
                        "critical",
                        f"Security: {label}",
                        f"Potential hardcoded secret found in {ts_file.name}. "
                        "Secrets must be stored in environment variables.",
                        file_path=str(ts_file.relative_to(self.project_path)),
                        fix="Move secrets to .env and access via import.meta.env.VITE_*"
                    )
                    break

    def _check_env_in_git(self):
        if self.file_exists(".env"):
            gitignore = self.read_file(".gitignore")
            if ".env" not in gitignore:
                self.add_issue(
                    "critical",
                    "Security: .env file not in .gitignore",
                    ".env file exists but is not listed in .gitignore. "
                    "Secrets may be committed to version control.",
                    file_path=".env",
                    fix="Add .env to .gitignore immediately and rotate all secrets"
                )

    def _check_security_headers(self):
        headers_to_check = {
            "X-Frame-Options": "Clickjacking protection",
            "X-Content-Type-Options": "MIME sniffing protection",
            "Strict-Transport-Security": "HTTPS enforcement (HSTS)",
        }
        config_files = ["staticwebapp.config.json", "nginx.conf", "public/_headers"]
        found_headers = set()
        for cfg in config_files:
            if self.file_exists(cfg):
                content = self.read_file(cfg)
                for header in headers_to_check:
                    if header.lower() in content.lower():
                        found_headers.add(header)

        for header, desc in headers_to_check.items():
            if header not in found_headers:
                self.add_issue(
                    "medium",
                    f"Security: Missing {header} header",
                    f"{desc} header not configured.",
                    fix=f"Add {header} to staticwebapp.config.json or nginx.conf"
                )

    def _check_localstorage_auth(self):
        for ts_file in self.find_files("src/**/*.ts") + self.find_files("src/**/*.tsx"):
            content = self.read_file(ts_file.relative_to(self.project_path))
            if "localStorage" in content and ("token" in content.lower() or "auth" in content.lower()):
                self.add_issue(
                    "high",
                    "Security: Auth token stored in localStorage",
                    f"{ts_file.name} may store auth tokens in localStorage, "
                    "which is vulnerable to XSS attacks.",
                    file_path=str(ts_file.relative_to(self.project_path)),
                    fix="Use httpOnly cookies or Supabase session management instead"
                )
                break

    def _check_xss(self):
        for ts_file in self.find_files("src/**/*.tsx"):
            content = self.read_file(ts_file.relative_to(self.project_path))
            if "dangerouslySetInnerHTML" in content:
                self.add_issue(
                    "high",
                    "Security: dangerouslySetInnerHTML usage",
                    f"{ts_file.name} uses dangerouslySetInnerHTML which can lead to XSS.",
                    file_path=str(ts_file.relative_to(self.project_path)),
                    fix="Sanitize HTML with DOMPurify before using dangerouslySetInnerHTML"
                )

    def _check_db_port_exposed(self):
        dc = self.read_file("docker-compose.yml")
        if "5432:5432" in dc:
            self.add_issue(
                "high",
                "Security: PostgreSQL port 5432 exposed publicly",
                "Port 5432 is mapped to host, bypassing API gateway and RLS policies.",
                file_path="docker-compose.yml",
                fix="Remove the 5432:5432 port mapping from the db service"
            )

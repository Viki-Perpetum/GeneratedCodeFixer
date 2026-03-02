
"""Base checker class."""
from pathlib import Path
from typing import Optional

class BaseChecker:
    def __init__(self, project_path: Path, verbose: bool = False):
        self.project_path = project_path
        self.verbose = verbose
        self.issues = []

    def add_issue(self, severity, title, description, file_path=None, fix=None, manual_steps=None):
        issue = {"severity": severity, "title": title, "description": description}
        if file_path: issue["file_path"] = file_path
        if fix: issue["fix"] = fix
        if manual_steps: issue["manual_steps"] = manual_steps
        self.issues.append(issue)
        if self.verbose: print(f"  [{severity.upper()}] {title}")

    def get_summary(self):
        return {k: sum(1 for i in self.issues if i["severity"]==k)
                for k in ["critical","high","medium","low"]}

    def file_exists(self, rel): return (self.project_path / rel).exists()

    def read_file(self, rel):
        try:
            p = Path(rel) if not isinstance(rel, Path) else rel
            if not p.is_absolute(): p = self.project_path / p
            return p.read_text(encoding="utf-8", errors="replace")
        except Exception: return ""

    def find_files(self, pattern):
        return [p for p in self.project_path.glob(pattern) if p.is_file()]

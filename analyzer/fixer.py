#!/usr/bin/env python3
"""
Lovable Project Fixer - CLI
Reads report.json and auto-fixes issues using deterministic Python transforms
or the Claude API for code-level changes.

Usage:
  python fixer.py ../../Project1                      # interactive
  python fixer.py ../../Project1 --auto               # fix everything
  python fixer.py ../../Project1 --severity critical  # only critical
  python fixer.py ../../Project1 --category security  # only one category
"""
import click
import json
import os
import shutil
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from fixes.deterministic import can_fix_deterministically, apply_deterministic_fix
from fixes.ai_fixer import (
    fix_file_with_claude,
    create_new_file_with_claude,
    needs_new_file,
    NEW_FILE_ISSUES,
    AIFixError,
)

SEVERITY_ORDER = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}

BUILD_TIMEOUT = 120  # seconds


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _severity_color(severity: str) -> str:
    return {'critical': 'red', 'high': 'yellow', 'medium': 'blue', 'low': 'white'}.get(severity, 'white')


def _backup_file(file_path: Path):
    backup = file_path.with_suffix(file_path.suffix + '.bak')
    shutil.copy2(file_path, backup)


def _collect_issues(report: dict, severity_filter: str | None, category_filter: str | None,
                    scope: str | None = None) -> list[dict]:
    """Flatten all issues from report, apply filters, sort by severity."""
    issues = []
    for category, data in report['results'].items():
        if category_filter and category != category_filter:
            continue
        if scope == 'general' and (category.startswith('nis2_') or category.startswith('extras_')):
            continue
        if scope == 'nis2' and not category.startswith('nis2_'):
            continue
        if scope == 'extras' and not category.startswith('extras_'):
            continue
        for issue in data['issues']:
            if severity_filter and issue['severity'] != severity_filter:
                continue
            issues.append({**issue, '_category': category})

    issues.sort(key=lambda i: SEVERITY_ORDER.get(i['severity'], 99))
    return issues


def _group_by_file(issues: list[dict]) -> dict[str, list[dict]]:
    """Group issues by file path. Issues without a file get key '__project__'."""
    groups: dict[str, list] = defaultdict(list)
    for issue in issues:
        key = issue.get('file_path') or '__project__'
        groups[key].append(issue)
    return dict(groups)


def _confirm(prompt: str, auto: bool) -> bool:
    if auto:
        return True
    return click.confirm(prompt, default=False)


# ──────────────────────────────────────────────────────────────────────────────
# Build validation helpers
# ──────────────────────────────────────────────────────────────────────────────

def _get_pkg_deps_snapshot(project_path: Path) -> str:
    """Return a JSON string of current package.json dependencies for comparison."""
    pkg_json = project_path / 'package.json'
    if not pkg_json.exists():
        return ''
    try:
        pkg = json.loads(pkg_json.read_text())
        return json.dumps(
            {**pkg.get('dependencies', {}), **pkg.get('devDependencies', {})},
            sort_keys=True,
        )
    except Exception:
        return ''


def _npm_install(project_path: Path) -> tuple[bool, str]:
    """Run npm install. Returns (success, error_output)."""
    click.echo('  📦 Dependencies changed — running npm install... ', nl=False)
    try:
        result = subprocess.run(
            ['npm', 'install'], cwd=project_path,
            capture_output=True, text=True, timeout=120,
        )
    except subprocess.TimeoutExpired:
        click.secho('timeout!', fg='red')
        return False, 'npm install timed out after 120s'

    if result.returncode == 0:
        click.secho('ok', fg='green')
        return True, ''
    else:
        click.secho('failed', fg='red')
        return False, (result.stdout + result.stderr).strip()


def _validate_build(project_path: Path) -> tuple[bool, str]:
    """Run npm run build. Returns (success, error_output)."""
    click.echo('  🏗  Verifying build... ', nl=False)
    try:
        result = subprocess.run(
            ['npm', 'run', 'build'], cwd=project_path,
            capture_output=True, text=True, timeout=BUILD_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        click.secho('timeout!', fg='red')
        return False, f'npm run build timed out after {BUILD_TIMEOUT}s'

    if result.returncode == 0:
        click.secho('ok', fg='green')
        return True, ''
    else:
        click.secho('FAILED', fg='red')
        return False, (result.stdout + result.stderr).strip()


def _snapshot_files(project_path: Path, rel_paths: list[str]) -> dict[str, bytes | None]:
    """Read files and return their contents (or None if they don't exist)."""
    snapshot = {}
    for rel in rel_paths:
        p = project_path / rel
        if p.exists():
            snapshot[rel] = p.read_bytes()
        else:
            snapshot[rel] = None
    return snapshot


def _revert_snapshot(project_path: Path, snapshot: dict[str, bytes | None],
                     created_files: list[str] | None = None):
    """Restore files from snapshot. Delete any created_files."""
    for rel, content in snapshot.items():
        p = project_path / rel
        if content is not None:
            p.write_bytes(content)
        elif p.exists():
            p.unlink()  # File didn't exist before → delete it

    for rel in (created_files or []):
        p = project_path / rel
        if p.exists():
            p.unlink()


def _check_initial_build(project_path: Path) -> bool:
    """Run a build before any fixes to confirm the project compiles.
    Returns True if the project builds (or has no build script)."""
    pkg_path = project_path / 'package.json'
    if not pkg_path.exists():
        return True
    try:
        pkg = json.loads(pkg_path.read_text())
        if 'build' not in pkg.get('scripts', {}):
            return True
    except Exception:
        return True

    click.echo('\n🏗  Checking initial build before fixes...')
    ok, err = _validate_build(project_path)
    if not ok:
        click.secho('  ⚠  Project does not build before fixes!', fg='yellow')
        click.secho('  Per-fix build validation will be skipped.', fg='yellow')
        for line in err.splitlines()[:10]:
            click.echo(f'     {line}')
    return ok


# ──────────────────────────────────────────────────────────────────────────────
# Fix application with per-fix build validation
# ──────────────────────────────────────────────────────────────────────────────

def _apply_fix(project_path: Path, file_key: str, issues: list[dict], auto: bool,
               fix_log: list, reverted_log: list, verify: bool, deps_snapshot: list):
    """Decide deterministic vs AI and apply the fix.

    deps_snapshot is a mutable list[str] holding the latest package.json deps JSON.
    This allows the caller to track dependency changes across fix groups.
    """

    def _post_fix_validate(label: str, snapshot: dict, created_files: list[str] | None = None) -> bool:
        """Run npm install (if deps changed) + build. Revert on failure. Returns True if OK."""
        if not verify:
            return True

        # Check if deps changed
        new_deps = _get_pkg_deps_snapshot(project_path)
        if new_deps != deps_snapshot[0]:
            ok, err = _npm_install(project_path)
            if not ok:
                click.secho(f'  ↩  Reverting: {label} (npm install failed)', fg='red')
                for line in err.splitlines()[:5]:
                    click.echo(f'     {line}')
                _revert_snapshot(project_path, snapshot, created_files)
                # Re-run npm install to restore previous state
                subprocess.run(['npm', 'install'], cwd=project_path,
                               capture_output=True, text=True, timeout=120)
                return False
            deps_snapshot[0] = new_deps

        # Build check
        ok, err = _validate_build(project_path)
        if not ok:
            click.secho(f'  ↩  Reverting: {label} (build failed)', fg='red')
            for line in err.splitlines()[:5]:
                click.echo(f'     {line}')
            _revert_snapshot(project_path, snapshot, created_files)
            # If we installed new deps, revert package.json and re-install
            reverted_deps = _get_pkg_deps_snapshot(project_path)
            if reverted_deps != deps_snapshot[0]:
                subprocess.run(['npm', 'install'], cwd=project_path,
                               capture_output=True, text=True, timeout=120)
                deps_snapshot[0] = reverted_deps
            return False

        return True

    # Files commonly touched by deterministic fixes (for snapshotting)
    common_targets = ['package.json', '.gitignore', '.env.example']

    # ── 1. Issues that need a brand-new file ─────────────────────────────────
    for issue in issues:
        if needs_new_file(issue['title']):
            click.secho(f"\n  📝 NEW FILE needed: {issue['title']}", fg='cyan')
            if not _confirm('  Create with Claude AI?', auto):
                click.echo('  Skipped.')
                continue

            click.echo('  Calling Claude... ', nl=False)
            try:
                new_path, content = create_new_file_with_claude(project_path, issue)
            except AIFixError as e:
                click.secho(f'\n  ❌ AI fix failed: {e}', fg='red')
                continue
            if not new_path:
                click.secho('no template available, skipped.', fg='yellow')
                continue

            dest = project_path / new_path
            if dest.exists():
                click.secho(f'✓  {new_path} already exists, skipped.', fg='yellow')
                continue

            # Snapshot + create + validate
            snap = _snapshot_files(project_path, common_targets)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding='utf-8')
            click.secho(f'✓  Created {new_path}', fg='green')

            if _post_fix_validate(issue['title'], snap, created_files=[new_path]):
                fix_log.append({'issue': issue['title'], 'action': f'created {new_path}', 'strategy': 'ai'})
            else:
                reverted_log.append({'issue': issue['title'], 'reason': 'build failed'})

    # Keep only issues that are NOT new-file issues for file-level fixing
    file_issues = [i for i in issues if not needs_new_file(i['title'])]
    if not file_issues:
        return

    # ── 2. Project-level issues without a file path ───────────────────────────
    if file_key == '__project__':
        for issue in file_issues:
            if can_fix_deterministically(issue['title']):
                click.secho(f"\n  🔧 [{issue['severity'].upper()}] {issue['title']}", fg=_severity_color(issue['severity']))
                click.echo(f"     Strategy: deterministic Python fix")
                if not _confirm('  Apply?', auto):
                    click.echo('  Skipped.')
                    continue

                snap = _snapshot_files(project_path, common_targets)
                result = apply_deterministic_fix(project_path, issue['title'])
                click.secho(f'  ✓  {result}', fg='green')

                if _post_fix_validate(issue['title'], snap):
                    fix_log.append({'issue': issue['title'], 'action': result, 'strategy': 'deterministic'})
                else:
                    reverted_log.append({'issue': issue['title'], 'reason': 'build failed'})
            else:
                click.secho(f"\n  ⏭  [{issue['severity'].upper()}] {issue['title']} — no automated fix available", fg='white')
        return

    # ── 3. Issues tied to a specific file ─────────────────────────────────────
    # Split into deterministic (handle individually) and AI (batch per file)
    deterministic = [i for i in file_issues if can_fix_deterministically(i['title'])]
    ai_issues     = [i for i in file_issues if not can_fix_deterministically(i['title'])]

    for issue in deterministic:
        click.secho(f"\n  🔧 [{issue['severity'].upper()}] {issue['title']}", fg=_severity_color(issue['severity']))
        click.echo(f"     File: {file_key}")
        click.echo(f"     Strategy: deterministic Python fix")
        if not _confirm('  Apply?', auto):
            click.echo('  Skipped.')
            continue

        snap = _snapshot_files(project_path, list(set(common_targets + [file_key])))
        result = apply_deterministic_fix(project_path, issue['title'])
        click.secho(f'  ✓  {result}', fg='green')

        if _post_fix_validate(issue['title'], snap):
            fix_log.append({'issue': issue['title'], 'file': file_key, 'action': result, 'strategy': 'deterministic'})
        else:
            reverted_log.append({'issue': issue['title'], 'reason': 'build failed'})

    if ai_issues:
        click.secho(f"\n  Claude AI fix for: {file_key}", fg='cyan')
        for i in ai_issues:
            click.secho(f"     • [{i['severity'].upper()}] {i['title']}", fg=_severity_color(i['severity']))
        click.echo(f"     ({len(ai_issues)} issue(s) → 1 API call)")
        if not _confirm('  Apply with Claude?', auto):
            click.echo('  Skipped.')
            return

        full_path = project_path / file_key
        snap = _snapshot_files(project_path, list(set(common_targets + [file_key])))

        click.echo('  Calling Claude... ', nl=False)
        try:
            fixed_content = fix_file_with_claude(project_path, file_key, ai_issues)
        except AIFixError as e:
            click.secho(f'\n  ❌ AI fix failed: {e}', fg='red')
            return

        full_path.write_text(fixed_content, encoding='utf-8')
        click.secho('✓', fg='green')

        if _post_fix_validate(f'{file_key} ({len(ai_issues)} issues)', snap):
            for issue in ai_issues:
                fix_log.append({'issue': issue['title'], 'file': file_key, 'action': 'ai fix applied', 'strategy': 'ai'})
        else:
            reverted_log.append({'issue': f'{file_key} ({len(ai_issues)} AI issues)', 'reason': 'build failed'})


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────

@click.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--report', '-r', default='output/report.json', help='Path to general report.json')
@click.option('--nis2-report', default='output/nis2_report.json', help='Path to nis2_report.json')
@click.option('--extras-report', default='output/extras_report.json', help='Path to extras_report.json')
@click.option('--scope', type=click.Choice(['general', 'nis2', 'extras', 'both']), default=None,
              help='Which issues to fix: general, nis2, extras, or both/all (prompted if omitted)')
@click.option('--auto', '-a', is_flag=True, help='Apply all fixes without asking')
@click.option('--severity', '-s', type=click.Choice(['critical', 'high', 'medium', 'low']),
              help='Only fix issues of this severity')
@click.option('--category', '-c', help='Only fix this exact category key')
@click.option('--reanalyze/--no-reanalyze', default=True, help='Re-run analyzer after fixing (default: on)')
@click.option('--verify', is_flag=True, default=False,
              help='Run npm run build after EVERY fix; revert the fix if the build breaks')
def fix(project_path, report, nis2_report, extras_report, scope, auto, severity, category, reanalyze, verify):
    """Apply automated fixes to a Lovable project based on its analysis reports.

    \b
    Scope:
      general  — fix issues from report.json only
      nis2     — fix NIS2 issues from nis2_report.json only
      extras   — fix extras issues (Microsoft SSO) from extras_report.json only
      both     — fix everything (default)
    """
    project_path = Path(project_path).resolve()

    # Ask scope interactively unless passed as a flag or running in --auto mode
    if scope is None:
        click.echo()
        click.secho('What would you like to fix?', bold=True)
        click.echo('  a) general  — quality issues (security, testing, performance, …)')
        click.echo('  b) nis2     — NIS2 Article 21 compliance issues')
        click.echo('  c) extras   — extra checks (Microsoft SSO)')
        click.echo('  d) both     — everything (default)')
        choice = click.prompt('Choice', default='d').strip().lower()
        scope = {'a': 'general', 'b': 'nis2', 'c': 'extras', 'd': 'both'}.get(choice, 'both')
        click.echo()

    # Load report(s) and merge results for processing
    merged_results = {}
    project_name = project_path.name
    before_scores = {}

    def _load(path: str, label: str):
        p = Path(path)
        if not p.exists():
            click.secho(f'⚠  {label} not found: {p} — run main.py first.', fg='yellow')
            return
        data = json.loads(p.read_text())
        merged_results.update(data.get('results', {}))
        before_scores[label] = data['score']['overall']
        return data['metadata'].get('project_name', project_name)

    if scope in ('general', 'both'):
        name = _load(report, 'General report')
        if name:
            project_name = name
    if scope in ('nis2', 'both'):
        _load(nis2_report, 'NIS2 report')
    if scope in ('extras', 'both'):
        _load(extras_report, 'Extras report')

    if not merged_results:
        click.secho('❌ No reports loaded. Run: python main.py <project> first.', fg='red')
        raise SystemExit(1)

    report_data = {'results': merged_results}
    before_score = round(sum(before_scores.values()) / len(before_scores), 1)

    click.secho(f'\n🔧 Fixing: {project_name}', fg='cyan', bold=True)
    click.echo(f'   Scope: {scope}')
    for label, sc in before_scores.items():
        click.echo(f'   {label} score: {sc}/100')
    if severity:
        click.echo(f'   Filter: severity={severity}')
    if category:
        click.echo(f'   Filter: category={category}')
    if auto:
        click.secho('   Mode: AUTO (applying all fixes)', fg='yellow')
    if verify:
        click.secho('   Verify: ON (build check after every fix, revert on failure)', fg='cyan')
    click.echo()

    # Collect and group issues
    issues = _collect_issues(report_data, severity, category, scope=scope)

    if not issues:
        click.secho('✅ No matching issues to fix.', fg='green')
        return

    click.echo(f'Found {len(issues)} issue(s) to process:\n')
    for i in issues:
        if can_fix_deterministically(i['title']):
            marker = '🔧'
        elif needs_new_file(i['title']):
            marker = '📝'
        else:
            marker = '🤖'
        manual_flag = ' 📋' if i.get('manual_steps') else ''
        click.secho(f'  {marker} [{i["severity"].upper():<8}] {i["title"]}{manual_flag}',
                    fg=_severity_color(i['severity']))
        if i.get('file_path'):
            click.echo(f'           → {i["file_path"]}')
    if any(i.get('manual_steps') for i in issues):
        click.echo('\n  📋 = requires manual action after the automated fix (shown at end)')

    click.echo()
    if not auto and not click.confirm('Proceed with fixing?', default=True):
        click.echo('Aborted.')
        return

    # ── Initial build check (only with --verify) ─────────────────────────────
    builds_ok = True
    if verify:
        builds_ok = _check_initial_build(project_path)
        if not builds_ok:
            verify = False  # Disable per-fix validation since project already broken

    # Track deps snapshot in a mutable container so _apply_fix can update it
    deps_snapshot = [_get_pkg_deps_snapshot(project_path)]

    # Apply fixes grouped by file (so Claude sees all issues for a file at once)
    groups = _group_by_file(issues)
    fix_log: list[dict] = []
    reverted_log: list[dict] = []

    for file_key, file_issues in groups.items():
        display = file_key if file_key != '__project__' else '(project-level)'
        click.secho(f'\n── {display} ──', bold=True)
        _apply_fix(project_path, file_key, file_issues, auto, fix_log, reverted_log, verify, deps_snapshot)

    # Collect all manual_steps from issues that were processed
    manual_steps_list: list[tuple[str, str]] = []
    for issue in issues:
        steps = issue.get('manual_steps')
        if steps:
            manual_steps_list.append((issue['title'], steps))

    # ── Summary ───────────────────────────────────────────────────────────────
    click.echo('\n' + '=' * 60)
    click.secho('🔧 FIX SUMMARY', fg='cyan', bold=True)
    click.echo('=' * 60)
    n_fixed = len(fix_log)
    n_reverted = len(reverted_log)
    n_skipped = len(issues) - n_fixed - n_reverted
    click.echo(f'  Fixed:    {n_fixed} issue(s)')
    if n_reverted:
        click.secho(f'  Reverted: {n_reverted} fix(es) (build failed)', fg='red')
    click.echo(f'  Skipped:  {n_skipped} issue(s)')

    for entry in fix_log:
        strategy_label = '🔧 deterministic' if entry['strategy'] == 'deterministic' else '🤖 ai'
        click.echo(f'  ✓ {entry["issue"]} ({strategy_label})')

    for entry in reverted_log:
        click.secho(f'  ↩ {entry["issue"]} — {entry["reason"]}', fg='red')

    # Save fix log
    fix_report = {
        'project': project_name,
        'fixed_at': datetime.now().isoformat(),
        'before_score': before_score,
        'fixes_applied': fix_log,
        'fixes_reverted': reverted_log,
    }
    fix_report_path = Path('output/fix_report.json')
    fix_report_path.parent.mkdir(parents=True, exist_ok=True)
    fix_report_path.write_text(json.dumps(fix_report, indent=2))
    click.echo(f'\n📄 Fix log saved to: {fix_report_path}')

    # ── Manual steps required ─────────────────────────────────────────────────
    if manual_steps_list:
        click.echo()
        click.secho('=' * 60, fg='yellow')
        click.secho('⚠️  MANUAL STEPS REQUIRED', fg='yellow', bold=True)
        click.secho('   These cannot be automated — you must do them yourself:', fg='yellow')
        click.secho('=' * 60, fg='yellow')
        for title, steps in manual_steps_list:
            click.secho(f'\n  [{title}]', fg='yellow', bold=True)
            for line in steps.splitlines():
                click.echo(f'  {line}')
        click.echo()
        click.secho('=' * 60, fg='yellow')

    # ── npm install reminder (without --verify) ──────────────────────────────
    if not verify and deps_snapshot[0] != _get_pkg_deps_snapshot(project_path):
        click.secho(
            '\n⚠  New packages were added to package.json.\n'
            '   Run "npm install" in your project before starting the dev server.\n'
            '   Or re-run this tool with --verify to install + validate automatically.',
            fg='yellow',
        )

    # ── Re-analyze ────────────────────────────────────────────────────────────
    if reanalyze and fix_log:
        click.echo('\n🔍 Re-analyzing project...')
        result = subprocess.run(
            ['python', 'main.py', str(project_path), '--scope', 'all'],
            capture_output=True, text=True
        )
        click.echo(result.stdout)

        # Compare scores per report
        score_paths = {}
        if scope in ('general', 'both'):
            score_paths['General'] = (Path(report), before_scores.get('General report', before_score))
        if scope in ('nis2', 'both'):
            score_paths['NIS2'] = (Path(nis2_report), before_scores.get('NIS2 report', before_score))
        if scope in ('extras', 'both'):
            score_paths['Extras'] = (Path(extras_report), before_scores.get('Extras report', before_score))
        for label, (path, bs) in score_paths.items():
            if path.exists():
                after_score = json.loads(path.read_text())['score']['overall']
                diff = round(after_score - bs, 1)
                color = 'green' if diff > 0 else ('yellow' if diff == 0 else 'red')
                click.secho(
                    f'\n📈 {label}: {bs} → {after_score} ({"+"+str(diff) if diff >= 0 else diff})',
                    fg=color, bold=True
                )

    click.echo('=' * 60 + '\n')


if __name__ == '__main__':
    fix()

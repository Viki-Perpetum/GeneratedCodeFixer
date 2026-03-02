#!/usr/bin/env python3
"""
Lovable Project Analyzer - CLI Entry Point
Analyzes Lovable-generated React projects for quality issues
"""
import click
import json
import os
from pathlib import Path
from datetime import datetime
from checks.security import SecurityChecker
from checks.testing import TestingChecker
from checks.performance import PerformanceChecker
from checks.validation import ValidationChecker
from checks.infrastructure import InfrastructureChecker
from checks.audit import AuditChecker
from checks.nis2 import (
    Art21aChecker,
    Art21bChecker,
    Art21cChecker,
    Art21dChecker,
    Art21eNetworkChecker,
    Art21eDevChecker,
    Art21fChecker,
    Art21gChecker,
    Art21hChecker,
    Art21iChecker,
    Art21jChecker,
    AuditLoggingChecker,
)
from checks.extras import MicrosoftSsoChecker


SCOPE_CHOICES = ['general', 'nis2', 'extras', 'all']


def show_scope_menu() -> str:
    """Display an interactive scope selection menu and return the chosen scope."""
    click.echo()
    click.secho("╔══════════════════════════════════════════════╗", fg='white')
    click.secho("║         Lovable Analyzer — Scope             ║", fg='white')
    click.secho("╠══════════════════════════════════════════════╣", fg='white')
    click.secho("║  a) General   (security, testing, perf, …)   ║", fg='white')
    click.secho("║  b) NIS2      (Article 21 compliance)        ║", fg='white')
    click.secho("║  c) Extras    (Microsoft SSO)                ║", fg='white')
    click.secho("║  d) All                                      ║", fg='white')
    click.secho("╚══════════════════════════════════════════════╝", fg='white')
    click.echo()

    mapping = {'a': 'general', 'b': 'nis2', 'c': 'extras', 'd': 'all'}
    choice = click.prompt("Keuze", default='d', type=click.Choice(list(mapping.keys()), case_sensitive=False))
    return mapping[choice.lower()]


@click.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--output', '-o', default='output/report.json', help='General report output path')
@click.option('--nis2-output', default='output/nis2_report.json', help='NIS2 report output path')
@click.option('--extras-output', default='output/extras_report.json', help='Extras report output path')
@click.option('--scope', type=click.Choice(SCOPE_CHOICES, case_sensitive=False), default=None,
              help='Skip interactive menu and run a specific scope (general|nis2|extras|all)')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def analyze(project_path, output, nis2_output, extras_output, scope, verbose):
    """Analyze a Lovable-generated React project for quality issues."""

    click.secho(f"\n🔍 Analyzing Lovable Project: {project_path}\n", fg='cyan', bold=True)

    # Determine scope: CLI flag or interactive menu
    if scope is None:
        scope = show_scope_menu()

    project_path = Path(project_path).resolve()

    # Define checker groups
    general_checkers = {
        'security': SecurityChecker(project_path, verbose),
        'testing': TestingChecker(project_path, verbose),
        'performance': PerformanceChecker(project_path, verbose),
        'validation': ValidationChecker(project_path, verbose),
        'infrastructure': InfrastructureChecker(project_path, verbose),
        'audit': AuditChecker(project_path, verbose),
    }

    nis2_checkers = {
        'nis2_art21a_risk':        Art21aChecker(project_path, verbose),
        'nis2_art21b_incident':    Art21bChecker(project_path, verbose),
        'nis2_art21c_continuity':  Art21cChecker(project_path, verbose),
        'nis2_art21d_supply_chain': Art21dChecker(project_path, verbose),
        'nis2_art21e_network':     Art21eNetworkChecker(project_path, verbose),
        'nis2_art21e_dev':         Art21eDevChecker(project_path, verbose),
        'nis2_art21f_effectiveness': Art21fChecker(project_path, verbose),
        'nis2_art21g_hygiene':     Art21gChecker(project_path, verbose),
        'nis2_art21h_crypto':      Art21hChecker(project_path, verbose),
        'nis2_art21i_access':      Art21iChecker(project_path, verbose),
        'nis2_art21j_mfa':         Art21jChecker(project_path, verbose),
        'nis2_audit':              AuditLoggingChecker(project_path, verbose),
    }

    extras_checkers = {
        'extras_microsoft_sso': MicrosoftSsoChecker(project_path, verbose),
    }

    # Select which groups to run
    run_general = scope in ('general', 'all')
    run_nis2    = scope in ('nis2', 'all')
    run_extras  = scope in ('extras', 'all')

    # Run selected checks
    def run_group(checkers: dict) -> dict:
        results = {}
        for name, checker in checkers.items():
            click.echo(f"Running {name} checks...", nl=False)
            results[name] = checker.run()
            click.secho(" ✓", fg='green')
        return results

    general_results = run_group(general_checkers) if run_general else {}
    nis2_results    = run_group(nis2_checkers)    if run_nis2    else {}
    extras_results  = run_group(extras_checkers)  if run_extras  else {}

    # Score helpers
    def category_score(summary: dict) -> float:
        s = 100
        s -= summary['critical'] * 20
        s -= summary['high'] * 10
        s -= summary['medium'] * 5
        s -= summary['low'] * 2
        return max(0.0, s)

    def build_report(subset: dict, metadata: dict) -> dict:
        scores = {name: round(category_score(r['summary']), 1) for name, r in subset.items()}
        overall = round(sum(scores.values()) / len(scores), 1) if scores else 100.0
        for name in subset:
            subset[name]['score'] = scores[name]
        return {
            'metadata': metadata,
            'score': {
                'overall': overall,
                'by_category': scores,
                'total_issues': sum(
                    r['summary']['critical'] + r['summary']['high'] +
                    r['summary']['medium'] + r['summary']['low']
                    for r in subset.values()
                ),
                'critical': sum(r['summary']['critical'] for r in subset.values()),
                'high':     sum(r['summary']['high']     for r in subset.values()),
                'medium':   sum(r['summary']['medium']   for r in subset.values()),
                'low':      sum(r['summary']['low']      for r in subset.values()),
            },
            'results': subset,
        }

    now = datetime.now().isoformat()
    base_meta = {
        'project_path': str(project_path),
        'project_name': project_path.name,
        'analyzed_at': now,
        'analyzer_version': '1.0.0',
    }

    # Print summary helper
    def print_section(title: str, report: dict, color: str):
        sc = report['score']
        click.echo("\n" + "=" * 60)
        click.secho(f"📊 {title}", fg=color, bold=True)
        click.echo("=" * 60)
        overall = sc['overall']
        fg = 'green' if overall >= 80 else ('yellow' if overall >= 60 else 'red')
        click.echo("Overall Score: ", nl=False)
        click.secho(f"{overall}/100", fg=fg, bold=True)
        click.echo("\nBy Category:")
        for cat, cat_sc in sc['by_category'].items():
            fg = 'green' if cat_sc >= 80 else ('yellow' if cat_sc >= 60 else 'red')
            click.secho(f"  {cat:<28} {cat_sc:>5}/100", fg=fg)
        click.echo("\nIssues Found:")
        if sc['critical'] > 0:
            click.secho(f"  ❌ {sc['critical']} Critical", fg='red')
        if sc['high'] > 0:
            click.secho(f"  ⚠  {sc['high']} High", fg='yellow')
        if sc['medium'] > 0:
            click.echo(f"  ℹ  {sc['medium']} Medium")
        if sc['low'] > 0:
            click.echo(f"  •  {sc['low']} Low")

    def save_report(subset, report_type, output_path, title, color):
        if not subset:
            return
        report = build_report(subset, {**base_meta, 'report_type': report_type})
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(report, f, indent=2)
        print_section(title, report, color)
        click.echo(f"\n📄 Saved to: {path}")

    # Build, save, and print each report
    save_report(general_results, 'general', output,        'GENERAL REPORT',          'cyan')
    save_report(nis2_results,    'nis2',    nis2_output,   'NIS2 COMPLIANCE REPORT',  'magenta')
    save_report(extras_results,  'extras',  extras_output, 'EXTRAS REPORT',           'blue')

    click.echo("=" * 60 + "\n")

    return 0


if __name__ == '__main__':
    analyze()

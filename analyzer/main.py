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


@click.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--output', '-o', default='output/report.json', help='General report output path')
@click.option('--nis2-output', default='output/nis2_report.json', help='NIS2 report output path')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def analyze(project_path, output, nis2_output, verbose):
    """Analyze a Lovable-generated React project for quality issues."""

    click.secho(f"\n🔍 Analyzing Lovable Project: {project_path}\n", fg='cyan', bold=True)

    project_path = Path(project_path).resolve()

    # Initialize checkers
    checkers = {
        'security': SecurityChecker(project_path, verbose),
        'testing': TestingChecker(project_path, verbose),
        'performance': PerformanceChecker(project_path, verbose),
        'validation': ValidationChecker(project_path, verbose),
        'infrastructure': InfrastructureChecker(project_path, verbose),
        'audit': AuditChecker(project_path, verbose),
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

    # Run all checks
    results = {}
    for name, checker in checkers.items():
        click.echo(f"Running {name} checks...", nl=False)
        results[name] = checker.run()
        click.secho(" ✓", fg='green')

    # Split into general vs NIS2
    general_results = {k: v for k, v in results.items() if not k.startswith('nis2_')}
    nis2_results    = {k: v for k, v in results.items() if k.startswith('nis2_')}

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

    general_report = build_report(general_results, {**base_meta, 'report_type': 'general'})
    nis2_report    = build_report(nis2_results,    {**base_meta, 'report_type': 'nis2'})

    # Save reports
    output_path      = Path(output)
    nis2_output_path = Path(nis2_output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    nis2_output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(general_report, f, indent=2)
    with open(nis2_output_path, 'w') as f:
        json.dump(nis2_report, f, indent=2)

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

    print_section("GENERAL REPORT", general_report, 'cyan')
    click.echo(f"\n📄 Saved to: {output_path}")

    print_section("NIS2 COMPLIANCE REPORT", nis2_report, 'magenta')
    click.echo(f"\n📄 Saved to: {nis2_output_path}")

    click.echo("=" * 60 + "\n")

    return 0


if __name__ == '__main__':
    analyze()
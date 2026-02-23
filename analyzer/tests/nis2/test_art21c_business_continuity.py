"""
NIS2 Article 21(2)(c) - Business Continuity & Disaster Recovery

Requires: backup management, disaster recovery, crisis management,
and ability to restore systems after an incident.

Status in Project1: No backup or recovery strategy.
"""
from pathlib import Path


def test_database_backup_configured(project, docker_compose):
    """
    NIS2 Art.21(2)(c): Regular database backups are mandatory.
    No backup service or pg_dump scheduled job found.
    """
    has_backup = "backup" in docker_compose.lower() or \
                 "pg_dump" in docker_compose or \
                 "pgbackup" in docker_compose or \
                 "wal-g" in docker_compose.lower()
    assert has_backup, (
        "FAIL [NIS2 Art.21(2)(c)]: No database backup strategy found in docker-compose.yml. "
        "Add a backup service (e.g. pg_dump cron job or wal-g) with off-site storage."
    )


def test_backup_documentation_exists(project):
    """Backup and recovery procedures must be documented."""
    candidates = [
        project / "docs" / "backup.md",
        project / "docs" / "disaster-recovery.md",
        project / "RUNBOOK.md",
        project / "docs" / "runbook.md",
    ]
    assert any(c.exists() for c in candidates), (
        "FAIL [NIS2 Art.21(2)(c)]: No backup or disaster recovery documentation. "
        "Create docs/disaster-recovery.md with RTO/RPO targets and recovery steps."
    )


def test_health_checks_configured(project, docker_compose):
    """All critical services must have health checks for availability monitoring."""
    services_with_healthcheck = docker_compose.count("healthcheck:")
    # db, auth, rest are the minimum critical services
    assert services_with_healthcheck >= 3, (
        f"FAIL [NIS2 Art.21(2)(c)]: Only {services_with_healthcheck} service(s) have health checks. "
        "All critical services (db, auth, rest) need health checks."
    )


def test_production_docker_compose_exists(project):
    """
    A separate production docker-compose.yml (or override) should exist
    with hardened settings (no Studio, restricted ports, etc.).
    """
    has_prod_config = (project / "docker-compose.prod.yml").exists() or \
                      (project / "docker-compose.production.yml").exists()
    assert has_prod_config, (
        "FAIL [NIS2 Art.21(2)(c)]: No production Docker Compose override found. "
        "Create docker-compose.prod.yml that disables Studio, removes debug ports, "
        "and enables SSL."
    )

"""
NIS2 Article 21(2)(c) - Business Continuity & Disaster Recovery

Requires: backup management, disaster recovery, crisis management,
and ability to restore systems after an incident.
"""
from ..base import BaseChecker


class Art21cChecker(BaseChecker):
    """NIS2 Art.21(2)(c) - Business Continuity & Disaster Recovery"""

    def run(self):
        self._check_database_backup_configured()
        self._check_backup_documentation_exists()
        self._check_rto_rpo_defined()
        self._check_health_checks_configured()
        self._check_production_docker_compose_exists()
        return {'summary': self.get_summary(), 'issues': self.issues}

    def _check_database_backup_configured(self):
        dc = self.read_file('docker-compose.yml')
        if not dc:
            return
        has_backup = (
            'backup' in dc.lower()
            or 'pg_dump' in dc
            or 'pgbackup' in dc
            or 'wal-g' in dc.lower()
        )
        if not has_backup:
            self.add_issue(
                'high',
                'NIS2 Art.21(2)(c): No database backup strategy',
                'No backup service or scheduled pg_dump found in docker-compose.yml. '
                'Data loss would violate NIS2 business continuity requirements.',
                file_path='docker-compose.yml',
                fix='Add a backup service with scheduled pg_dump to off-site storage (e.g. wal-g or pgbackup).'
            )

    def _check_backup_documentation_exists(self):
        candidates = [
            'docs/backup.md',
            'docs/disaster-recovery.md',
            'RUNBOOK.md',
            'docs/runbook.md',
        ]
        if not any(self.file_exists(c) for c in candidates):
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(c): No backup or disaster recovery documentation',
                'No backup or disaster recovery documentation found.',
                fix='Create docs/disaster-recovery.md with RTO/RPO targets and recovery steps.'
            )

    def _check_rto_rpo_defined(self):
        """Disaster recovery doc must define Recovery Time Objective and Recovery Point Objective."""
        candidates = [
            'docs/disaster-recovery.md',
            'docs/backup.md',
            'RUNBOOK.md',
            'docs/runbook.md',
        ]
        doc_file = next((c for c in candidates if self.file_exists(c)), None)
        if not doc_file:
            return  # covered by _check_backup_documentation_exists

        content = self.read_file(doc_file).lower()
        has_rto_rpo = any(k in content for k in (
            'rto', 'rpo', 'recovery time', 'recovery point',
        ))
        if not has_rto_rpo:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(c): No RTO/RPO targets in disaster recovery documentation',
                'Disaster recovery documentation exists but defines no Recovery Time Objective (RTO) '
                'or Recovery Point Objective (RPO). NIS2 requires demonstrable continuity targets '
                'so that incident impact can be assessed and communicated to authorities.',
                file_path=doc_file,
                fix='Add RTO and RPO targets to your disaster recovery doc, e.g.: '
                    '"RTO: system restored within 4 hours of incident. '
                    'RPO: maximum 1 hour of data loss tolerated (hourly backups)."'
            )

    def _check_health_checks_configured(self):
        dc = self.read_file('docker-compose.yml')
        if not dc:
            return
        count = dc.count('healthcheck:')
        if count < 3:
            self.add_issue(
                'medium',
                f'NIS2 Art.21(2)(c): Only {count} service(s) have health checks',
                'All critical services (db, auth, rest) need health checks for availability monitoring.',
                file_path='docker-compose.yml',
                fix='Add healthcheck: blocks to db, auth, and rest services in docker-compose.yml.'
            )

    def _check_production_docker_compose_exists(self):
        has_prod = (
            self.file_exists('docker-compose.prod.yml')
            or self.file_exists('docker-compose.production.yml')
        )
        if not has_prod:
            self.add_issue(
                'medium',
                'NIS2 Art.21(2)(c): No production Docker Compose override',
                'No docker-compose.prod.yml found. Production should disable Studio, '
                'remove debug ports, and enable SSL.',
                fix='Create docker-compose.prod.yml that overrides dev settings for production.'
            )

import json
import logging
from typing import List

import psycopg

from app.config import Settings
from app.models import IncidentReport

logger = logging.getLogger("sentinel-ai-triage.store")


class IncidentStore:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._memory: List[IncidentReport] = []
        self._db_initialized = False

    def _dsn(self) -> str:
        return (
            f"host={self._settings.postgres_host} "
            f"port={self._settings.postgres_port} "
            f"dbname={self._settings.postgres_db} "
            f"user={self._settings.postgres_user} "
            f"password={self._settings.postgres_password}"
        )

    def _ensure_schema(self, conn: psycopg.Connection) -> None:
        if self._db_initialized:
            return
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS triage_incidents (
                    id BIGSERIAL PRIMARY KEY,
                    incident_id VARCHAR(64) NOT NULL UNIQUE,
                    source_type VARCHAR(32) NOT NULL,
                    category VARCHAR(64) NOT NULL,
                    severity VARCHAR(32) NOT NULL,
                    provider_used VARCHAR(128) NOT NULL,
                    report_json JSONB NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.commit()
        self._db_initialized = True

    def save(self, report: IncidentReport) -> None:
        self._memory.insert(0, report)
        self._memory = self._memory[:200]

        if not self._settings.postgres_host:
            return
        try:
            with psycopg.connect(self._dsn(), connect_timeout=2) as conn:
                self._ensure_schema(conn)
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO triage_incidents
                        (incident_id, source_type, category, severity, provider_used, report_json)
                        VALUES (%s, %s, %s, %s, %s, %s::jsonb)
                        ON CONFLICT (incident_id) DO NOTHING
                        """,
                        (
                            report.incident_id,
                            report.source_type,
                            report.category,
                            report.severity,
                            report.provider_used,
                            json.dumps(report.model_dump()),
                        ),
                    )
                    conn.commit()
        except Exception as exc:
            logger.warning("PostgreSQL incident persistence skipped: %s", exc)

    def list_incidents(self, limit: int = 50) -> List[IncidentReport]:
        safe_limit = max(1, min(limit, 100))
        if self._settings.postgres_host:
            try:
                with psycopg.connect(self._dsn(), connect_timeout=2) as conn:
                    self._ensure_schema(conn)
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT report_json FROM triage_incidents ORDER BY id DESC LIMIT %s",
                            (safe_limit,),
                        )
                        rows = cur.fetchall()
                        if rows:
                            return [IncidentReport(**row[0]) for row in rows]
            except Exception as exc:
                logger.warning("Reading from PostgreSQL failed, using memory cache: %s", exc)

        return self._memory[:safe_limit]

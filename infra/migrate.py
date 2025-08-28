#!/usr/bin/env python3
"""
Database migration runner for AI Policy Analyzer
"""

import os
import sys
import psycopg2
import argparse
from pathlib import Path
from typing import List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MigrationRunner:
    def __init__(self, db_url: str):
        self.db_url = db_url
        self.migrations_dir = Path(__file__).parent / "migrations"

    def get_connection(self):
        return psycopg2.connect(self.db_url)

    def init_migration_table(self, conn):
        """Create migrations table if it doesn't exist"""
        with conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version VARCHAR(255) PRIMARY KEY,
                    applied_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                );
            """)
        conn.commit()

    def get_applied_migrations(self, conn) -> List[str]:
        """Get list of applied migration versions"""
        with conn.cursor() as cursor:
            cursor.execute("SELECT version FROM schema_migrations ORDER BY version;")
            return [row[0] for row in cursor.fetchall()]

    def get_pending_migrations(self, applied: List[str]) -> List[Tuple[str, Path]]:
        """Get list of pending migrations"""
        migrations = []
        for migration_file in sorted(self.migrations_dir.glob("*.up.sql")):
            version = migration_file.stem.split('.')[0]
            if version not in applied:
                migrations.append((version, migration_file))
        return migrations

    def apply_migration(self, conn, version: str, up_file: Path):
        """Apply a single migration"""
        logger.info(f"Applying migration {version}")

        # Read migration SQL
        with open(up_file, 'r') as f:
            sql = f.read()

        # Execute migration in a transaction
        with conn.cursor() as cursor:
            cursor.execute(sql)
            cursor.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)",
                (version,)
            )

        conn.commit()
        logger.info(f"Successfully applied migration {version}")

    def rollback_migration(self, conn, version: str):
        """Rollback a single migration"""
        logger.info(f"Rolling back migration {version}")

        down_file = self.migrations_dir / f"{version}.down.sql"
        if not down_file.exists():
            raise FileNotFoundError(f"Down migration file not found: {down_file}")

        # Read rollback SQL
        with open(down_file, 'r') as f:
            sql = f.read()

        # Execute rollback in a transaction
        with conn.cursor() as cursor:
            cursor.execute(sql)
            cursor.execute(
                "DELETE FROM schema_migrations WHERE version = %s",
                (version,)
            )

        conn.commit()
        logger.info(f"Successfully rolled back migration {version}")

    def migrate(self):
        """Apply all pending migrations"""
        conn = self.get_connection()
        try:
            self.init_migration_table(conn)
            applied = self.get_applied_migrations(conn)
            pending = self.get_pending_migrations(applied)

            if not pending:
                logger.info("No pending migrations")
                return

            logger.info(f"Found {len(pending)} pending migrations")
            for version, up_file in pending:
                self.apply_migration(conn, version, up_file)

        finally:
            conn.close()

    def rollback(self, target_version: str = None):
        """Rollback migrations"""
        conn = self.get_connection()
        try:
            applied = self.get_applied_migrations(conn)
            if not applied:
                logger.info("No migrations to rollback")
                return

            if target_version:
                if target_version not in applied:
                    raise ValueError(f"Migration {target_version} not found in applied migrations")
                rollback_versions = []
                for version in reversed(applied):
                    rollback_versions.append(version)
                    if version == target_version:
                        break
            else:
                # Rollback the last migration
                rollback_versions = [applied[-1]]

            logger.info(f"Rolling back {len(rollback_versions)} migrations")
            for version in rollback_versions:
                self.rollback_migration(conn, version)

        finally:
            conn.close()

    def status(self):
        """Show migration status"""
        conn = self.get_connection()
        try:
            applied = self.get_applied_migrations(conn)
            pending = self.get_pending_migrations(applied)

            logger.info("Migration Status:")
            logger.info(f"Applied: {len(applied)} migrations")
            for version in applied:
                logger.info(f"  ✓ {version}")

            if pending:
                logger.info(f"Pending: {len(pending)} migrations")
                for version, _ in pending:
                    logger.info(f"  ○ {version}")
            else:
                logger.info("Pending: 0 migrations")

        finally:
            conn.close()

def main():
    parser = argparse.ArgumentParser(description="Database migration runner")
    parser.add_argument("--db-url", required=True, help="Database connection URL")
    parser.add_argument("command", choices=["migrate", "rollback", "status"],
                       help="Migration command")
    parser.add_argument("--target", help="Target version for rollback")

    args = parser.parse_args()

    runner = MigrationRunner(args.db_url)

    if args.command == "migrate":
        runner.migrate()
    elif args.command == "rollback":
        runner.rollback(args.target)
    elif args.command == "status":
        runner.status()

if __name__ == "__main__":
    main()

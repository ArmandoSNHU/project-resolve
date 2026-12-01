import os
from pathlib import Path

import psycopg
from psycopg import sql


def main():
    password = os.environ['APP_DB_PASSWORD']
    if len(password) < 32:
        raise ValueError('Application database password must have at least 32 characters')
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        conn.execute('SELECT pg_advisory_xact_lock(8042088)')
        if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname='resolve_app'").fetchone():
            conn.execute(sql.SQL('CREATE ROLE resolve_app LOGIN PASSWORD {}').format(sql.Literal(password)))
        else:
            conn.execute(sql.SQL('ALTER ROLE resolve_app PASSWORD {}').format(sql.Literal(password)))
        # Keep role non-owning; migrations run only with the separate admin account.
        conn.execute('ALTER ROLE resolve_app NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE')
        conn.execute(Path('/app/migrations/001_core.sql').read_text())
    print('Migration 001 applied; tenant policies enabled')


if __name__ == '__main__':
    main()

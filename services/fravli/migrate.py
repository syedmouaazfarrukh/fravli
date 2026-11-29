"""Ordered, transactional migrations run by a separate administrative identity."""
import hashlib
import os
from pathlib import Path
import psycopg
from psycopg import sql


def main():
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        conn.execute('SELECT pg_advisory_xact_lock(18730001)')
        conn.execute('CREATE TABLE IF NOT EXISTS public.fravli_migrations (name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz DEFAULT now())')
        for role, schema, variable in [('fravli_api', 'product', 'PRODUCT_DB_PASSWORD'), ('fravli_workflow', 'workflow', 'WORKFLOW_DB_PASSWORD')]:
            password = os.environ[variable]
            if len(password) < 24:
                raise ValueError(variable + ' must be at least 24 characters')
            if not conn.execute('SELECT 1 FROM pg_roles WHERE rolname=%s', (role,)).fetchone():
                conn.execute(sql.SQL('CREATE ROLE {} LOGIN PASSWORD {}').format(sql.Identifier(role), sql.Literal(password)))
            conn.execute(sql.SQL('CREATE SCHEMA IF NOT EXISTS {} AUTHORIZATION {}').format(sql.Identifier(schema), sql.Identifier(role)))
        conn.execute('REVOKE CREATE ON SCHEMA public FROM PUBLIC')
        path = Path(os.getenv('MIGRATIONS_PATH', '/app/migrations'))
        for migration in sorted(path.glob('*.sql')):
            content = migration.read_text()
            checksum = hashlib.sha256(content.encode()).hexdigest()
            previous = conn.execute('SELECT sha256 FROM public.fravli_migrations WHERE name=%s', (migration.name,)).fetchone()
            if previous:
                if previous[0] != checksum:
                    raise RuntimeError('Previously applied migration changed: ' + migration.name)
                continue
            conn.execute(content)
            conn.execute('INSERT INTO public.fravli_migrations(name,sha256) VALUES (%s,%s)', (migration.name, checksum))
        for role, schema in [('fravli_api', 'product'), ('fravli_workflow', 'workflow')]:
            conn.execute(sql.SQL('GRANT USAGE ON SCHEMA {} TO {}').format(sql.Identifier(schema), sql.Identifier(role)))
            conn.execute(sql.SQL('GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {} TO {}').format(sql.Identifier(schema), sql.Identifier(role)))
            conn.execute(sql.SQL('GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {} TO {}').format(sql.Identifier(schema), sql.Identifier(role)))
    print('Fravli migrations applied; schema roles isolated.')


if __name__ == '__main__':
    main()

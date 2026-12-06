#!/bin/sh
set -eu
: "${NEO_MIGRATION_DATABASE_URL:?Missing database connection}"
: "${NEO_APP_PASSWORD:?Missing generated runtime database password}"
: "${NEO_WORKER_PASSWORD:?Missing generated worker database password}"
DB_URL="$NEO_MIGRATION_DATABASE_URL"
case "$DB_URL" in
  postgres://*) DB_URL="postgresql://${DB_URL#postgres://}" ;;
esac
export DB_URL
python - <<'PY'
import os
from urllib.parse import urlsplit, urlunsplit, quote
base = os.environ["DB_URL"]
p = urlsplit(base)
host = p.netloc.rsplit("@", 1)[-1]
db = p.path
userinfo = p.netloc.rsplit("@", 1)[0] if "@" in p.netloc else ""
admin_url = urlunsplit(("postgresql", p.netloc, p.path, p.query, ""))
os.environ["NEO_MIGRATION_DATABASE_URL"] = urlunsplit(("postgresql+psycopg", p.netloc, p.path, p.query, ""))
os.environ["NEO_DATABASE_URL"] = urlunsplit(("postgresql+asyncpg", quote("neo_app")+":"+quote(os.environ["NEO_APP_PASSWORD"])+"@"+host, db, p.query, ""))
os.environ["NEO_ADMIN_DATABASE_URL"] = admin_url
PY
psql "$NEO_ADMIN_DATABASE_URL" -v ON_ERROR_STOP=1 -v neo_app_password="$NEO_APP_PASSWORD" -v neo_worker_password="$NEO_WORKER_PASSWORD" <<'SQL'
SELECT format('CREATE ROLE neo_app LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT', :'neo_app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'neo_app')\gexec
SELECT format('ALTER ROLE neo_app PASSWORD %L', :'neo_app_password')\gexec
SELECT format('CREATE ROLE neo_worker LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT', :'neo_worker_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'neo_worker')\gexec
SELECT format('ALTER ROLE neo_worker PASSWORD %L', :'neo_worker_password')\gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO neo_app, neo_worker', current_database())\gexec
GRANT USAGE ON SCHEMA public TO neo_app, neo_worker;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO neo_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO neo_app;
GRANT EXECUTE ON FUNCTION neo_accept_family_invitation(text) TO neo_app;
GRANT EXECUTE ON FUNCTION neo_can_read_shared_item(text, uuid) TO neo_app;
GRANT EXECUTE ON FUNCTION neo_enqueue_family_notification(uuid, uuid, varchar, varchar, varchar, timestamptz, varchar) TO neo_app;
GRANT EXECUTE ON FUNCTION neo_claim_due_notifications(integer) TO neo_worker;
GRANT EXECUTE ON FUNCTION neo_finish_notification(uuid, text) TO neo_worker;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO neo_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO neo_app;
GRANT EXECUTE ON FUNCTION public.neo_consume_password_reset(varchar, varchar) TO neo_app;
SQL
export NEO_DATABASE_URL
export NEO_MIGRATION_DATABASE_URL
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-10000}"

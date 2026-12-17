# Render operations

Deploy the repository's render.yaml as one Blueprint. It defines contentpilot → Production, Singapore, a free Docker service and a free PostgreSQL database. Render injects the internal database connection and generates secrets. Keep external database access locked. Liveness is /api/v1/health. Readiness at /api/v1/ready reads a migrated table. The entry command serializes Alembic migrations through a PostgreSQL advisory lock before starting Uvicorn.

Free web hosting sleeps after 15 minutes idle. The free database expires after 30 days, has 1 GB storage and lacks managed backups. Record the expiration shown in your dashboard. Export before the deadline. An expired database requires a paid upgrade to regain access during the 14-day grace period. The smallest paid option starts at $6 per month plus storage. Review workspace billing and spend settings before exceeding included quotas. Sources refresh on demand.

## Backup and restoration
Use a PostgreSQL client matching or newer than the server. Temporarily allow only your current IP in the database's external access rules. Obtain the external URI from Render's Connect panel privately, set PGDATABASE in your shell to that URI and require TLS via PGSSLMODE=require. Run pg_dump --format=custom --no-owner --no-acl --file=contentpilot.dump. Check pg_restore --list contentpilot.dump. Encrypt the backup and keep it outside Git. Remove the allowlist entry afterward.

For recovery, create an empty target database and point PGDATABASE at it. Run pg_restore --exit-on-error --single-transaction --no-owner --no-acl --dbname=<target-database-name> contentpilot.dump with the target host and user set using PGHOST/PGUSER and credentials in your PostgreSQL password file. Verify row counts, Alembic revision and a draft with multiple versions. Only then point the service at the restored database. Remove temporary access and environment credentials.

## Rollback
Revert the faulty Git commit and deploy the known-good revision. Check readiness and sign in. Roll back application code only when it supports the running schema. For an incompatible migration, restore to a separate database first and verify before switching. Downgrading the initial migration deletes all workspace tables.

## Diagnostics
A healthy process with failed readiness indicates database connectivity, expiry or migration problems. Inspect Render deploy logs first. A feed error can mean a timeout, incompatible format, robots policy, or a private destination. AI failure leaves the saved draft intact. On a conflicting edit, copy local edits and load the current saved version before merging them.

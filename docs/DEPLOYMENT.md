# Deploy the evaluator workspace

## Local PostgreSQL

From the repository root run `python scripts/configure.py`, then `docker compose up --build -d --wait`. Open [the local workspace](http://localhost:8000). Use the reviewer email and password in the ignored root `.env`. Compose stores records in the named `trustgate_pg` volume. `docker compose stop` preserves the data.

The image builds the font assets, React application and Python service together. At startup it applies Alembic migrations. In the fictional workspace configuration it also runs the idempotent seed. FastAPI serves the UI, API, liveness, readiness and Streamable HTTP endpoint on one origin.

## Public HTTPS on Render

1. Push this checkout and both npm lockfiles to a repository you control. Keep the local `.env` private.
2. Create or select a Supabase PostgreSQL project. In **Connect**, copy the **Session pooler** connection string. Supply the actual URL-encoded database password and use TLS (`sslmode=require` or `verify-full` with a trusted certificate). Use a database login scoped to the application schema with the privileges required to run its migrations. [Supabase connection options](https://supabase.com/docs/guides/database/connecting-to-postgres)
3. In Render, select **New → Blueprint**, connect that repository and review the single web service in `render.yaml`. The blueprint requests the Free compute plan. Confirm the available service name. TrustGate uses Render’s automatic `RENDER_EXTERNAL_URL` by default; only set `APP_BASE_URL` (exact HTTPS origin without a trailing path) if you attach a custom domain. [Render Blueprint reference](https://render.com/docs/blueprint-spec)
4. Set `DATABASE_URL` to the connection string. Supply a private evaluator email, a unique strong reviewer password and a separate random connector token of at least 32 bytes. Use the Render environment settings. The service reads Render's `PORT` and probes database readiness at `/readyz`. [Render web services](https://render.com/docs/web-services)
5. After the service reports healthy, run `python scripts/verify_deployment.py https://YOUR-ACTUAL-HOST` from another network. Verify evaluator sign-in, follow an existing request deep link, refresh it and confirm persisted state across a restart. Run the protocol check documented in MCP_SETUP, then connect **actual Claude** and submit the live demo request. Put only the verified URLs in the submission.

Free Render services can sleep during inactivity. Before an evaluator session, allow time for a cold start and recheck readiness. An always-on paid plan requires the founder's approval. [Render Free service limits](https://render.com/docs/free)

## Operation

Run one web instance for this release. Take a PostgreSQL backup before changing existing data or applying a new migration. Review migration scripts before deploying to an existing database. Keep the session cookie secure in production. For the demo grant the connector access to the fictional workspace only. Deliver the human and connector credentials through a private password manager share and revoke them when evaluation ends.

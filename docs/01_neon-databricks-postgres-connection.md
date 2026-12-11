# Connect Neon PostgreSQL to Databricks (Lakeflow Connect)

## 1. Query-based vs CDC: which one to use

| | Query-based (polling) | CDC (change data capture) |
|---|---|---|
| How it works | Periodically selects rows where a cursor column (e.g. `updated_at`) is newer than the last run | Reads the Postgres WAL via logical replication and captures every change |
| Captures inserts | Yes | Yes |
| Captures updates | Only the latest state per poll | Every update, in order |
| Captures deletes | No (hard deletes are invisible) | Yes |
| Source setup | None | Logical replication, publication, replication slot |
| Works via Neon pooler host | Yes | **No** (use the direct host) |
| Load on source | Runs queries on tables | Low (reads the log) |
| Typical use | Food orders, catalogs, reporting data | Banking, payments, audit trails, anything needing full history or deletes |

**Rule of thumb:** if you can lose intermediate states and don't hard-delete rows, query-based is enough. If every change matters, use CDC.

---

## 2. Get the values from your Neon connection string

Neon gives a URL like this:

```
postgresql://<USER>:<PASSWORD>@<HOST>/<DATABASE>?sslmode=require&channel_binding=require
```

| Part | Goes in Databricks field |
|---|---|
| `<USER>` (e.g. `neondb_owner`) | **User** |
| `<PASSWORD>` | **Password** |
| `<HOST>` | **Host** (see the pooler note below) |
| (not in URL) | **Port** = `5432` |
| `<DATABASE>` (e.g. `food_order_db`) | Chosen later in the ingestion setup, not in the connection form |
| `sslmode=...`, `channel_binding=...` | Not needed, handled automatically |

### Pooler vs direct host

- The pooled host has `-pooler` in its name: `ep-xxxx-pooler.region.aws.neon.tech`
- The direct host has no `-pooler`: `ep-xxxx.region.aws.neon.tech`

| Ingestion mode | Host to use |
|---|---|
| Query-based | Pooled or direct both work |
| CDC | **Direct host only** (PgBouncer does not support logical replication) |

To get the direct host, remove `-pooler` from the hostname.

---

## 3. Fill in the Databricks "Create a connection to PostgreSQL" form

| Field | Value |
|---|---|
| Auth Type | Username and password |
| Connection name | Any name, e.g. `neon_food_order_pg` |
| User | `<USER>` |
| Password | `<PASSWORD>` |
| Host | `<DIRECT_HOST>` (no `jdbc://`, no `https://`) |
| Port | `5432` |
| Trust server certificate | Leave unchecked (Neon uses a publicly trusted CA) |
| User provided server certificate | Leave empty |

Click **Create connection**.

---

## 4. Enable logical replication in Neon (CDC only)

Not needed for query-based ingestion.

1. Open the Neon console and select your project.
2. Go to **Settings → Logical Replication**.
3. Click **Enable** and confirm.
4. Wait for compute to restart.

Notes:

- It applies to all branches of the project.
- Compute restarts, so do it when nothing important is running.
- An active replication connection can increase compute usage.

---

## 5. Prepare Postgres for CDC

Run these in the Neon SQL Editor against your database. Replace the table names with your own. The exact requirements can differ by Databricks version, so check what the ingestion wizard asks for.

```sql
-- 1. Confirm logical replication is on
SHOW wal_level;   -- expected: logical

-- 2. Publication for the tables to replicate
CREATE PUBLICATION databricks_pub
FOR TABLE public.<table_1>, public.<table_2>, public.<table_3>, public.<table_4>;

-- 3. Replication slot using pgoutput
SELECT pg_create_logical_replication_slot('databricks_slot', 'pgoutput');
```

The role used by Databricks needs replication privileges. Roles created in the Neon console normally already have them.

Useful checks:

```sql
SELECT * FROM pg_publication;
SELECT * FROM pg_replication_slots;
```

An unused replication slot keeps WAL on the server. Drop it if you stop using CDC:

```sql
SELECT pg_drop_replication_slot('databricks_slot');
```

---

## 6. Continue in the Databricks ingestion wizard

1. Select the connection you created.
2. Choose the source database (e.g. `food_order_db`) and the tables.
3. Choose the ingestion mode:
   - **Change data capture** for CDC
   - **Query-based** for polling
4. Pick the destination catalog and schema.
5. Set the schedule and notifications.

---

## 7. Security checklist

- Never commit `.env`. Add it to `.gitignore`.
- Commit only `.env.example` with placeholders:

  ```
  NEON_DATABASE_URL=postgresql://<USER>:<PASSWORD>@<HOST>/<DATABASE>?sslmode=require
  ```

- If a password or full connection string was ever pasted in a chat, screenshot or repo, rotate it: Neon console → Roles → Reset password. Then update Databricks and your `.env`.
- Prefer a dedicated least-privilege role for ingestion instead of `neondb_owner`.

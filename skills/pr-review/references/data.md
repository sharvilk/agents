# Data and migrations

Load this when the diff touches schema migrations, model or entity definitions, indexes, or raw queries.

## Any datastore

- Do model or entity definitions match the migration's columns: names, types, nullability, defaults?
- Are indexes right for the new query patterns? Look at the WHERE, JOIN and ORDER BY of each new query, not only
  the migration. A new index nobody queries costs every write; a new query with no index scans the table.
- Is the down (rollback) step present and correct, or is the project's rule that migrations only go forward? Follow
  the project's rule; if it has none, a missing down step is CRITICAL when the change drops or rewrites data.
- Data integrity: can the new column hold values the old code writes? Can old rows violate the new constraint?
- Order of deploy: if code and migration ship separately, does each version of the code work against the schema
  before and after the migration? Dropping or renaming a column that the previous release still reads breaks a
  rolling deploy.

## Read paths (queries)

- Do the selected columns match the returned type? A missing field is undefined at runtime.
- Are the filters complete (soft-delete flag, tenant, status)? Are joins correct, and could a join multiply rows?
- Is pagination stable: a deterministic order, a cursor that survives inserts, a correct total?
- Performance: a query per loop iteration (N+1), a full read filtered in application code, a missing index.

## Write paths (commands)

- Is the write atomic where it needs to be? Check-then-act without a transaction or constraint is a race.
- Counters and denormalized fields: updated in the same transaction? Can they drift?
- Soft deletes handled the same way everywhere the entity is read?
- Does the write go to the primary, not a read replica?

## MySQL / InnoDB online DDL notes (skip on other databases)

These apply only when the project uses MySQL or MariaDB with InnoDB. On other databases, apply the same questions
with that database's own rules (for example, PostgreSQL's lock levels for `ALTER TABLE` and
`CREATE INDEX CONCURRENTLY`).

- **Row count first.** For a migration on an existing table, estimate the row count. If it is not obvious from the
  context, ask the author; do not guess a table is small.
- **Algorithm.** A bare `ALTER TABLE` may fall back to a full table copy that blocks writes. On large tables
  (rule of thumb: over 100k rows) the migration should name `ALGORITHM=INSTANT`, or `ALGORITHM=INPLACE, LOCK=NONE`
  where the operation supports it, so it fails loudly rather than silently copying.
- **Lock duration.** A copying operation on a multi-gigabyte table can block writes for minutes or hours. If it
  could lock for more than about 30 seconds and the PR names no deploy window, that is a BLOCKER.
- **Index builds.** `CREATE INDEX` is usually in place but still scans the table; on tables over about 10 million
  rows, flag it for an off-peak deploy.
- **NOT NULL on an existing table.** Adding a NOT NULL column needs a default, or three steps: add it nullable,
  backfill, then set NOT NULL. A single step on a large table risks a long lock.
- **Backfills.** A single `UPDATE` over a large table holds locks and bloats the undo log; batch it.

Which of these hold depends on the server version, so name the version assumption in the finding and ask the
author what runs in production.

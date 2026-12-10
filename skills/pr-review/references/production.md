# Production readiness

Load this when the diff touches a hot path (request handlers, queue consumers, scheduled jobs, caches, locks),
calls an external service, adds logging, adds retries, or writes files (rename-over, replace, temp files).

If the repository has a pull-request template with production-readiness questions (commonly "what happens under 10x
load?" and "what is the failure mode if a dependency is slow or unavailable?"), answer each one for this change in
the report, with evidence. If it has none, answer those two anyway.

## 10 times the load

For each hot-path call site, ask what happens at ten times the request volume. Look for quadratic memory growth,
synchronous calls without a timeout, a lock held around a fetch with many retries, and retry patterns where every
caller burns the event loop or the pool. These are what turn a traffic spike into a cascade. Check the order of
calls too: independent calls made one after another add their latencies (run them together), and calls run
together that should be ordered or bounded can exhaust a pool.

## A slow or unavailable dependency

For each external call (database, cache, queue, third-party API, a cache rebuild), ask what happens if it is slow.
Does the call have a timeout? Does it serve stale data on failure or fail the whole request? Does it retry in a
tight loop? If a slow rebuild can make every concurrent caller wait on one lock or rebuild the same value at once, a
cache rebuild guarded by a lock can turn into a lock storm under a spike; that is a BLOCKER. Prefer serving the old
value while one caller refreshes, a short lock with a timeout, and a bounded wait.

## Retries, backoff and idempotency

- An external write that can be retried must be idempotent: an idempotency key, an upsert or a dedupe check. Look
  for a double insert or a double charge on a retry or a redelivered message.
- Retries on reads use exponential backoff with jitter and a bounded budget. Fixed-interval or unbounded retries
  amplify an outage.
- A new catch, retry or circuit-break path with no metric, log or alarm hook is invisible in production: IMPORTANT.

## Hot-path CPU and memory (Node.js and other single-threaded runtimes; skip where it does not apply)

On a single-threaded event loop, work that does not return in about 50 ms of pure CPU blocks every other request.
At ten times the concurrency the queue grows and unrelated requests starve.

- **Synchronous CPU on input sized by the user:** `JSON.parse` or `JSON.stringify` on payloads over about 1 MB,
  deep clones of request objects, regexes on unbounded strings, `pbkdf2Sync`, `scryptSync`, hashing a huge buffer.
  Use async variants or stream.
- **Process spawning in the request path** (`child_process.exec`, `spawn`, `execSync`): spawn cost, and shell
  injection if user input reaches the command. BLOCKER with direct user input; CRITICAL otherwise (move it to a
  worker).
- **Synchronous file system calls in handlers** (`readFileSync`, `existsSync`, `statSync`): they block the loop and
  hang on slow network disks. Use the promise APIs.
- **Large per-request allocations:** building arrays over about 10 MB, or loading a whole table and filtering in
  application code instead of in the query. Stream or paginate.
- **`new RegExp(userInput)`:** a ReDoS surface; anchor it and cap the length, or use a safe-regex library.
- Default severity: IMPORTANT on a hot endpoint, MINOR on an admin or cron path. BLOCKER if the cost scales with
  a user-controlled size on a public endpoint.

## File writes

Writing a file by rename-over or replace can change its mode, owner or ACL (the new temp file's default mode wins),
follow a symlink, or block on a special file such as a FIFO. An error raised by a race on such a path should map to
the right error kind, not a generic failure.

## Logging hygiene

- Use the project's logger and its field and name conventions (read them from `AGENTS.md` or `CLAUDE.md`; sample
  neighbours otherwise). Raw `console.*` calls are a finding where the project has a logger.
- BLOCKER if a log line emits personal data (email, phone, address), secrets or tokens, or internal ids the project
  keeps private.
- Logging inside a loop or on every request is a cost smell.

## Project rules

If the project names deprecated helpers, patterns or modules (a legacy cache helper, a lock decorator, a client
wrapper it is migrating away from), any new caller is a BLOCKER, and the finding names the replacement the project
points to. Read these from `AGENTS.md`, `CLAUDE.md` and the docs they link; do not rely on memory of another
project.

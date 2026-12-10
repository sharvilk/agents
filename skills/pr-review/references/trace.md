# Trace: follow every flow end to end

Load this for every review. The diff shows what changed; a flow shows what the change does. Do not review files in
isolation.

## For each new or modified flow

1. **Entry point.** What triggers it: an HTTP route, a queue message, a scheduled job, a CLI command, a UI event,
   an exported function other code calls?
2. **Validation.** What is checked before the logic runs, and what is trusted without a check? Look at the type the
   validator produces, not the type the author wrote on the handler.
3. **Logic.** What are the preconditions and postconditions? Does each branch do what its name and comment say?
4. **Writes and reads.** What statement or call actually executes? Does its filter match what the logic assumes
   (soft-deleted rows, tenant or owner scoping, status filters)? Is a write sent to the primary store and not to a
   replica that lags?
5. **Storage.** Read the real schema, model definitions, migrations and associations. Do the keys, relationships and
   ownership chains match what the code assumes? A PR's types can be wrong, stale or cast; the schema is the
   authority.
6. **Response.** Does the response shape match what the read actually returns? Look for fields that are undefined at
   runtime because the query never selected them, nullable values serialized as if present, and pagination metadata
   that changes between pages.
7. **Error paths.** For every error the logic raises, find the handler. Does it map to the right outcome (a client
   error is not a server error; a validation failure is not a crash)? If handlers match on message strings, are
   all messages covered?

## Be adversarial at each step

Ask these of every operation, and write down the answer, not just the question:

- **Two at once.** Two requests hit this together. A read-then-write without a transaction or a unique constraint,
  a counter updated apart from the row it counts, a "check it does not exist, then create" sequence: what breaks?
- **A different entity type.** The feature works for type A. Does it work for B, which shares the code path but
  has a different owner, shape or permission?
- **A failure halfway.** Step 1 succeeded and step 2 threw. What is left behind: a half-created record, a count that
  drifted, a cache that was not invalidated, a message sent for a write that rolled back?
- **Empty, huge, repeated.** Zero items, one item, the page boundary, the same request sent twice.
- **A different caller.** An admin, a user who does not own the record, a user in another tenant, no user at all.

## Verify the two models against the code

**Data model.** Do not accept the PR's description of how entities relate. Open the schema or model files and the
migrations. Confirm each foreign key, each uniqueness rule and each default the change relies on exists.

**Authorization model.** Trace who can do what, and compare it with the real permission system: the middleware or
guard each sibling endpoint uses, the ownership chain in the data (record to owner to account), and the roles the
system defines. "Owner" in the PR text must match the owner in the data. Check that the guard runs before the
handler and that the new route is registered where the guard is applied (public, admin and internal routers often
differ).

## What a guard cannot see

When safety rests on a check, ask what the check cannot see, and trace that:

- **Equal content is not the same owner or writer.** Two writers can produce byte-identical data; a fingerprint, hash
  or checksum proves content, not who wrote it.
- **A guard that compares f(a) with f(b) is blind to everything f discards.** List what the normaliser drops (tags,
  whitespace, case, encoding, entities, order) and ask whether losing it matters.
- **An id, number, name or path can be reused after a delete.** "It exists, so it is mine" needs proof.
- **A path or an inode is not a held file.** A path names whatever is there now. A device-and-inode pair (a
  same-file check on two stat results) identifies a file only while you hold it open: once the handle is closed, the
  inode can be freed and taken by a replacement. Safe code keeps the handle open from the check to the act, or checks
  the open handle itself.
- **Check-then-act can be raced.** On a path, a lock or a file, something can replace it between the check and the act.
- **Clocks and file times can be skewed**, including a time in the future.

## State the PR adds

For every piece of state the PR adds (a flag, a cache, a mark, a counter, a remembered value), answer three things:

- **Where it lives**: memory, disk or a remote store.
- **What resets or loses it**: a reload, a restart, a resume, a retry, a failed step, a second instance.
- **What goes wrong in each direction**: too broad (it stays set when it should not, or covers more than intended)
  and too narrow (it is lost or missing when it is needed). Analysing one direction only is not a trace.

## Stated contracts

When the code or its comments state a contract ("never throws", "always returns", "bounded", "idempotent",
"read-only"), check it against inputs the types do not guarantee (malformed, missing, null, oversized, an unexpected
shape) and against every path, including the code's own calls into it. A check on declared types is not proof at
runtime. Do not praise input checks until you have done this.

## Errors after taking a resource

An early return after the code has taken ownership of a resource (a child process, a lock, a file, a connection, a
handle) must still release it: an error operator, `return err` or `throw` between the acquire and the release leaks
it. Check what dropping or abandoning the resource does in that language: a dropped handle may not release what it
holds (a process, a lock, a descriptor) until the program exits.

## Values another writer can change

A value read from a file, a log, a cache, a config or another process's record can be stale, or written for another
purpose. When the change takes a permission, role, identity or limit from such a source, ask whether it can be broader
than the person's own current choice, and what runs with it. Work that runs later or elsewhere with it (a queued job,
a background task) is the riskiest case.

## Loops and walks that must stop

For every loop, walk or recursion the change adds, name what makes it stop, and check that the stop holds for every
input: a cycle; a structure generated as it is walked, where every visit can return a new object, so a set of visited
objects never matches; a retry that never succeeds; a page token that repeats.

## The kinds of element

For every collection the change iterates or looks up, list the kinds of element it can really hold (a nested container,
an empty member, another subtype) and trace the change with each. Code that assumes every element is the plain kind
fails silently on the others.

## Rules and tests the change reverses

Read the pull request's whole test diff and doc diff in every review, even when coverage is partial for the rest (one
too big to read in one pass goes to its own finder: `agents.md`, "Large PRs"): the removed and changed lines there are
where a reversed rule shows. Read the project's docs and recorded decisions on the
behaviour the change touches, on the base branch (search them for the feature's and function's names), and the existing
tests of it. A test the PR rewrites, weakens or deletes is a claim that the old behaviour was wrong: check that claim. A
change that breaks a recorded rule of the product's behaviour (for example "a refund is never issued twice") has a
severe end state (`verify.md`), even when the PR's own docs restate the new behaviour as intended.

## Denormalized data

Wherever a count, total, flag or cache is stored apart from its source, ask whether the update is in the same
transaction as the change it tracks, and what repairs it when the two disagree.

## What to record

For each flow, keep one line of evidence: the entry point, the step where it goes wrong, and the file:line of each
step. That line becomes the proof in a finding. If you cannot complete the trace (the code is generated, lives in
another repository, or you hit a context limit), say which step you did not reach; do not guess it.

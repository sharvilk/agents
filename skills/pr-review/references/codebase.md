# Checks against the existing codebase

Load this for every review. The diff alone is not enough: read code outside the PR to verify what the PR assumes.
Read it at the PR's head revision, without touching the user's checkout (`context.md`).

## What to read outside the diff

- The actual model, schema and association files behind every entity the PR touches.
- Existing similar units (a sibling service, handler, query or component) to see how auth, ownership, errors and
  logging are done. If they handle something differently from the PR, that is a finding or a question.
- Route or handler registration: is the new entry registered where the guard and middleware are applied?

## Sample before calling anything a convention break

Before commenting on a convention, read 3 to 5 similar files: same directory, same role suffix or same layer.
Compare the PR with what they do, not with generic best practice or with what you would write. If the PR matches
the established pattern, do not flag it; the codebase's convention is authoritative. If you cannot find similar
files, say so and frame the finding as a question. A project's written rule (from `AGENTS.md` or `CLAUDE.md`)
outranks a sampled habit, and where the siblings break the written rule, say that too.

A worked case: the PR maps query results with `.toJSON()` and a reviewer wants to flag the missing `.toJSON()` on a
second query. Sampling three sibling queries shows they use a raw-query mode that already returns plain objects, so
the comment would have been a false positive.

## Callers of every changed signature

When a function, method or exported helper changes its signature (a parameter added, removed, renamed or retyped, or
the return type changed), search the whole repository for callers, by function name and by import path. Verify each
caller was updated in the PR. A caller outside the PR still using the old signature is a BLOCKER (a broken caller at
runtime). A compiler usually catches this, except across `any`, dynamic dispatch, string-keyed access and
`as unknown as T` casts.

## Removed symbols (every PR)

A PR can break the rest of the codebase by removing something other files depend on. A type checker catches most of
it, but only if the check actually runs and reaches the broken call site. Check all three shapes:

1. **Whole-file deletion.** Every export of the file becomes a phantom.
2. **A symbol removed from a file that stays.** An `export` dropped, a name removed from a global declaration block
   (`declare global { ... }`, `declare module '...' { ... }`), a method removed from a class, a static constant
   removed (string-keyed callers then fail at runtime, not at compile time).
3. **A re-export removed from a barrel or index file** (`export *`, `export { x } from './x'`). Importers of the
   barrel break even though the source file is intact.

For every file with deleted lines:

1. Extract each removed identifier from the `-` lines (exports, names inside global or module declaration blocks,
   re-exports).
2. Search the repository for each one outside the PR's changed files, for example
   `grep -rn "\bName\b" <source dirs>` or `gh api "search/code?q=Name+repo:{owner}/{repo}"`. Prefer a local search
   on the PR's checkout when you have one: it searches the PR's own code. For a PR in another repository, put
   its owner and name into the query (`gh api` has no `-R`), and search locally only in a checkout of that
   repository.
3. Any hit is potential breakage and a BLOCKER, unless the PR updates every user (check each file in the changed
   list) or the symbol still exists under the same name (moved and re-exported).

Deleted ambient declaration files deserve a specific look: every type inside them is visible project-wide, so one
deleted file can invalidate hundreds of use sites.

**The CI blind spot.** If the PR description or the CI config says the type check is off, failing, out of memory,
deferred to a later PR or intentionally red, assume the compiler will not catch a removal. A manual search is the
only safety net. Flag the regression with confidence; when the check recovers, every broken site fails at once. Also
look at whether the CI job that should catch it ran on this PR at all (`gh pr checks`).

## New imports and calls resolve to something real

Code written with a model's help is known to invent package names and API members
([study of package hallucination](https://arxiv.org/abs/2406.10279)), and a type check that is off or red will not
catch it. For every symbol the PR newly imports or calls from outside the diff (a package, another module, a method
on a library object, an option name):

- Confirm it exists in the version the project locks or installs: read the installed module's exports or type
  declarations, or the library's documentation for that version.
- Confirm the signature and the options match how the PR calls it.
- A name that does not exist, or an option the library ignores, is a BLOCKER when the path runs on ordinary traffic.
  Whether a new package itself is real and what it is: `dependencies.md`.

Read the installed version from the lockfile at the PR's head, not from memory of an older release.

## A second in-house helper beside an existing one

When the PR adds a stateless helper, codec, mapper, wrapper or utility, search by concept (not only by name) for a
module that already does the job. A second cursor codec, base64 helper, retry wrapper or slug function beside the
first is a bug farm: they drift (base64 versus base64url, throwing versus returning null, different validation).

- A duplicate is IMPORTANT: converge on one, or extract a shared core, and cite the existing file.
- Confirm it is the same concept first. A cursor that a query compares against a column is not the same thing as
  an opaque token the client echoes back, even if both are called "cursor".
- Match the category's shape: sample 2 or 3 siblings for a plain function module versus an injectable class versus
  a class of statics, and do not enforce a shape that the precedent itself gets wrong.
- Hand-rolled shape validation where the project uses a schema validator is an IMPROVEMENT, with the validator's
  version of the code shown.
- Do not flag a deliberate, documented divergence that is correct for the use case.

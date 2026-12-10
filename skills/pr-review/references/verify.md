# Verify before you report

Load this before you write the report. It decides what is reported at all, at what severity, and how the gaps are
told. Findings are cheap to produce and costly to read, so this pass removes the ones that should not reach the
author.

## Scope: only what this PR introduces or makes worse

These count as introduced or made worse by the PR. They are reported at their real severity in the findings, never in
the Pre-existing section:

- any defect on a line the PR adds, rewrites, reformats or moves, even if the same defect existed before. Code the PR
  adds is never pre-existing, even when it copies a pattern that already exists elsewhere in the repository: the copy
  is a new instance of the defect;
- any defect in a path the PR newly makes reachable, more frequent, or relied on by new code, including an unchanged
  line whose behaviour the PR changes (a caller of a changed signature, a query on a changed column);
- any risk, gap or limit the PR's own docs, comments, decision notes or roadmap acknowledge and ship unfixed, when
  the PR's own change creates it, widens it, relies on it or touches the lines it lives on. Such a written-down risk
  is still a finding: raise it at the severity its scenario earns, say the PR documents it, and let the author
  decide. A note is not a fix, and "accepted in the docs" lowers nothing. A PR that only writes down a limit in code
  it does not change is credited for documenting it, and the limit goes in "Pre-existing".

### Do not report

- Defects in code the PR does not touch and does not newly depend on (see "Pre-existing" below for real bugs).
- Anything CI already enforces on this PR: a lint, format or type failure that a check which really ran will report.
  If the check did not run, was skipped or is red for another reason, it enforces nothing; say so instead.
- Code an explicit ignore comment silences, when the comment gives a reason. Check the reason is true; a false reason
  is a finding.
- Generated and vendored files, minified bundles, and any path the project's `## Pull request review` section lists
  under `Skip:`. Lock files and snapshot files are skipped by the logic passes only: the dependency pass reads
  lockfiles (the supply-chain checks in `dependencies.md`), and the test-tampering check reads snapshot files
  (`tests.md`). Read generated code only to follow a flow through it.
- Pedantic nits outside the smells sweep: formatting, import order, a lone naming preference.
- Style that matches the repository. What you would write is not the convention (`codebase.md`).

These stay in scope on purpose: rate limiting, open redirects, regex denial of service, outdated libraries and
secrets in Markdown or fixture files (`security.md`, `dependencies.md`). A Low-confidence question with a nameable
scenario also stays.

### Pre-existing (not caused by this PR)

A real bug you meet while tracing, in code the PR does not touch and does not newly depend on, is not dropped (code
the PR adds never goes here, whatever it copies). Put it
in a separate section of the report, with its proof and the severity you would give it. Report at most 5 (more than
that turns an answer about this PR into an audit of the repository). It never counts toward the verdict and gets no
drafted comment unless the user asks; suggest an issue instead.

## Candidates: nothing is dropped silently

After reading the diff once, write a raw list of every suspicious thing, one line each, with no filtering, to `own.txt`
in your temporary folder, before any finder starts; it grows through step 8 and is left as it is once the finder starts.
The finder's list and anything you find later join it in one marked list (`agents.md`, "When to start each"), and that
list is the one you walk before the report. Every candidate ends in exactly one place in the report: a finding, a
Low-confidence question, or a "Not counted" entry (exit (c): the refuter's code; a duplicate, named; an out-of-scope
candidate, named with its reason); in `--logic-only`, a line the mode hides is named in the ledger only. Before the
report, walk the list and write where each line went; the report carries that walk as its ledger (`report.md`, "Say
how it was checked"), every line by its id, so a line with no place shows. A candidate with no nameable scenario still
needs its entry: send it to a refuter (with no agents, cite the code you read that shows there is none). Things the
"Do not report" list excludes are not candidates; one already in the list leaves as `out of scope: <reason>`.

**One check before a question.** Before the refuters start, give every candidate you would otherwise leave as a
Low-confidence question the one check its premise hangs on, when one grep or one read at the head settles it: is the
list ever re-rendered, does any caller pass null, is the flag set before it is read. It is one check per candidate,
not a full trace; note `checked:` and what it showed beside the line in `merged.txt` (`own.txt` when no finder
ran). A check that shows the path makes
it a finding, rated on what the check showed (trace it further only in a layer you are tracing). A check that shows
the premise false makes it a candidate you would drop, and it goes to a refuter with the others (exit (c) below); never
drop it on that check alone. Where no refuter can take it, exit (c) still decides: in a run with no agents, one below
IMPORTANT whose end state is not severe may leave on your own citation of code that prevents its scenario for every
value and every path (the check is that citation only when it shows exactly that); any other, and a claim over the
refuter limit, stays as a Low-confidence row worded as what the check showed, not as a question. On a saved diff there
is no repository to check: skip it and say so. Only what one check cannot settle stays a question, and the question
says what would settle it. Every Low-confidence row carries what its check showed or says why one grep or read
cannot settle it; "none needed" is not a reason while such a row stands. "How it was checked" says how many
candidates got one, and how many of those became findings, went to a refuter, left by exit (c) in a run with no
agents, or stayed as rows.

**The only three exits.** They apply to candidates; smells beyond the sweep's cap of 10 are an allowed overflow:
counted, never a serious candidate, not listed. A candidate, serious or not, leaves the findings only when it is (a)
merged into another finding as a duplicate, (b) out of scope under "Scope" above, or (c) refuted by cited code that
prevents its scenario for every value and every path, in a refuter's REFUTED that you checked. You never drop a
candidate on your own reading, however small: a candidate you believe is refuted goes to a refuter with the serious ones
(a reviewer that judges its own drops sets aside real defects on reasons that do not prevent them). Only in a run with
no agents (`--quick`, a saved diff, or no Agent tool) may exit (c) rest on your own citation, and only for a candidate
below IMPORTANT whose end state is not severe. Likelihood, size, "by design" or "documented" (even with a cited doc), "a
reply is small", "rare", "the caller will handle it" never drop a candidate. It stays, at least as a MINOR row in the
quick-reference table, or as a Low-confidence question when you have not traced it. A claim that something is missing
("no check", "never cleared") states a defect only with the search that shows it, cited. "Not counted" lists the exit
(c) entries, each with its code, plus duplicates merged and out-of-scope candidates; every entry is named by what it is
and its file:line, never by an id or a claim number, which appear only in "How it was checked". So every line of the
list has one destination: a number in the All Issues table, `dup <n>`, `out of scope: <reason>`, `refuted: CLAIM <n>`,
`exit (c): <file:line>` (a run with no agents only) or `below the mode: <tier>` (`--logic-only` only). A number or `dup
<n>` counts only when that row states this line's scenario and end state (the worse end state when two merge; after a
refuter's CORRECTED whose code you checked, the corrected scenario and end state); `refuted: CLAIM <n>` only when that
claim was this line's; `below the mode: <tier>` only for a line the mode hides (`modes.md`: MINOR and below, or
IMPORTANT whose root cause is not a logic defect), at the tier its end state earns, never one that blocks the verdict.
`out of scope` takes a reason "Scope" or the re-review rule (`modes.md`) gives: code the PR does not touch or newly
depend on (a real bug there goes in "Pre-existing"), what CI enforces, an ignore comment with a true reason, a
generated, vendored or `Skip:` path, a pedantic nit outside the smells sweep, style that matches the repository, or in a
re-review a dismissed finding the delta does not worsen; "latent", "untraced", "by design" and "documented" are never
one. Nothing else is a destination: not a note, not "not traced", not "merged into the rows" with no row number, not
"matches the stated design" or "a documented risk", and not a line kept only under "parts not traced", which names code,
never a candidate. A line with no destination becomes a row at the tier its end state earns (at least MINOR, never below
the floor in "Severity calibration"), with Low confidence when you did not trace it.

## Refutation: try to disprove each serious finding

The refutation is done by fresh refuter agents (`agents.md`), not by you: for every candidate rated IMPORTANT, CRITICAL
or BLOCKER, every candidate whose end state is severe (see "Severity calibration" below), and every candidate you
would drop as refuted (exit (c) above), a refuter agent takes up to 5 numbered claims,
given only the slots `agents.md` lists (the claims with their locations, the repository and SHAs), never your reasoning.
You open the code every REFUTED cites, always, and drop the candidate only when that code holds (`agents.md`); you
adopt corrections and may not go below the refuter's severity without saying why in the finding. A serious candidate
that was not refuted independently (claims beyond the refuter limit, an agent failed, no agents available) stays a
finding or a Low-confidence question and never goes to "Not counted"; with no agents at all, no serious candidate in
scope with a
current path is dropped, and the verdict is never APPROVE or READY FOR A PR while one is open. Your own cold re-read,
below, is the fallback in a run with no agents, and how you pick the candidates to send to a refuter as ones you would
drop: re-open the cited file:line as if you had not written it and write the strongest argument that it is wrong. The
refuters and you look for:

- an upstream guard: a middleware, validator, type narrowing or early return before the line;
- a test that already exercises the case, and passes;
- a schema constraint: a unique index, NOT NULL, a foreign key, a default;
- a caller that never passes that value (search the callers; `codebase.md`);
- a feature flag, a config value or dead code that keeps the path from running;
- handling elsewhere in the same PR or in a shared layer you did not read at first.

A refutation (a refuter's, or yours with no agents) drops a candidate only by citing code that prevents its scenario for
every value of what varies: every error code, input, state, platform and path. A category is not a refutation ("it is a
cleanup path", "it is rare", "the docs say so", "one error is already handled"). A refutation that covers one case does
not refute the class: if the code handles error A, the finding about errors B and C stands until their handling is cited
too.

A refutation that rests on an invariant ("write-once", "unique", "only one writer", "always sorted", "cannot be
null") must cite the code that enforces that invariant on every path that changes the state: create, update, delete,
erase or purge, rename, retry, restart, renew, rollback, and reuse of an id, number or name after a delete. If any
path can break it, the refutation fails and the finding stands. If you cannot check every path, the finding stays as a
Low or Med confidence question. A failed or unfinished refutation never becomes an all-clear.

A doc, spec, comment or threat-model line is not a refutation. Read exactly what it promises. If it promises the
property the finding says is broken, the finding stands and the doc is a second witness against the code. If it
excludes the scenario, quote the exclusion and check that it covers this scenario, not a neighbouring one.

A claim that something is absent ("no re-read", "no check", "no lock", "no retry") is checked through the whole call
chain: the function in the diff, what it calls, and its callers. Cite where you looked; a check one call deeper
refutes the claim as written: send the claim, restated, to a refuter.

The other way round, a finding needs every precondition of its scenario to hold at the same time. Before it is
reported, check that no step of the scenario rules out another (a wait that only starts when the loop has already
stopped, a state two steps need in opposite values). A scenario whose steps exclude each other goes to a refuter.

Then decide: **Stands** (nothing found; keep the severity), **Downgraded** (the trigger is rarer or narrower than you
thought; lower the tier, never below the floor in "Severity calibration", and say why) or **Dropped** (only a refuter's
REFUTED, whose cited code you checked). A candidate you cannot refute but cannot fully prove becomes a Low-confidence
question, not an assertion.

**Not counted has a ceiling.** A candidate whose end state is severe (see "Severity calibration" below) may go into
"Not counted" only with a refutation that cites code, except a candidate out of scope, named with its reason (a
pre-existing one stays in its own section). Without one it stays in the findings, at least as a Low or Med confidence
question, whatever you think of its likelihood.

**Say what happens, plainly.** State the outcome on the path the PR adds as it is. Do not narrow a finding to a rare
race or a corner when the ordinary path produces it, and do not recast an escalation on the PR's own path as an edge
case. Doubt goes into the confidence, never into a weaker description of what happens.

Count the dropped ones: the report says how many candidates were dropped on refutation, the four candidate counts
(own, both, finder-only, later; `agents.md`), and how many were refuted, confirmed or corrected, and not checked
independently (`report.md`).

After the merge the finder's candidates and yours are one list; the refuters check them whatever their source.

## Severity calibration

Rate the finding as if it were true. Then adjust by how often the trigger happens and who is affected, with one floor:
the end state sets the least severity. These are the **severe end states**; every other file points to this list:

- data lost, corrupted, or shown to someone who should not see it;
- a security or permission breach, including an action that runs with more permission or authority than the person
  chose (for example a job that runs with rights the person never granted);
- an outage, a hang, or a crash that stops a service, a worker, a job or a run the user started (not a clear error
  message on bad input);
- a resource or process leaked or left orphaned beyond the run that took it (a handle the process closes at exit is
  not one);
- work silently not done: a job, message, write, retry or notification that should happen and does not, with no error
  anyone sees;
- a promise the change makes that callers or users rely on (never throws, bounded or capped, retried, cleaned up,
  read-only, idempotent, at most once), stated in its code, docs or the pull request, that does not hold; or a rule of
  the product's behaviour that the project recorded before this change, in its docs or decision records, and the
  change reverses. A comment, docstring, description or commit message that is only inaccurate, or a coding or
  process convention, is not severe: rate it by what its reader would get wrong.

A severe end state is at least IMPORTANT however rare its trigger, and CRITICAL when the trigger is ordinary; BLOCKER
when it also meets the BLOCKER row in `SKILL.md`. Rarity never lowers the tier below the floor, and neither does a
downgrade; confidence still measures how well you traced the finding. A severe end state that rests on a line not traced
to the end (a Low-confidence question, a finder line you could not confirm, a claim beyond the refuter limit) is rated
at the floor, IMPORTANT, until traced or confirmed; CRITICAL and BLOCKER need a traced path. A candidate's end state is
the worse of the finder's line and your own trace; only a refuter's CORRECTED, whose code you checked, makes it milder.
Keep the finder's scenario and its end state in the finding or question, in its words or plainer; add yours beside it,
never in place of it. "Intended", "by design", "looks deliberate", "documented" and "the PR says so" never lower a tier:
when the PR's code or docs call a severe end state intended, keep its tier and word it as a question to the author (the
PR treats this as intended; say what happens; ask them to confirm it is wanted), and check it against the project's
earlier tests and recorded decisions. The latent cap below applies only when no current path reaches the problem. When a
scenario needs several independent rare conditions at once, name each in the finding so the reader can weigh them.

- Concurrency, retries, redelivered messages, restarts, empty lists and the second request are ordinary triggers,
  not exotic ones.
- A path every user reaches outranks one a few operators reach.
- A latent problem, one that only bites "if a caller ever passes X" or "if someone later adds Y", with no current
  caller and no stated plan, is capped at MINOR. Nothing breaks today, and the later change can be judged when it
  arrives. The exception is a public export of a library, whose callers you cannot see: rate it by the contract.
  Latent is a result of tracing: name the callers you searched (`codebase.md`) and why none reaches the problem today.
  A line you did not trace is not latent but untraced, and with a severe end state it is an IMPORTANT question.

Made-up examples, one per boundary:

- **BLOCKER or CRITICAL.** A retried payment webhook inserts a second charge: money is lost on ordinary traffic and
  cannot be undone, so BLOCKER. A report that leaves refunds out of its totals gives a wrong, visible, recoverable
  number: CRITICAL.
- **CRITICAL or IMPORTANT.** Two edits at once to a shopping cart, last write wins and an item silently vanishes:
  CRITICAL. The same race on a settings row edited a few times a year: IMPORTANT.
- **IMPORTANT or MINOR.** A list query with no limit on a public endpoint, slower as the table grows but not failing
  today: IMPORTANT. The same query on an admin screen that three people use: MINOR. A helper that divides by a count,
  where no caller can pass zero today: MINOR (latent, capped).

## Volume: no target, a cap on the sweep

There is no number of findings to reach. A review that finds nothing says so, and that is a valid result.

- Every real BLOCKER and CRITICAL is always reported, whatever the count.
- Detail blocks (the prose sections) cover every BLOCKER, CRITICAL and IMPORTANT finding, and only those: MINOR and
  below are one All Issues row each. At most 10 IMPORTANT get a block (more than that buries the serious ones); any
  further one lives only as a row in the table, and the report says how many.
- Process notes (no description, the PR could be split, missing context) are not findings and do not count.
  They go in one "Process notes" line in the Verdict section, after "How it was checked". The PR's size goes in the
  report header only.
- Do not restate the diff or describe what the PR does beyond two sentences. The report is as long as its findings
  need and no longer.
- Never write that code "cannot" fail, is "safe", "correct" or "conservative", in praise, a summary or a dropped
  candidate, unless you traced it to the same bar as a finding.
- The smells sweep reports at most 10 items, the most useful first. The cap is there because a long list of small
  items hides the few that matter and costs the author time to answer each one. The rest are an allowed overflow,
  counted in the "Not counted" line, never a serious candidate, not listed.

## What to tell the reader about what you did not count

The verdict carries a "Not counted" line (`report.md`). Keep a running list while you work of what goes into it:

- the exit (c) entries, each with the code that refutes it and the condition that would make it true (never an
  entry whose end state is severe, without cited code), and duplicates merged and out-of-scope candidates: every one
  named by what it is and its file:line, never by an id or a claim number; and the number of sweep items beyond the cap;
- files you skipped (generated, vendored, `Skip:` paths) and why;
- parts you did not trace, and why (generated code, another repository, a context limit; never to save time or
  tokens).

Anything you did not review raises the merge risk, and the verdict never reads as if it were covered.

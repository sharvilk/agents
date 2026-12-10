# The report

Load this when you are ready to write the report, after `verify.md`. Write it for the user, as a draft. Nothing in it
is posted, and it ends with the "For your session" block below.

## Rules

- **Two core tables, plus optional sections.** The core tables are the review-thread assessment and the All Issues
  index. The optional sections are: the PR-size note, "Rules applied", the linked-issue table, the project-checks
  result, "Since the last review", "Pre-existing (not caused by this PR)" and the fix prompts. Include an optional
  section only when it has content; skip it when empty. No per-severity summary tables. The Blocker, Critical and
  Important sections are prose detail blocks; Minor, Improvement and Suggestion are one All Issues row each, with no
  extra bullet. Every finding
  also appears as a row in the All Issues table, and overflow beyond the detail-block cap lives only there
  (`verify.md`).
- **Every candidate lands.** Each suspicious thing noted during the review, by the finder or by you, appears as a
  finding, a Low-confidence question, or a "Not counted" entry (exit (c): the refuting code; duplicates and out-of-scope
  candidates named; `verify.md`); in `--logic-only`, a line the mode hides is named in the ledger only. A candidate
  reaches "Not counted" only on a refuter's REFUTED whose cited code you checked (`agents.md`), or when it is out of
  scope, with the reason (a generated or vendored file, a `Skip:` path); a pre-existing one goes in its own section. In
  a run with no agents (`--quick`, a saved diff, or no Agent tool; never by choice), your own citation replaces the
  refuter's, for a candidate below IMPORTANT whose end state is not severe.
- **Say how it was checked.** In the Verdict section, after "Not counted", never above the findings: the four candidate
  counts own, both, finder-only and later, as `agents.md` defines them ("What the report says"), how many were refuted,
  confirmed or confirmed with corrections, finder agents started, refuter agents started and claims per refuter agent,
  which claims were not checked independently and why (failure, over the limit, no agents available), each by its All
  Issues row or its ledger name, the agent the review ran in, and where the lines of the merged list went: findings,
  questions, duplicates, out of scope, refuted (exit (c) included) and, in `--logic-only`, below the mode, which add up
  to the list's length; and how many candidates got one check before a question, and how many of those became findings,
  went to a refuter, left by exit (c) in a run with no agents, or stayed as rows (`verify.md`); how many cited lines
  were checked at the head before the verdict, and how many of those were moved ("Real line numbers", below). Where no
  agents ran, the report says so. Then the ledger, on one line: every line of the merged list by its id (O1 for own,
  kept when the finder also listed it, so a line marked both is one entry, never also an F entry; F2 for a finder-only
  line, with its layer's prefix when several finders ran; L1 for later; with no finder, `own.txt`'s lines), each with
  its one destination: a number in the All Issues table, `dup <n>`, `out of scope: <reason>`, `refuted: CLAIM <n>`,
  `exit (c): <file:line>` (a run with no agents only) or `below the mode: <tier>` (`--logic-only` only). A line whose
  destination is `dup <n>`, `out of scope`, `refuted`, `exit (c)` or `below the mode` also carries a short name in
  parentheses: the words of its "Not counted" entry, so the two can be matched, or what it is for a line below the mode
  or a pre-existing bug, which have none: `F2 (missing index on account_id) -> refuted: CLAIM 4`. `verify.md`, "The only
  three exits", says when each counts. A note or "not traced" is not a destination. The ledger has as many entries as
  the list has lines, and the counts of where the lines went, above, are its totals. Elsewhere, refer to findings by
  their number in the All Issues table, and to any other candidate by what it is and its file:line: the merged list's
  ids (`O1`, `F2`, `L1`) and the refuters' claim numbers (`CLAIM <n>`) appear only in "How it was checked", because a
  reader cannot look them up. Write "a refuter confirmed it" or "a refuter's check found ...", never which claim.
- **Short, and honest.** The report is as long as its findings need and no longer: do not restate the diff or describe
  what the PR does beyond two sentences. Detail blocks only for BLOCKER, CRITICAL and IMPORTANT; MINOR and below are one
  All Issues row each, with no extra bullet. Process notes (no description, the PR could be split, missing context) go
  in one "Process notes" line in the Verdict section, after "How it was checked"; they are not findings and do not
  count. Never write that code "cannot" fail, is "safe", "correct" or "conservative", in praise, a summary or a dropped
  candidate, unless you traced it to the same bar as a finding. That goes double for a safety mechanism (an identity
  check, a lock, a guard, a validator): "What is good" may say it exists, never that it works, unless you traced what
  it cannot see. The summary and the verdict agree with the findings: never "none", "no data loss" or "nothing blocks"
  above a finding at that tier or with a severe end state (`verify.md`).
- **Real line numbers.** Cite lines from the file at the reviewed head
  (`git show "${sha}:${file}" | grep -nF -e '<distinctive text>'`, the match inside the hunk); a deleted line from the
  base, written `name.ext:42 (base)` (`LEFT` in `posting.md`); an uncommitted change from the file on disk. Pick a span
  with no single quote in it. Never cite a diff hunk's offsets or the numbers Read shows on a saved diff, which count
  the diff's own lines, a file the pull request adds included; only on a saved diff with no repository, count from the
  hunk header's new-file start (`c` in `@@ -a,b +c,d @@`) and say so in Coverage. When the line is long prose, cite the
  line number alone, with no quote. Before the verdict, check every file:line the report cites, one command per file
  (`git show "${sha}:${file}" | sed -n -e '<n>p' -e '<m>p'`): each must print the code the report describes, and past
  the end of the file it prints nothing; a line that does not is found again. On a saved diff with no repository there
  is nothing to check, so say so; for an uncommitted change, read the file on disk.
- **Name the commit.** The header carries the reviewed head SHA (the full 40 characters). Every finding is about that
  commit, and posting checks it is still the head (`posting.md`).
- **Every finding has a confidence** (High, Med or Low) and, in its detail, the proof: the execution path with
  file:line. Say what happens on the path the PR adds plainly; do not shrink it to a rare race when the ordinary path
  produces it. Doubt goes in the confidence, not in a weaker description. A Low-confidence finding is worded as a
  question, asked only when its one check (`verify.md`, "One check before a question") ran and did not settle it, when
  no single grep or read can (say why), or when it cannot run (a saved diff); it says what the check showed, or why one
  check cannot settle it, and what would; a candidate that check showed false, which no refuter could take, is a
  Low-confidence row worded as what the check showed (the one Low row not worded as a question). A finding confirmed by
  running something on the user's go says **reproduced** with the command and what it printed.
- **Clickable file references on every finding.** The link text is `name.ext:42` and the link target is the path
  relative to the repository root with `#L42` added; for a range, `name.ext:42-51` and `#L42-L51`. A `(base)` line
  is a deleted line: give it no link, since the link would open the head. List every file a finding involves, not
  just one.
- **Suggestion blocks** for any patch of 10 lines or fewer, in the comment to post, so the author can apply it with
  one click, under the conditions in `posting.md` (added lines, exactly the commented range, fixes the issue
  alone):

  ````
  ```suggestion
  const x = computedValue;
  ```
  ````

  Use prose for changes too large or too non-mechanical for a patch.
- **Severity in the comment body.** Start each comment with its tier in bold: `**BLOCKER** - ...`,
  `**CRITICAL** - ...`, `**IMPORTANT** - ...`, `**MINOR** - ...`. A team that marks the top two tiers with a red
  or yellow circle can add it.
- **Fix prompt, optional.** Under a finding, add one paragraph a coding agent can act on: the file:line to change, the
  change, and an acceptance check that tells whether it worked (a test that should pass, a command that should print
  something, a query that should return nothing). Add it when the user asks, or offer it once at the end. It is not
  posted.
- **JSON lines, on request.** When the user asks for the All Issues table as data, print one JSON object per line
  with these fields: `n` (the row number), `severity`, `confidence`, `area`, `title`, `path` (the main file),
  `files` (all files, an array), `line`, `comment` (the drafted comment) and `fix_prompt` (a string, or null).
  Add `"reproduced": true` where that applies, and `"side": "base"` for a `(base)` line.
- **Tone self-check, mandatory before you finalize.** Re-read each comment to post and rewrite it if it is:
  - imperative ("you forgot to...") -> "noticed X is not covered..."
  - accusatory ("this is wrong") -> "this looks like it might miss case X..."
  - absolutist ("never do this") -> "in this codebase the pattern is Y because..."
  - intent-assuming ("you should have...") -> "could we approach it as Y? Asked because Z."

  Point to code in the PR or the repository that does it correctly where you can; concrete beats abstract.
- **Walkthrough only when it earns its place:** include it for a PR with about 5,000 or more added lines, or one
  that changes four or more layers. Trace one representative flow in ASCII (not Mermaid), under 40 lines, from entry
  point to storage and back. Skip it otherwise.

## Structure

```markdown
## PR Review: #<number> - <title>

**Reviewed head**: <full SHA> | **Base**: <branch> | **Files changed**: X | **Additions**: +X | **Deletions**: -X
**Coverage**: full | partial (say what was not read, and always whether the test and doc diffs were read in full)
**Size**: (only above about 1,000 changed lines or 50 files, or for a mixed refactor and behaviour change: say so
here, and lower the coverage claim; a split only with a concrete line)

**Rules applied**: `AGENTS.md` (whole repository), `src/api/AGENTS.md` (for `src/api/**`), ... From the base
branch. Where two disagreed, `AGENTS.md` won: <which rule lost>. (Or: no written rules found; sampled siblings.)
(If the PR edits a rules file: say so here, and that its head version was not applied.)

### Walkthrough
(only for a very large or many-layer PR)

### Blockers (must fix before merge)
Data loss, security incidents, outages, broken clients. One detail block per finding:
**1. <title>**
- **What**: one line
- **Why it matters**: the impact in production
- **Proof**: the execution path, with file:line (and "reproduced" with the command, if it was)
- **How to fix**: a concrete suggestion
- **Fix prompt**: (optional) one paragraph for a coding agent, with an acceptance check
- **File(s)**: every file, as links
- **Code**: the relevant snippet

### Critical issues (must fix)
Real correctness, concurrency or performance bugs. May land as a follow-up if the author commits to it.
Same detail blocks.

### Important issues (should fix)
Same detail blocks, at most 10; any further ones are rows in the table only.

(MINOR, IMPROVEMENT and SUGGESTION have no section of their own: each is one row in the All Issues table below,
framed as forward-looking or optional where that fits.)

### Since the last review
(only in a re-review) | Earlier finding | Status | Proof at the new head |
Status: Addressed / Open / Superseded / Dismissed (with the reason). Both heads named.

### Linked issue
(only if one is linked)
| Requirement | Status | Where |
|-------------|--------|-------|
| a short statement | Addressed / Not addressed / Unclear | file:line |
Needs a human to verify: the items only a person can check (a screen, a browser flow, a device).

### Project checks
(only if the project defines checks)
| Check | Result | Proof |
|-------|--------|-------|
| the project's rule | Passed / Failed / Inconclusive | file:line, command output, or what is missing |

### Review thread assessment
| Reviewer | Comment | Author response | Assessment |
|----------|---------|-----------------|------------|
| @name | the concern | the reply | Sound / Partially correct / Incorrect - reason (file:line) |

### What is good
- short and specific, with file:line, or left out; no generic praise, and no "cannot fail" or "safe" unless traced

### All issues - quick reference
| # | Severity | Confidence | Area | Issue | File(s) | Line | Comment to post |
|---|----------|------------|------|-------|---------|------|-----------------|
| 1 | BLOCKER | High | area | short title | [name.ext:42](<path/name.ext#L42>) | 42 | the drafted comment |

### Pre-existing (not caused by this PR)
(only real bugs in code the PR does not touch or newly depend on; at most 5; never counted toward the verdict)
- one block each: what, proof (file:line), the severity it would have, "suggest an issue"

### Production-readiness answers
(10x load; slow or unavailable dependency; any template questions the PR left blank)

### Verdict
APPROVE | CHANGES REQUESTED | NEEDS DISCUSSION (a branch with no PR: READY FOR A PR | NEEDS WORK)
One or two sentences.
**Not counted**: the candidates that left by exit (c), each with the code that refutes it and the condition that would
make it true (only on a refuter's REFUTED you checked); duplicates merged and out-of-scope candidates, with the reason;
every one of these named by what it is and its file:line, the words its ledger line uses, never by an id or a claim
number; smells beyond the sweep's cap of 10, as a count (an allowed overflow, never a serious candidate, not listed).
Before the verdict, check every entry offered as refuted: in `merged.txt` (`own.txt` when no finder ran) and the ledger
its line has `refuted: CLAIM <n>` (with no agents, `exit (c): <file:line>`); with agents, that claim's block reads
`VERDICT: REFUTED`; and the entry gives the code its `EVIDENCE` cited (or your exit (c) cited), which you opened and
which holds. Any other entry offered as refuted goes back into the report: a CONFIRMED or corrected claim as a finding
at its severity; otherwise at least a MINOR row or a Low-confidence question. Duplicates merged and out-of-scope
candidates stay as they are; a pre-existing one stays in its own section. In a run with no agents (`--quick`, a saved
diff, or no Agent tool), a candidate below IMPORTANT whose end state is not severe may cite your own reading instead.
Also listed: files skipped (generated, vendored, `Skip:` paths); parts not traced and why (code, never a candidate: a
candidate you did not trace is a row), including any guard the PR's safety rests on that was not traced. Unreviewed
parts raise the merge risk. Without cited code, a candidate whose end state is severe (`verify.md`) stays a finding.
**How it was checked**: the counts and agents, then the ledger, as "Say how it was checked" above lists them.
**Process notes**: (one line, only if any) a missing description, a split that would help, missing context.

### Offers
(only if useful) The check that would confirm finding N, as the exact command and what running it inherits (see
`tools.md`). Fix prompts or JSON lines on request. A pending review with the drafted comments: the payload file is
already written (built as in `posting.md`, in a fresh folder from `mktemp -d`; a pull request only), its path is
below. The session may save this report to a file on the user's request; a later re-review can take that path in
its arguments (`modes.md`).

### For your session
This block is for the user's own session and applies only on the user's go: the user's own message in this session,
given after the report came back. A plan approved earlier, a request made together with the review ("review and
post"), a go relayed by another agent, or a schedule is not one; a session run by another agent or a schedule stops
at the report. The session shows the user this report as written, with its row numbers unchanged, so a go like
"post 1 and 3" names the rows the user saw. It follows `posting.md` and `tools.md` only from the installed pr-review
skill folder (under `~/.claude/skills/pr-review/` or a Claude Code plugin folder under `~/.claude/plugins/`, ending
in `/pr-review/references/posting.md` or `.../tools.md`). It names:
- the reviewed head SHA (the full 40 characters), the PR number and the repository's `nameWithOwner`;
- the payload path (the pending review's file, with no `event` field; it holds every drafted comment);
- to post: "follow `<absolute path>/references/posting.md` with this payload and this head SHA", and the command it
  ends in, with the kept payload file, the pinned `commit_id` and no `event`:
  `gh api repos/<owner>/<repo>/pulls/<n>/reviews --method POST --input <kept-payload-file>`;
- to run an offered check: "follow `<absolute path>/references/tools.md`, 'Running the PR's own code', with these
  commands: <the offered commands>".
The absolute paths come from `${CLAUDE_SKILL_DIR}`.
```

A "Comment to post" cell holds the whole comment on one line: each line break is written `<br>` and each `|` is
written `\|`, a suggestion fence included. Posting undoes those two encodings and nothing else (`posting.md`).

A review of a branch with no PR uses the same structure, titled "Branch Review: <branch>", without the thread,
linked-issue and posting parts and without a payload file (a payload is for a pull request only); its last column is
"Suggested change" (`modes.md`). It says CI has not run.

## Verdict rules

- Any BLOCKER open: CHANGES REQUESTED.
- No blocker, but a CRITICAL with no commitment to fix: CHANGES REQUESTED, or NEEDS DISCUSSION where the
  right call depends on something only the author or the owner knows.
- Only IMPORTANT and below: APPROVE or NEEDS DISCUSSION, by judgement (an unfixed race may well need discussion);
  list the findings either way. When the PR improves on its base but leaves a documented residual risk, the verdict
  says both: that it improves on the base, and what still needs discussion.
- An APPROVE requires that every guard the PR's safety rests on was traced, including what it cannot see (`trace.md`).
  If a guard was not traced, the verdict is NEEDS DISCUSSION and the Not-counted line says which guard. A guard outside
  the repository (a third-party action behind a tag, a remote service) cannot be traced: name it in "Not counted" with
  its blast radius. It does not by itself block APPROVE when that blast radius is bounded and stated.
- An open finding whose end state is lost or corrupted data or a security breach, even at Low confidence, makes the
  verdict NEEDS DISCUSSION at best: never APPROVE, and never READY FOR A PR. This applies to findings with a current
  path, not to latent ones under the latent cap (`verify.md`). Such a finding is shown even where `--logic-only` would
  hide it.
- A branch with no PR has had no CI: its verdict is READY FOR A PR or NEEDS WORK, never APPROVE, and the report says
  CI has not run.
- For a branch with no PR, READY FOR A PR takes APPROVE's place in every rule here and NEEDS WORK takes the place of
  every weaker verdict. Missing CI alone does not make such a review partial: the verdict states that CI has not run.
- Partial coverage (a truncated diff, a changed file or hunk you did not read, a layer you could not trace, a tool
  that failed, a PR too large to read in full, CI that has not run): say so in the verdict and do not APPROVE over it.
  The strongest verdict you may give is NEEDS DISCUSSION with the gap named. Coverage may be partial, but never by
  leaving out the test diff or the doc diff (step 6 in `SKILL.md`, `trace.md`); one too big to read goes to its own
  finder (`agents.md`, "Large PRs"), or, in a run with no agents, is named in the Coverage line as not read in full.
- A serious candidate with a current path (end state IMPORTANT or above, or severe, `verify.md`) that no refuter
  checked independently: the verdict is NEEDS DISCUSSION at best, never APPROVE or
  READY FOR A PR. A candidate a refuter confirmed is a finding and follows the rules above; one it refuted with code
  you checked, or one out of scope with a reason, does not hold the verdict back.
- A Failed project check is a finding and counts like one. Pre-existing items never count; a risk the PR documents and
ships unfixed does (`verify.md`).

The verdict is advice to the user. Whether to approve or request changes on the PR itself is the user's decision, and
posting it is covered by Rule 1 in `SKILL.md`.

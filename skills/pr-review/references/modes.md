# Other ways to run: a re-review, a branch with no PR, and `--logic-only`

Load this for a `re-review` in the arguments (`/pr-review N re-review`), for a branch with no PR (`/pr-review <branch>`,
or no target on a branch with commits), for a saved diff, for a quick run (`--quick`), and for a run with
`--logic-only`. Rules 1 to 5 in `SKILL.md` apply to all of them.

## Re-review

The goal is to say what changed since the last review, not to start over. It runs only when the arguments say
`re-review`. Finding an earlier review by the user on the PR is not enough: with no such argument, do a full review
and add one line to the report saying a re-review is available.

```
  earlier findings          old head ..... new head
  (where they come from)         \           /
           |                      git diff old..new
           v                            |
  mark each: Addressed / Open / Superseded / Dismissed
           |                            |
           +---------> new findings only on what the delta adds or worsens
```

1. **Record both heads.** The reviewed head of the last review (the SHA in its report; for the user's GitHub review,
   that review's `commit_id`) and the current head (`gh pr view <n> --json headRefOid`).
2. **Find the earlier findings.** In this order, and say which you used:
   - an earlier report whose path is given in the arguments (the user's session may save a report to a file on
     request, and a later re-review takes that path in its arguments);
   - the user's own earlier review on the PR (their review comments, found with `threads.md`, by their login:
     `gh api user -q .login`); the old head is that review's `commit_id`;
   - if neither exists, say so in the report and do a first review. Do not guess the earlier findings.
3. **Diff the heads.** `git fetch <remote> pull/<n>/head`, then save `git diff <old>..<new>` to a file in your
   temporary folder and Read it in parts, as step 2 of `SKILL.md` does with `pr.diff`. If the old head cannot be read
   (a force-push removed it), re-read each earlier finding at the new head and say that the delta was not diffed.
4. **Mark each earlier finding**, with proof at the new head (file:line):
   - **Addressed**: the code changed so the scenario no longer triggers.
   - **Open**: the scenario still triggers at the new head.
   - **Superseded**: the lines it pointed at were rewritten or removed, so it no longer applies as written. If the
     new code has a problem, that is a new finding.
5. **Never re-raise a dismissed finding**, and never restate one in new words to get around that. A finding is dismissed
   when its thread is resolved with a reason you checked in the code, or by a refuter's REFUTED whose cited code you
   opened and found to hold; list it in "Since the last review" with that reason. "Documented", "accepted" or "known
   limit" is not by itself a sound reason (`verify.md` Scope). Raise it again only if the new code makes it worse, and
   say what changed.
6. **New findings** only for code the delta adds or makes worse; the same scope and refutation rules as any review
   (`verify.md`). Your own pass (steps 6 to 8 of `SKILL.md`) covers the delta, and `own.txt` holds its candidates.
   The finder (step 9 of `SKILL.md`) gets the old head as its base SHA, so it reads the same delta (the PR's base when
   the old head cannot be read); a finder line that repeats a dismissed finding is out of scope unless
   the delta makes it worse (item 5).
7. **Threads.** Read their state again (`threads.md`). Never resolve a thread without the user's go.

The report has a "Since the last review" section with the status table, before the new findings, and names both
heads.

## A branch with no pull request

Used when the user wants a review of their own work before opening a PR, or no open PR matches the branch. There is
no PR, so there are no threads, no linked issue from GitHub, no CI results and no posting. The report is for the
user alone.

First check that there is something to review. If the current branch is the default branch with no changes against it,
or the diff is empty, say there is nothing to review, in the report, and stop.

1. **The base** is the merge-base with the default branch. Find the default branch with
   `git symbolic-ref --short refs/remotes/origin/HEAD` (or `gh repo view --json defaultBranchRef`), then:

   ```bash
   git merge-base HEAD origin/main
   git diff <merge-base>...HEAD > <temporary folder>/pr.diff
   git log --format=%B <merge-base>..HEAD
   ```

   Read `pr.diff` with Read, in parts, to its end, as in a full review. Use the real default branch name in place of
   `origin/main`. For a branch the user names that is not checked out,
   use its ref in place of `HEAD`; do not switch to it.
2. **Uncommitted changes.** Check `GIT_OPTIONAL_LOCKS=0 git status --porcelain` (read-only) and say in the report
   whether there are any, and how many files. Include them in the review only if the arguments ask; then save
   `git diff HEAD` to a file in your temporary folder, Read it in parts, and list untracked files by name.
3. **The head** is `git rev-parse HEAD` (or the named ref's commit). The report records it.
4. **Rules** come from the default branch, as in `context.md`, not from the branch. If the branch edits a rules file,
   flag it.
5. **Intent.** With no PR description, read the commit messages for what the change is for. If a commit message or the
   branch name names an issue, read it as in `context.md`; otherwise skip the linked-issue step and say what you
   took as the intent.
6. Everything else is the same: trace, passes, codebase checks, the finder, refutation, severity, the report. Name it
   "Branch Review: <branch>". The "Comment to post" column of the All Issues table becomes "Suggested change". In the
   report, offer the tests or checks that would confirm a finding; do not run them without the go (`tools.md`).

7. **No CI has run** on a branch with no PR. Its verdict is READY FOR A PR or NEEDS WORK, never APPROVE, and the report
   says CI has not run. READY FOR A PR takes APPROVE's place in every verdict rule and NEEDS WORK the place of every
   weaker verdict (`report.md`); missing CI alone does not make the review partial. The `gh pr` commands in
   `SKILL.md` do not apply: steps 1 to 5 above replace them.

When the PR is later opened, `/pr-review N` starts a normal review of it.

## The `--logic-only` mode

A narrow pass with no style noise. Run the trace, data, api, security, ci, llm, tests, production and codebase checks;
skip the smells sweep and the rest of the dependency pass (except a BLOCKER the project's own rules name), but keep its
"every new package exists" and "every new import resolves" checks (they can be BLOCKERs). Report every BLOCKER and
CRITICAL, and IMPORTANT only where the root cause is a logic defect. Suppress MINOR, IMPROVEMENT and SUGGESTION, but
show any finding that blocks the verdict (`report.md`). Convention rules stay inert; caller and removed-symbol checks
still run. The finder and the refuters run as in a full review (`agents.md`); in the ledger (`report.md`), a line the
mode does not show is `below the mode: <tier>`, with the tier its end state earns (`verify.md`, "The only three
exits").

## A saved diff

When `gh` is unavailable and the arguments give a diff saved to a file, the review reads that file with Read, in
parts, to its end, and makes its temporary folder as step 2 does, for `own.txt`. No finder and no
refuters run, `own.txt` is still written, and the no-agents rule applies (`agents.md`, "When agents cannot be
started"). No payload is written. Callers and removed symbols were not verified (there is no repository to search),
and the verdict is never APPROVE.

## A quick run

`--quick` in the arguments asks for a quick single-agent run: no finder and no refuters, `own.txt` is still written, and
the no-agents rule applies (`agents.md`, "When agents cannot be started").

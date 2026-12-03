# Operating prompts

Short prompts you paste to a coding agent at a given moment, for the things you otherwise retype every session. A
rule the agent must follow always belongs in its instructions file; a prompt is for the moment you want it to do the
thing now. Paste one as it is, or lift a line, and replace each `<angle-bracket>` placeholder with your own value.
Five are written out here. Six more are covered by a skill or guide, listed at the end.

## Table of contents

- [Ship and watch it land](#ship-and-watch-it-land)
- [Reset for the next phase](#reset-for-the-next-phase)
- [Re-derive every shipped marker from the code](#re-derive-every-shipped-marker-from-the-code)
- [Clean up what this replaced](#clean-up-what-this-replaced)
- [Refute before you fix](#refute-before-you-fix)
- [Prompts covered elsewhere](#prompts-covered-elsewhere)

## Ship and watch it land

**When:** right after a merge that deploys.

```text
This is heading out to production now. Monitor the deploy in <CI system>, and once it reaches <runtime>,
check with the <cloud CLI> as well to make sure nothing broke: no new error logs and no new API errors.
```

A green pipeline does not show a healthy application. Three traps this catches:

- Wait for the deploy job's own final state, not "no checks pending": a CI provider registers checks as jobs
  start, so a watcher can exit before the deploy job appears.
- A rollback can report success. Confirm the version that is actually running.
- Compare against a baseline. "No errors" cannot be checked; "no error signature that was not there before this
  deploy" can.

Never merge on red: find the cause of the failure instead of re-running.

## Reset for the next phase

**When:** after every pull request and every phase.

```text
Now clean up the local branch and the worktree, then pull <default branch> and start the next phase the
same way: a new worktree and a new branch. Do this after each PR and each phase.
```

Remove the worktree, delete the local branch, and delete the remote branch only if this work created it. Then pull
the default branch and run `git worktree add` for the next piece. Never run `git checkout -b` inside an existing
worktree: it orphans the branch already there. The main checkout stays on the default branch.

## Re-derive every shipped marker from the code

**When:** before you trust a roadmap, especially on returning to a project or after a compaction.

```text
Go through the roadmap and verify each item marked shipped against the actual source, not the tracker.
Where the doc is ahead of reality, fix the doc and tell me what was never built.
```

A "shipped" or "done" marker is a claim about the code. A mitigation marked closed that was never built is a
correctness risk, and a tracker drifts ahead of reality far more often than behind it.

## Clean up what this replaced

**When:** at the end of any change that supersedes something.

```text
Now remove what this change replaced: dead code, unused assets, stale exports, and any docs still
describing the old path.
```

The replacement is the interesting half, so the removal is the half that gets skipped. What is left behind still
compiles, still ships, still turns up in search, and still reads as current to the next person.

## Refute before you fix

**When:** right after an adversarial review, before you act on anything it returned.

```text
Triage those findings: refute each one against the code before fixing anything, and tell me which were
false alarms.
```

Reviewers hunting for flaws are rewarded for producing them, so a finding is a hypothesis, not a defect. Fixing an
unrefuted finding is how a review makes the code worse, and the refutation pass is the cheapest place to catch a
reviewer that misread the control flow.

## Prompts covered elsewhere

Six more prompts have a fuller home, where a skill runs it or a guide explains it:

- Never nuke the todo list: [todo-sync](../skills/todo-sync/README.md).
- Recover a compacted session: [todo-sync](../skills/todo-sync/README.md).
- Adversarial review: [crossfire](../skills/crossfire/README.md).
- Write the gate, not the sweep: [writing gates](../guides/writing-gates.md).
- Mark what you verified versus what you inferred:
  [documenting projects](../guides/documenting-projects.md#4-separate-what-you-saw-from-what-you-infer).
- Keep going while you are away: [away-loop](../skills/away-loop/README.md).

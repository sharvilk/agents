# Working with subagents, and adversarial review

A subagent is an agent your agent starts to do part of the work. It is useful, and it is the easiest way to spend a
lot for little. This guide is for you if you let agents start agents, or you brief them yourself. It covers when a
subagent is worth its cost, how to brief one, how to check its work without trusting it, how to keep a pile of them
from hurting your machine, and how to run an adversarial review that finds real flaws.

## Table of contents

- [1. Spawn one only when it buys something](#1-spawn-one-only-when-it-buys-something)
- [2. Write the brief: it is the agent's only context](#2-write-the-brief-it-is-the-agents-only-context)
- [3. Choose the model on every spawn](#3-choose-the-model-on-every-spawn)
- [4. Verify independently, never by self-certification](#4-verify-independently-never-by-self-certification)
- [5. Run an adversarial review](#5-run-an-adversarial-review)
- [6. Size parallelism to the machine](#6-size-parallelism-to-the-machine)
- [7. Watch every run you start](#7-watch-every-run-you-start)
- [8. Keep agents out of each other's way](#8-keep-agents-out-of-each-others-way)
- [Checklist](#checklist)

## 1. Spawn one only when it buys something

A subagent starts with nothing. It re-reads everything you give it, you see only its summary, and you cannot watch it
work. Its mistakes come back in the same confident voice as its findings. Weigh that against what it saves.

```
 worth a subagent                         do it yourself
 ----------------                         --------------
 independent work that can run            a handful of tool calls
   in parallel                            a lookup whose target you know
 a big read that would flood              a check you could run inline
   your own context                       work you cannot yet brief clearly
 an independent check of finished work
```

If you cannot write a clear brief, you do not understand the task well enough to hand it off. Do not also run what
you delegated: wait for the result.

The cost has three parts: how many run, how much each reads, and which model each runs on. Context is the largest.
Every call re-reads the agent's whole context. On the price list at the time of one measurement, a cached read cost the
same on a cheap model as on the strongest, so a brief that grows a huge context cost more than any model swap saved.
Prices change: on the list of 2026-12-02, a cheaper model's cached read can cost half as much ($0.10 per million tokens
on Sonnet 5.5 against $0.20 on Opus 5.5, per [pricing](https://platform.claude.com/docs/en/about-claude/pricing)), so
the swap saves more than it did, but the size of the context still sets the bill. Give one builder one phase, and split
a brief that would need more than about 200,000 tokens.

## 2. Write the brief: it is the agent's only context

The brief is all the agent knows. Brief it as you would a capable colleague who has never seen the project.

| Put in the brief | Why |
| --- | --- |
| The goal and what "done" means | The agent cannot ask you in the middle |
| What you already ruled out | An agent given your hypothesis tends to return it confirmed |
| The files and documents to read | It reads those, not the whole repository |
| The scope, explicit and narrow | One brief per scope, no overlap between parallel agents |
| The place it works: one worktree or folder | It stays out of everything else |
| What to return, and how | Ask for incremental output, so a usage limit loses one item, not the run |
| The footer below | Do not count on it having loaded or weighed your rules file |

Do not hand over your conclusion and ask for a review of it. For a review that is not anchored on yours, give the
agent the code, not your verdict.

### The footer

Every brief ends with the same few lines. Some agent types load your rules file and some do not, and a brief that asks
for the opposite wins, so do not count on the agent having loaded or weighed your rules:

1. **Commit only on the gate's exit status.** "Done" means the item's check passed, not that the agent believes it
   did. Run the full gate again after merging the base branch.
2. **Never disguise code to pass a check.** No renaming to dodge a pattern, no widening an exemption, no editing the
   check. If the check is wrong, report it. If a narrow, named allowance is truly needed, say so and justify it.
3. **Stop every process you started.** Tests, benchmarks, watchers and servers end before you report, including
   children left behind when a test fails.
4. **Never print secrets,** or anything that may hold one: no config dumps, no `env`, no credential files, and no other
   process's command line or environment. Use process ids.
5. **Never start subagents of your own.** Limits count the whole tree.
6. **Stay in your own worktree and scratch folder,** and never touch the main checkout.

Add the model, the budget (section 7) and the output you want. See
[Instructing your coding agents](instructing-coding-agents.md) for why each of these rules exists.

## 3. Choose the model on every spawn

If you leave the model out, the agent takes its definition's model, else the parent's, which is often the strongest.
Pass it every time.

| Job | Model |
| --- | --- |
| Builders, searches, sweeps, finders, reviewers, running tests | The cheaper tier |
| One final verdict per phase | The strongest, briefed with the diff and the findings, not the history |
| Pure listing and counting | The smallest |

The reasoning is cost. In a week of one person's agent transcripts, strongest-model subagents were a large share of
spend, yet pricing the same tokens at the cheaper tier's rate would have saved only a modest part, because most of the
cost was cache reads, which on that price list cost the same on both (on the 2026-12-02 list they can differ by half, as
section 1 notes). The saving came from two rules together: the cheaper tier does the work, and a brief stays small.

A verdict is worth the strongest model because it is one decision made on little text. A hundred finder runs are not.

## 4. Verify independently, never by self-certification

An author's tests share the author's blind spots. A builder that says "all green" has told you what it ran, not what
is true.

> What happened to me: on one pull request a green 42-test gate and green CI still hid 20 real issues. Independent
> reviewers found them over two rounds, among them a regression in already-shipped code and a content-loss bug. In
> another change, a verification agent caught a bad ignore rule in a scaffold and mismatches between runner and
> compiler that the author's own runs had passed.

So make verification a separate step by default.

```
  builder ──commits──> frozen copy ──> verifier re-runs the gates ──> pass or fail
                          (its own        (build, typecheck, lint,       it is the check,
                           checkout)       tests; cheaper model)         not the builder's word

  non-trivial work (three or more files, or an architectural choice) then also gets:

  reviewers, each with its own lens and a non-overlapping scope ──> findings
        (cheaper model)                                                 |
                                                                        v
  a verifier tries to refute each finding ──> survivors ──> one verdict (strongest model)
```

- **After each build phase, a separate agent re-runs the gates.** Its run is the check.
- **Run the gates on a frozen copy.** A verifier that tests the worktree still being edited reads files that change
  under it: a shell script rewritten mid-run broke a test run with nine false failures, and the run proved nothing
  about either version. Give it a detached checkout of one commit (`git worktree add --detach <path> <sha>`), pinned
  for the whole run, and name the commit in the brief.
- **Reviewers have non-overlapping scopes,** for example architecture and correctness, scale and cost, security and
  privacy. Overlap spends tokens on the same finding.
- **Check every finding before you believe it.** A verifier whose job is to refute a finding treats "unsure" as
  refuted, so only findings that survive are reported.
- **A small change that adds a new failure mode still gets the review.**
- **A check per command can hide a failure.** "The same N commands fail as on main" can conceal a new failing test
  inside a command that was already red: one did, until the pull request was merged. Compare per test, with
  messages, or test the merge with the current base.

## 5. Run an adversarial review

An adversarial review sends several agents, each with a distinct lens, to hunt for flaws in what was built, end to
end, not just in the diff. Run it before you merge any phase, or any increment worth its own pull request. The
[crossfire](../skills/crossfire/README.md) skill runs one for you: read-only reviewers with different stances,
a verifier that tries to refute each finding, and a chair that gives the verdict.

### Set the stop rule before round one

Without a stop rule a review loops. Each round closes the last round's gaps and opens new ones. Decide first:

| Class | Meaning | What you do |
| --- | --- | --- |
| High | Plausible honest code slips through, or realistic code fails | Fix it in this change |
| Out of scope | Deliberate evasion (escaped names, computed keys) | Leave it to types, runtime checks, review |

Count false positives as heavily as misses. A fix that makes honest code fail is a defect, not a hardening.
See [Writing your own gates](writing-gates.md#8-set-the-stop-rule-before-the-first-review-round) for an example.

### Pick lenses

| Lens | It asks |
| --- | --- |
| Correctness, end to end | Does the whole system do the right thing, traced from input to output against the spec? |
| Bug hunt | Edge cases, error paths, leaks, concurrency, off-by-ones, regressions in shipped behaviour |
| Security and privacy | Untrusted input, injection, authorisation, secrets in logs or fixtures, supply chain |
| Scale and performance | Memory and cost bounds, hot paths, fan-out, large inputs |
| Code quality | Naming, duplication, dead code, typed errors, fit with your standards |
| Testing quality | Do the tests cover the invariants and edges, or give false confidence? |
| Docs against code | Does the code match what the docs say? |
| Anything else | An open invitation to report what the other lenses miss for this domain |

On docs against code: a "shipped" or "done" marker in a roadmap is a claim about the code. Re-derive it from the
source. A roadmap that runs ahead of reality, with a mitigation marked closed that was never built, is a correctness
risk, not a formatting slip.

### Handle the findings

- **Keep each finding concrete:** severity, location, why it matters, the fix. Reject false alarms.
- **Rank by severity and give each an action:** fix now, or log it with its severity and the phase it is deferred to.
- **Every real fix lands with a test that fails without it.**
- **Re-review once after fixing.** The first fix round often over-corrects.
- **After about two rounds, returns diminish,** and real-world validation beats another synthetic round.
- **Reviewers never start reviewers.** Finders run on the cheaper model, and the verdict runs on the strongest.

## 6. Size parallelism to the machine

There is no fixed cap on how many agents run at once. The cap is your machine, and the signal is its load. Check
before you start heavy work: parallel agents, full test suites, installs.

| Command | What it shows |
| --- | --- |
| `memory_pressure \| tail -1` | System-wide free memory, as a percentage |
| `sysctl -n vm.loadavg` | Load, to read against the core count |
| `df -h /path/you/work/on` | Free space |

Size the number of agents to the headroom. If load is high or free memory is low, run fewer agents, and run suites one
after another. Forbid synthetic CPU load in briefs: a reviewer once started busy loops to test its tests for flakiness
and pushed the load past the line itself. Judge timing dependence from the code and from repeated runs at normal load.

> What happened to me: three builder and verifier agents plus local test runs drove a laptop's load past the number of
> cores and free memory to a fifth. The machine stopped responding until it was shut down. A later rule written in
> prose, "stay under this load", slipped: three of about ten agents ran a heavy step above the line.

A blocking wait script is a gate the agent cannot forget. It returns zero when the machine is quiet and non-zero after
its time budget, and the agent runs the tests only on zero. Put it in the brief as a command to run, not as a
sentence to remember.

## 7. Watch every run you start

Every test, benchmark, build, install, watcher and background job, yours or an agent's, gets a budget before it
starts: about twice its normal time, and the CPU it should use. Track it by process id and working directory.

1. **Stop it the moment it outlives its budget,** spins after its work should be done, or survives the agent that
   started it.
2. **Stop politely, then forcibly.** `kill <pid>`, then `kill -9 <pid>` if it is still there a moment later. A process
   stuck in a synchronous loop never runs its signal handler.
3. **Match by process id, never by pattern.** `pkill -f` can kill your own watcher.
4. **List strays after every report and before every status update:** processes whose working directory is under your
   worktrees, showing process id, parent, age, CPU, memory and command name only, never full command lines or the
   environment. Stop the ones you started.
5. **Put the same rule in every brief,** so the agent clears its own children before it reports done.

The loop below finds each process's directory with `lsof -a -d cwd -p <pid>` and prints only those fields.

```
for p in $(pgrep -x node) $(pgrep -x zsh); do
  c=$(lsof -a -p "$p" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')
  case "$c" in "$HOME"/<project>*) ps -o pid=,ppid=,etime=,%cpu=,rss=,comm= -p "$p";; esac
done
```

A stray is one whose age is past its budget, whose CPU stays high after its work should be done, or whose agent
has already reported. Its parent may be the agent's idle shell, not process 1, so looking only for orphans misses it.
Mutation runs breed strays: a mutant that loops forever leaves a test worker spinning at full CPU for hours,
after the run and after its worktree is gone, so check for it after those runs.

> What happened to me: a child process of a benchmark run kept one core at 100 percent for nearly nine hours after the
> agent that started it had reported done. It ran under every timing measurement that morning, and I felt the slowdown
> before anyone looked. Nothing in the run had a budget, and nobody listed what was left running when the agent
> reported.

If the harness refuses a `kill` on a process it did not see you start, do not work around it. Give the person at
the keyboard the process id, its age, CPU and directory, and the exact command.

## 8. Keep agents out of each other's way

Agents that share a folder or a checkout overwrite each other.

- **Give each agent its own scratch folder,** named in its brief. Parallel agents otherwise overwrite each other's
  scripts, or run one another's.
- **Give each agent its own worktree,** and say that it uses `git -C <its worktree>` and nothing else. An agent must
  not touch the main checkout.
- **Check the main checkout after every agent.** An agent that works in a folder that is not its worktree can
  detach the main checkout's branch, because when the folder sits inside the main checkout's tree, git walks up to
  the main checkout. List `checkout`, `switch`, `stash`, `reset` and `pull` as forbidden in the brief, and look at
  which branch is checked out when each agent returns.
- **Never test the tree that is being edited.** Gate runs use a frozen copy (section 4).
- **A tool-sharing limit counts the whole tree.** Research agents that all search the web share one quota per session
  (about 200 searches in one case, which four parallel agents used up midway), so give each a budget and prefer
  fetching known pages.
- **Do not let an agent change what you use every day.** A probe that launched the agent tool interactively let its
  auto-updater replace the shared binary. Run probes in isolation, with auto-update off, and record versions before
  and after.

> What happened to me: a read-only reviewer detached the main checkout's branch although its brief said never to check
> out there, and it was not the first time. Later a builder did it from a plain folder that was not a worktree. The
> fix is a rule in the brief plus a check of the main checkout's branch after each agent.

## Checklist

- [ ] The task needs a subagent: parallel, a big read, or an independent check. A few calls stay in your own thread.
- [ ] The brief states the goal, what is ruled out, the files, the narrow scope, its worktree and its scratch folder.
- [ ] The brief ends with the footer: commit on exit status, no disguised code, stop what you started, no secrets, no
      spawning.
- [ ] The model is passed: the cheaper tier for work, the strongest for one verdict.
- [ ] A separate agent re-runs the gates on a frozen copy. The builder's word is not the check.
- [ ] Reviewers have distinct lenses and non-overlapping scopes; findings are checked, ranked, and given an action.
- [ ] The stop rule (High and out of scope) is written before round one.
- [ ] Load, memory and disk are checked before heavy work, and the number of agents fits the headroom.
- [ ] Every run has a budget, and strays are listed and stopped by process id after every report.
- [ ] Each agent has its own worktree and scratch folder, and the main checkout's branch is checked after each agent.

For turning a review finding into a check that keeps running, see [Writing your own gates](writing-gates.md). For the
rules an agent follows in every session, see [Instructing your coding agents](instructing-coding-agents.md).

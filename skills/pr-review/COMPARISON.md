# How pr-review compares to what's out there

> A pull-request review that runs in your own Claude Code session, reads beyond the diff, has independent agents try
> to disprove every serious finding, and drafts a report you post yourself, if you want to.

This page puts pr-review next to the review tools people already use: Claude Code's own review commands, Anthropic's
review plugins, open-source review skills and prompts, and hosted review apps. It separates two kinds of evidence:

- **Measured:** pr-review against Claude Code's built-in `/code-review` at `high`, judged blind on twelve pull
  requests. That is the only comparison here that was run, and its full figures are in the
  [README](README.md#how-it-measures-up).
- **Read, not measured:** everything said about the other tools comes from their own documentation or source files,
  read on 2026-12-03 unless a date says otherwise (links under [Sources](#sources)). Nothing here claims what a tool
  does beyond what those pages say. Tools change between releases: check the pages again before relying on a detail.

## Table of contents

- [Where each tool sits](#where-each-tool-sits)
- [Side by side](#side-by-side)
- [Measured: pr-review against the built-in /code-review](#measured-pr-review-against-the-built-in-code-review)
- [What pr-review shares with the others](#what-pr-review-shares-with-the-others)
- [Where pr-review differs, on purpose](#where-pr-review-differs-on-purpose)
- [Where pr-review is weaker](#where-pr-review-is-weaker)
- [The tools, one by one](#the-tools-one-by-one)
- [Which to use when](#which-to-use-when)
- [Sources](#sources)

## Where each tool sits

Two questions separate review tools more than any feature list: where the review runs, and what happens to its
findings.

```
                         findings come back to you                findings are posted on the pull request
                         (you decide what is posted)              (by the tool, on a flag or by default)
                       +----------------------------------------+------------------------------------------+
  in your Claude Code  | pr-review (drafts; posts nothing)       | /code-review --comment                   |
  session              | /code-review (report in the chat)       | Anthropic's code-review plugin --comment |
                       | Anthropic's code-review plugin          |                                          |
                       | Anthropic's pr-review-toolkit           |                                          |
                       | superpowers' requesting-code-review     |                                          |
                       +----------------------------------------+------------------------------------------+
  in the cloud,        | /code-review ultra                      | /code-review ultra --post                |
  started by you       |                                         |   (one plain comment from your account)  |
                       +----------------------------------------+------------------------------------------+
  an app or action     |                                         | Claude Code's managed Code Review        |
  on the repository    |                                         | claude-code-security-review (Action)     |
                       |                                         | CodeRabbit                               |
                       +----------------------------------------+------------------------------------------+
```

Figure 1 (read from each tool's docs). pr-review sits top left: it runs where you work, and its last step is a report.
Posting is a separate step your own session takes only after you say so, as a pending review that only you can see
until you submit it.

## Side by side

| Tool | Starts when | Checks its own findings before reporting | Reads project rules | Reads beyond the diff |
| --- | --- | --- | --- | --- |
| **pr-review** | You type `/pr-review`; never by itself | Yes: up to 3 independent refuter agents, 5 numbered claims each; a candidate is dropped as refuted only on a refuter's REFUTED with cited code the reviewer opened and checked | `AGENTS.md`, `CLAUDE.md` (nested ones too), `REVIEW.md`, and the rules files of Copilot, Gemini, CodeRabbit and Cursor, from the base branch | Yes: callers of changed signatures, removed symbols, sibling code, the history of a suspect hunk |
| `/code-review` (built in) | You type it | Not described for the local levels; at `low` it reports "the findings it's most confident in" | `CLAUDE.md`; it "doesn't read `REVIEW.md`" | Not described |
| `/code-review ultra` | You type it | "every reported finding is independently reproduced and verified" | Not described on its page | Not described (its limits: up to 500 changed files and 8,000 changed lines by default) |
| Managed Code Review | On pull requests, by itself (Team and Enterprise plans) | "A verification step checks findings against the code" | `REVIEW.md` from the base branch, "never from the pull request's own changes"; `CLAUDE.md` at the root and above each changed file | Reads "the diff and the surrounding code", without building or running it |
| Anthropic's code-review plugin | You type its command | Yes: each issue goes to a fresh subagent to validate; issues not validated are dropped | `CLAUDE.md` files that share a path with the changed files | One of its two bug scans is told not to flag what it "cannot validate without looking at context outside of the git diff" |
| Anthropic's pr-review-toolkit | You type `/review-pr [aspects]` | Its code reviewer reports only issues it scores at 80 or more out of 100 | Not described | Not described |
| claude-code-security-review | On pull requests (GitHub Action); `/security-review` locally | Yes: a false-positive filter per finding, dropping those below 8 out of 10 | Custom instructions files, as Action inputs | Security only, and only what the pull request newly adds |
| superpowers' requesting-code-review | Your agent dispatches its reviewer | Not a separate step; it lists what it "declined to judge" | The plan or spec it is given | The reviewer reads the code; it never moves `HEAD` |
| Qodo PR-Agent | Its `/review` command | An optional per-finding confidence filter, off by default | A ticket's requirements; its own config | "you only see changed code segments" |
| CodeRabbit | Every pull request except drafts (by default), again on each push | A separate verification agent before posting (vendor's description) | `AGENTS.md`, `CLAUDE.md` and other agent files, found by itself; path instructions | A clone explored by an agent, plus 40 or more linters and scanners in a sandbox |

The quotes are from each tool's own pages; "not described" means the pages read did not say, not that the tool lacks
it.

## Measured: pr-review against the built-in /code-review

Twelve pull requests, each with one decisive defect that a later fix confirmed: eight dev cases (five from the
author's own projects, three public) and four public held-out cases, kept out of every change to the skill until they
were first measured (later changes drew partly on them; the README has the history). Each reviewer ran twice per case
on Sonnet, headless, in a local copy of the repository with no remote. One Opus judge per case read the reports
shuffled and unlabelled, checked each finding in the code and ranked the reports.

```
                                  8 dev cases            4 held-out cases
                              pr-review  /code-review   pr-review  /code-review
                                         high                      high
  defects caught               13.5         9.5            8.0         8.0
  false findings                  6          10              1           7
  mean rank (1 = best of 4)    1.94        3.06           1.63        3.38
  cost per review, list price  $0.99       $0.46          $0.61       $0.23
  time per review, median      3.0 min (pr-review), 1.5 min (built-in)
```

Figure 2 (measured, 2026-12-09). The latest judged round; the README has every round, how far to trust the numbers,
and the one change made after it. In short: pr-review caught more on the dev cases and the same on the held-out
cases, with fewer false findings on both, at about two to three times the cost. The built-in ran at one level,
`high`; its other levels, `ultra` included, were not measured.

## What pr-review shares with the others

Most of pr-review's method is not new; it combines what the tools above each do, and several pieces were taken from
them after reading their docs and prompts:

| Idea | Where it is from | How pr-review does it |
| --- | --- | --- |
| Check each finding independently before reporting | Anthropic's code-review plugin, claude-code-security-review, `ultra` | Refuter agents that see only the numbered claims, their locations and the commit, never the reviewer's reasoning |
| Report only what the pull request introduces, with a list of what not to report | The code-review plugin, claude-code-security-review, PR-Agent | A scope rule and a do-not-report list; bugs in code the PR does not touch go in a separate "Pre-existing" section that never counts toward the verdict, like the managed review's pre-existing tier |
| Project rules from the base branch, never from the pull request's own changes | Managed Code Review | Every rules file is read from the base branch, so a pull request cannot change the rules it is reviewed by |
| Never move the reviewer's checkout | superpowers' requesting-code-review | Files are read with `git show <sha>:<path>` or in a temporary worktree, and a hook refuses the agents' git commands that would change your checkout |
| Rate severity as if the finding were true, then by how often its trigger happens | Kodus's severity rubric | One list of six severe end states; a severe one is at least IMPORTANT however rare, CRITICAL when the trigger is ordinary |
| Skip generated and vendored files and what CI already enforces | The `REVIEW.md` examples in Claude Code's docs, PR-Agent's ignore lists | The same, with lock and snapshot files still read by the dependency pass and the test-tampering check |
| Safe precedents in the security pass | claude-code-security-review | Framework escaping, client-side-only checks, UUIDs, environment variables and CLI flags keep it from raising non-issues |
| A draft that is not yet public | GitHub's pending reviews | Your session creates one pending review, pinned to the reviewed commit, visible only to you and deletable until you submit it |
| Thread state from GraphQL | GitHub's `reviewThreads` (`isResolved`, `isOutdated`) | Each existing thread's state is read, and each author's reply is checked in the code |

## Where pr-review differs, on purpose

- **It never posts by itself.** Every tool on the right of Figure 1 can post, on a flag or by default. pr-review ends
  at a report; posting is your session's job, on your own words after the report came back, and only as a pending
  review. A submitted review cannot be deleted; a pending one can.
- **Doubt lowers a finding's confidence; it does not remove the finding.** Anthropic's plugin says "If you are not
  certain an issue is real, do not flag it", the security review keeps findings "where you're >80% confident", and
  the toolkit's code reviewer keeps scores of 80 and above. pr-review drops a candidate only when cited code prevents
  its scenario for every value and path; otherwise a serious one stays, at least as a Low-confidence question. You
  read a few more questions in exchange for fewer silent misses.
- **It reads beyond the diff on purpose.** Callers of a changed signature, a symbol the pull request removed but
  something still uses, the sibling code a new function should match. The plugin's bug scan and PR-Agent are told to
  stay within the diff.
- **It keeps some security classes others exclude.** claude-code-security-review excludes rate limiting, denial of
  service, open redirects and regex denial of service; pr-review keeps them in scope when the change crosses a trust
  boundary, because a new public login with no brute-force protection is a real finding.
- **It writes down what happened to every candidate.** The report's "How it was checked" lists each candidate once
  with its one destination: a finding, a Low-confidence question, or "Not counted" with the reason (refuted, with the
  code; a duplicate; out of scope). Nothing is dropped without a line.
- **It adds no attribution.** Nothing it drafts carries a "generated by" footer or badge. (`ultra --post` ends its
  comment with a "Generated by Claude Code" note, per its page.)

## Where pr-review is weaker

- **Cost and time.** About two to three times the built-in `/code-review high` per review, and about twice the time
  (measured). It has no effort dial: a run is one full review, `--logic-only`, or `--quick` (no finder or refuters).
- **It runs only when you type it.** No review on every push, no check run, no gate in CI. The hosted apps and the
  managed review do that.
- **It learns nothing between runs.** No memory and no learnings file by design; CodeRabbit turns replies into stored
  learnings, and the managed review resolves its own earlier threads.
- **GitHub only, for pull requests.** It reads them with `gh`. The built-in `--comment` also posts to GitLab merge
  requests.
- **No catalogue of linters.** It runs read-only scanners (`gitleaks`, `osv-scanner`, `semgrep` and others) only if
  they are installed, and installs nothing; CodeRabbit runs more than 40 in a sandbox.
- **A smaller, younger test set.** Twelve pull requests, two runs each, one model as judge. The README says how far to
  trust that.

## The tools, one by one

### Claude Code's built-in `/code-review`

Built in, so nothing to install, and typed as `/code-review` or `/review`. Per its pages it reviews "the current
diff, or a PR number, branch, or path you pass, for correctness bugs", at an effort level from `low` to `max`: "At
`low`, the review reports the findings it's most confident in", and from `medium` to `max` it broadens coverage.
`--fix` applies the findings to your working tree; `--comment` posts them as inline comments on a GitHub pull request,
or as one note on a GitLab merge request; `--max-findings` replaces its usual limit (32 where it reports through the
findings tool). It follows `CLAUDE.md` and "doesn't read `REVIEW.md`". Its prompt is built into Claude Code and not
public. **Against pr-review:** faster and less than half the cost; it can fix and post; pr-review traces whole flows,
reads every rules file by folder, checks callers outside the diff, assesses review threads and the linked issue, and
only drafts.

### `/code-review ultra`

A cloud review started from your session, also `claude ultrareview` in a shell: "every reported finding is
independently reproduced and verified" by a "multi-agent fleet", in 5 to 15 minutes, "typically $5 to $25 in usage
credits", for up to 500 changed files and 8,000 changed lines by default. "Claude Code never posts unless you choose
to on that run"; `--post` posts one plain comment from your GitHub account, which "isn't a review or an approval" and
ends with a "Generated by Claude Code" note. **Against pr-review:** not measured here. It reproduces findings, which
pr-review does only on your go ("run it"), in a throwaway worktree.

### Claude Code's managed Code Review

A service for Team and Enterprise plans that reviews pull requests on GitHub in four stages, "Find / Verify / Rank /
Post". Findings are ranked Important, Nit or Pre-existing, each with a collapsed "Why this was flagged". A review
"doesn't approve or block"; it resolves its own earlier threads, and a later review "focuses on what changed since the
last review". It reads `REVIEW.md` from the base branch, and `CLAUDE.md` at the root and above each changed file.
**Against pr-review:** automatic and incremental, where pr-review is manual; pr-review took its base-branch rule and
its separate pre-existing tier.

### Anthropic's code-review plugin

A `/code-review` command in Anthropic's official plugin directory. Its current command checks whether the pull request
needs a review at all (closed, draft, trivial, already reviewed), gathers the `CLAUDE.md` files that share a path with
the changed files, then runs four reviewers in parallel: two check the change against `CLAUDE.md` on Sonnet, and two
hunt for bugs on Opus. Each issue then goes to a fresh subagent to validate, and issues that are not validated are
dropped. It prints a summary, or posts inline comments with `--comment`. Its README still describes an older design
that scored each issue from 0 to 100 and kept those of 80 and above. **Against pr-review:** the closest design;
pr-review's refuters are the same idea, with the difference that an unproven serious finding stays as a question.

### Anthropic's pr-review-toolkit

Six specialist agents (code comments, tests, silent failures, type design, general code review, simplification),
chosen by what changed, through `/review-pr [aspects]`. Its code reviewer is told "Only report issues with confidence
≥ 80". **Against pr-review:** narrower reviewers you pick by aspect; pr-review covers the same ground in its passes
(tests, production failures, smells) but in one run with one report.

### claude-code-security-review

A GitHub Action and the text behind `/security-review`: "focus ONLY on security implications newly added by this
PR". A sub-task finds candidates, then a sub-task per finding filters false positives, and findings scored below 8 out
of 10 are dropped. It lists hard exclusions (denial of service, rate limiting, regex denial of service, and others)
and precedents ("Environment variables and CLI flags are trusted values", "UUIDs can be assumed to be unguessable").
**Against pr-review:** deeper on security alone; pr-review's security pass is one of several and keeps some of those
excluded classes in scope. Run `/security-review` when security is the whole question.

### superpowers' requesting-code-review

A skill in the superpowers collection that dispatches a reviewer subagent with the plan or spec. Its reviewer treats
"a reasonable person's expectation" as a requirement, lists what it "declined to judge", never moves `HEAD` (a separate
worktree for another revision), does not start subagents of its own, and ends with "Ready to merge? [Yes | No | With
fixes]". **Against pr-review:** lighter and plan-aware; pr-review took its read-only checkout rule, and adds the
finder and refuters, the rules files and the posting step.

### wshobson/agents: multi-reviewer patterns

A skill of rules for merging several reviewers' findings: the same issue at the same `file:line` becomes one finding
credited to all; conflicting severities take the higher; plus calibration rules such as "Security vulnerabilities
exploitable by external users: always Critical or High". **Against pr-review:** a pattern for building reviewers
rather than a reviewer; pr-review's merged candidate list follows the same idea.

### Qodo PR-Agent

An open-source reviewer; its `/review` command drops findings below an optional confidence "before publishing". Its
review prompt is precision-first: "only on issues introduced by this PR", 0 to 6 key issues, "An empty list is
acceptable". It adds checks that call no model (sensitive paths such as workflows, lockfiles and migrations;
destructive SQL; removed signatures) and a merge recommendation that the model "can only make ... more cautious". It
also checks a linked ticket's requirements. **Against pr-review:** a fixed cap and checks without a model, where
pr-review reads beyond the diff and refutes; pr-review shares its "only what the PR introduces" rule.

### CodeRabbit

A hosted app. Each review is a summary added to the pull request's description, a walkthrough comment and inline
comments; it re-runs on each push, incrementally. It finds `AGENTS.md`, `CLAUDE.md` and other agent files by itself,
turns feedback into stored "learnings", runs a catalogue of more than 40 linters and scanners in a sandbox, and per
its docs has a separate verification agent check findings before posting. It can also push fixes as commits or
stacked pull requests. **Against pr-review:** always on and broader in tooling; pr-review reads CodeRabbit's
`.coderabbit.yaml` review instructions as a rules file, and never posts or pushes.

## Which to use when

```
  Is there code yet?
    no  --> review the plan instead (crossfire, beside this skill)
    yes --> Is security the whole question?
              yes --> /security-review
              no  --> Do you want every pull request reviewed without asking?
                        yes --> a hosted reviewer or the managed Code Review
                        no  --> Do you want a quick pass, or something fixed for you?
                                  yes --> /code-review at low or medium (--fix to apply)
                                  no  --> /pr-review: a deep read with proof, drafted for you to post
```

Figure 3 (a suggestion, not a measurement). [crossfire](../crossfire/README.md) reviews a plan or design before the
code exists. The tools also combine: a hosted reviewer on every push, and pr-review on the
pull requests that carry the most risk (data, permissions, migrations), before you approve.

## Sources

Read on 2026-12-03 unless marked.

- Claude Code docs: [commands](https://code.claude.com/docs/en/commands),
  [local code review](https://code.claude.com/docs/en/code-review-local),
  [ultrareview](https://code.claude.com/docs/en/ultrareview),
  [managed Code Review](https://code.claude.com/docs/en/code-review),
  [its pull requests page](https://code.claude.com/docs/en/code-review-pull-requests) and
  [customizing it with REVIEW.md](https://code.claude.com/docs/en/code-review-customize).
- Anthropic's plugins, in
  [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official/tree/main/plugins):
  `plugins/code-review/commands/code-review.md` (last changed 2026-10-26) and that plugin's `README.md`;
  `plugins/pr-review-toolkit/`.
- [claude-code-security-review](https://github.com/anthropics/claude-code-security-review): `claudecode/prompts.py`,
  `.claude/commands/security-review.md`, `action.yml`.
- [superpowers](https://github.com/obra/superpowers): `skills/requesting-code-review/code-reviewer.md` (last changed
  2026-10-10).
- [wshobson/agents](https://github.com/wshobson/agents): `plugins/agent-teams/skills/multi-reviewer-patterns/SKILL.md`.
- [Kodus](https://github.com/kodustech/kodus-ai): `evals/severity/prompts.js`, its severity rubric.
- [Qodo PR-Agent](https://github.com/qodo-ai/pr-agent): `pr_agent/settings/pr_reviewer_prompts.toml`,
  `pr_agent/settings/configuration.toml`, `docs/docs/commands/review.md`.
- [CodeRabbit's documentation](https://docs.coderabbit.ai/): reviews, walkthroughs, configuration, learnings, tools.
- GitHub: [pull request reviews (REST)](https://docs.github.com/en/rest/pulls/reviews); the GraphQL
  `reviewThreads` fields, read from the schema.
- pr-review's own figures: the [README](README.md#how-it-measures-up), measured 2026-12-09.

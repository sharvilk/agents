# pr-review: a deep review of a pull request

**Category: Engineering.**

`pr-review` reads a pull request the way a careful colleague would before approving it. It fetches the diff, the
linked issue, the CI results and the existing review threads with `gh`, reads the project's own rules from the base
branch, traces every changed flow from its entry point to storage and back, checks the real data and authorization
models instead of the PR's types, and looks outside the diff for broken callers and removed symbols. Before it
reports a serious finding it tries to disprove it. It ends in a severity-ranked report in which every finding has
proof (the execution path, with file:line), a confidence, and a drafted comment. It runs in its own fresh agent on
Sonnet, which sees none of your conversation, and you wait for its report. It never posts anything: you read the
report, and your session posts only after you say so, as a pending review that only you can see until you submit it.
It never runs the pull request's code unless you say so.

It also reviews a branch of yours before a pull request exists, and re-reviews a PR after the author pushes again.

It works in any repository and stack. Rules that are specific to a project come from that project's own files
(`AGENTS.md`, `CLAUDE.md` and the review files other tools read), not from the skill.

## Table of contents

- [When to use it](#when-to-use-it)
- [How it measures up](#how-it-measures-up)
- [Architecture](#architecture)
- [How a run works](#how-a-run-works)
- [What each pass checks](#what-each-pass-checks)
- [What it reads, stores and posts](#what-it-reads-stores-and-posts)
- [Install](#install)
- [Usage and modes](#usage-and-modes)
- [A worked example](#a-worked-example)
- [How a project adds its own rules](#how-a-project-adds-its-own-rules)
- [Requirements](#requirements)
- [What the user sees when it stops](#what-the-user-sees-when-it-stops)
- [Honest limits](#honest-limits)
- [Not yet](#not-yet)
- [Why it is called pr-review](#why-it-is-called-pr-review)
- [Files](#files)

## When to use it

Type `/pr-review 1234` (or a pull request URL) when a pull request exists and you want to know whether it is safe to
merge. Type `/pr-review 1234 re-review` after new commits land, and `/pr-review <branch>` on your own work before you
open a PR. It is manual only (`disable-model-invocation: true` in `SKILL.md`): it starts only when you type the
command, never by itself. Asking in words ("review this PR") does not start it: Claude does not see the skill, and may
answer with its own review or the built-in `/code-review`. A review costs more than a quick look, so starting one is
always your choice.

How it differs from what is already around:

| Tool | What it is for | Against `pr-review` |
| --- | --- | --- |
| `/code-review` (alias `/review`) | Built into Claude Code. Per Claude Code's [commands page](https://code.claude.com/docs/en/commands): "Review the current diff, or a PR number, branch, or path you pass, for correctness bugs", as `/code-review [low\|medium\|high\|xhigh\|max\|ultra] [--fix] [--comment] [--max-findings n\|all\|default]`. Per its [local-review page](https://code.claude.com/docs/en/code-review-local): at `low` it reports the findings it is most confident in, and from `medium` to `max` it broadens coverage; `--fix` applies the findings to your working tree; `--comment` posts them on the pull request as inline comments; `--max-findings` replaces its usual limit (32 where it reports through the findings tool). Per the [ultrareview page](https://code.claude.com/docs/en/ultrareview): `ultra` is a cloud, multi-agent review in which every reported finding is independently reproduced and verified. It follows `CLAUDE.md` and "doesn't read `REVIEW.md`". | `pr-review` traces whole flows, applies a project's written rules by folder (including `REVIEW.md` and the other tools' files), checks callers and removed symbols repo-wide, assesses the linked issue and the existing review threads, and drafts but never posts or edits code on its own. It has no effort dial; a run is one full review, `--logic-only` or `--quick`. Nothing here claims what `/code-review` does inside beyond those pages. A typed `/code-review` or `/review` runs the built-in. |
| `/security-review` | Built in. Per the commands page: "Analyze the changes on your current branch for security vulnerabilities". | `pr-review` has a security pass, but only as one of several; run `/security-review` when security is the whole question. |
| `/simplify` | Built in. Per the commands page: reviews "the changed code for cleanup opportunities and apply the fixes", and "doesn't look for correctness bugs". | Different job: cleanup that is applied. `pr-review`'s smells sweep only reports, and ranks correctness above it. |
| `crossfire` ([README](../crossfire/README.md)) | Reviews a plan, design doc, pull request or open decision before it is built, with a panel of independent reviewers and a verifier, and runs only when you type `/crossfire`. | Use `crossfire` while a design can still change. Use `pr-review` once the code exists and you want a line-level read with a drafted comment for each finding. Both run only when typed, and the two do not replace each other. |

The comparison with the built-in commands was read on 2026-12-03, from the Claude Code pages linked above. Check
those pages again before relying on it: commands change between releases. A wider comparison, with `/code-review
ultra`, Claude Code's managed Code Review, Anthropic's review plugins, open-source review skills and prompts and
hosted review apps, what pr-review took from each and where it is weaker, is in [COMPARISON.md](COMPARISON.md).

## How it measures up

pr-review was measured blind against Claude Code's built-in `/code-review`, round after round, with the skill
changed between rounds for what each one showed. Every figure here is measured unless it says derived.

```
  12 pull requests, each with one decisive defect that a later fix confirmed
     8 "dev" cases: 5 from the author's own projects, 3 public (OpenBao, Zod, Celery)
     4 held-out public cases, kept out of every change up to round 9 (Gitea, scikit-learn, Strapi, DataFusion)
        |
        v
  one local repository per case: main = the base, a branch = the head under review,
  no later fix commits, no remote, no network, nothing posted
        |
        +--> pr-review                     2 runs per case, headless, Sonnet
        +--> /code-review high (built-in)  2 runs per case, Sonnet
        +--> the review skill pr-review was generalized from (the author's own, not published), 2 runs per case
        |
        v
  one Opus judge per case (round 6: four judges, two cases each), the reports shuffled and unlabelled:
    caught  = the report names the decisive defect (1), or part of it (0.5)
    false   = a finding the judge checked in the code and found wrong
    rank    = the reports ordered best to worst (1 = best), re-numbered among pr-review's and the built-in's four
```

### The latest judged round (2026-12-09)

| | pr-review | `/code-review high` |
| --- | --- | --- |
| **8 dev cases, 16 runs each:** caught | **13.5** | 9.5 |
| false findings | **6** | 10 |
| mean rank (1 = best) | **1.94** | 3.06 |
| pairs of reports where pr-review ranked above / below | **25 / 7** | |
| **4 held-out cases, 8 runs each:** caught | 8.0 | 8.0 |
| false findings | **1** | 7 |
| mean rank | **1.63** | 3.38 |
| pairs where pr-review ranked above / below | **15 / 1** | |
| **Cost per review**, weighted tokens (dev / held-out) | 573k / 355k | 275k / 134k |
| at list price (dev / held-out) | $0.99 / $0.61 | $0.46 / $0.23 |
| **Time per review**, median (range) | 3.0 min (2.3 to 6.2) | 1.5 min (0.8 to 3.5) |

A pr-review report ranked first among these four in six of the eight dev cases and in all four held-out ones. It ranked
last in one case, a chord that waits for a nested group, where no report of any reviewer caught the defect. Two defects
only pr-review caught: a cycle walk that never ends on factory-built schemas, and a mark kept only in memory that a
reload loses. It costs 2.08 times the built-in on the dev cases and 2.65 times on the held-out ones (derived). Weighted
tokens count input 1, cache writes 1.25, cache reads 0.1 and output 5, the usual price ratios, and are read from each
run's session totals, so pr-review's count covers the reviewer, its finder and its refuters.

**The version published here** changed one thing after that round: the candidates' ids and the refuters' claim
numbers appear only in "How it was checked", and the rest of the report names each candidate by what it is and where,
since a reader cannot look an id up. It was measured on seven of the eight dev cases before the run was stopped to save
tokens (the Celery case and the held-out four were not run, and neither were the cost and time). No report put an id
outside "How it was checked", where the round before put 119 in 13 reports on the same cases. It caught 12.5 against
that round's 13.5, with 4 false findings against 6; the built-in's same reports caught 9.5, with 8 false findings. On
seven cases a difference of one catch is within the judges' noise.

Against the review skill it was generalized from, judged beside the others from round 7 on and on all twelve cases
from round 9:

| Judging, all twelve cases | pr-review: caught, false | Earlier skill: caught, false | Pairs where pr-review ranked above / below |
| --- | --- | --- | --- |
| round 9 | 18.0, 9 | 14.0, 10 | 31 / 17 |
| round 10 | 18.5, 10 | 14.0, 11 | 38 / 10 |
| round 11 | 19.0, 8 | 14.0, 13 | 35 / 13 |
| round 12 | 20.5, 10 | 13.0, 7 | 38 / 10 |
| round 13 | 20.5, 6 | 14.0, 10 | 44 / 4 |
| round 14, new reports from both | 21.5, 7 | 16.0, 8 | 41 / 7 |

pr-review caught more in every judging and ranked above the earlier skill far more often than below it. It had fewer
false findings in five judgings and more in round 12. The earlier skill's own counts moved by up to 5 false findings
between judgings of the same reports, so a gap of a few is within the noise. In round 14 pr-review cost 2.33 times the
earlier skill on the dev cases and 1.91 times on the held-out ones by weighted tokens, 1.82 and 1.46 times at list price
(derived; the earlier skill keeps its cache for an hour, which costs more per token written).

### Round by round, on the eight dev cases

| Round | Changed before it | pr-review: caught, false, mean rank | Built-in: caught, false, mean rank | Cost against the built-in |
| --- | --- | --- | --- | --- |
| 6 | the cost rebuild: lean finder and refuter agents | 8.0, 4, 2.81 | 9.5, 8, 2.19 | 1.38 times |
| 7 | the reviewer writes its own list before the finder starts | 7.5, 1, 2.56 | 9.5, 10, 2.44 | 1.37 times |
| 8 | one severity floor; new finder checks | 12.5, 8, 2.25 | 10.0, 10, 2.75 | 1.51 times |
| 9 | the git guard; table rows that assert | 10.0, 6, 2.44 | 9.5, 8, 2.56 | 1.54 times |
| 10 | round 8's row rule back | 10.5, 5, 2.25 | 10.0, 7, 2.75 | 1.71 times |
| 11 | manual start only; the finder check | 11.0, 6, 1.81 | 9.5, 10, 3.19 | 1.69 times |
| 12 | the diff read from a file; the rules listed first | 12.5, 4, 2.00 | 9.5, 10, 3.00 | 2.13 times |
| 13 | line numbers from the file at the head; one check before a question | 12.5, 5, 1.56 | 9.5, 10, 3.44 | 2.10 times |
| 14 | one ledger entry per line; every cited line checked at the head (new built-in reports) | 13.5, 6, 1.94 | 9.5, 10, 3.06 | 2.08 times |

Round 14's cost is against the built-in's new runs (275k weighted tokens per review on the dev cases, read from the
sessions' totals); rounds 6 to 13 are against its older runs (258k), so the ratios are close in method but not in
sample. Round 6's catch is derived from its counts of caught and partial (6 and 4 for pr-review, 8 and 3 for the
built-in). Rounds 1 to 5 compared one run of each reviewer on four or five pull requests at a time; over them the skill
went from behind the built-in to about level, once its finder and refuters became agents of their own.

### On the four held-out cases, measured six times

| Measured with | pr-review: caught, false, mean rank | Built-in: caught, false, mean rank | Cost against the built-in |
| --- | --- | --- | --- |
| round 9's version | 8.0, 3, 2.13 | 8.0, 6, 2.88 | 2.33 times |
| round 10 | 8.0, 5, 2.13 | 8.0, 7, 2.88 | 2.17 times |
| round 11 | 8.0, 2, 1.88 | 8.0, 8, 3.12 | 2.25 times |
| round 12 | 8.0, 6, 2.25 | 7.5, 7, 2.75 | 2.53 times |
| round 13 | 8.0, 1, 2.13 | 8.0, 6, 2.88 | 2.55 times |
| round 14, new built-in reports | 8.0, 1, 1.63 | 8.0, 7, 3.38 | 2.65 times |

The held-out pull requests: [Gitea 37869](https://github.com/go-gitea/gitea/pull/37869) (a bulk runner action whose
empty selection acts on every runner), [scikit-learn 29641](https://github.com/scikit-learn/scikit-learn/pull/29641)
(binning that crashes on a feature with no usable values), [Strapi 24068](https://github.com/strapi/strapi/pull/24068)
(a home-page widget filter that stops checking roles) and [DataFusion
20854](https://github.com/apache/datafusion/pull/20854) (a pruned projection that drops struct leaves a filter still
needs). The public dev cases: [OpenBao 3178](https://github.com/openbao/openbao/pull/3178) (a delete that leaves the
stored entry), [Zod 6387](https://github.com/colinhacks/zod/pull/6387) (a cycle walk that never ends on factory-built
schemas) and [Celery 11072](https://github.com/celery/celery/pull/11072) (a chord that waits for a result a nested
group never stores).

### How far to trust these numbers

- **Judge noise.** The built-in's reports were the same files from round 6 to round 13, and the earlier skill's from
  round 7 to round 13, judged again each time, so their movement over those rounds is the judges' noise: for the
  built-in about 0.5 in catch and one to three false findings, for the earlier skill up to 1.0 in catch and 5 false
  findings. A difference of that size means nothing. In round 14 both ran again, so their figures there move with their
  own runs as well; the built-in's new reports scored the same catch and false findings on the dev cases as its old
  ones.
- **Small samples.** Two runs per reviewer per case, Sonnet for every reviewer, and a model as the judge. The judge
  checks each finding in the code, and can still be wrong.
- **Dev cases are not neutral.** The skill's changes were drawn from the eight dev cases, and from round 10 on also from
  what the held-out cases showed, so the held-out four are a fairer test, not a clean one. In the latest round every
  reviewer caught every defect there, so they separated the reviewers only on false findings and rank.
- **One setting of the built-in.** It ran as `/code-review high`, with the reviewed repository's path in its
  arguments. Its other levels, including the cloud `ultra` review, were not measured, and its prompt is not public, so
  this is what it did, not what it is designed to do.
- **Some defects nobody found.** In the latest round no report of any of the three reviewers caught the chord that
  waits for a nested group. pr-review alone caught the cycle walk over factory-built schemas, in one run fully and in
  the other in part, and rated it lower than a crash on every parse deserves.

## Architecture

pr-review is one folder: a skill, three agent definitions, three hooks and the reference files the skill loads. There
is no server, index, cache or memory; nothing runs between reviews.

```
  WHAT YOU INSTALL                                      WHAT RUNS WHEN YOU TYPE  /pr-review 1234
  ------------------------------------------------      ----------------------------------------------------------
  SKILL.md        the core: rules that never      --->  your session starts the skill in a FRESH agent
                  bend, the steps, severity;            (context: fork); it gets only what you typed
                  attaches 5 core references                      |
  references/     one file per pass or step;                      v
                  the rest load when the diff       +---- pr-review, the reviewer (Sonnet) --------------------+
                  needs them                        | reads the PR with gh, files with git show <sha>:<path>;  |
  agents/                                           | never moves your checkout                                |
    pr-review.md           the reviewer     ------> | writes own.txt and merged.txt in a temporary folder      |
    pr-review-finder.md    recall only      ------> |   starts  pr-review-finder   1, or 1 per layer (max 3)   |
    pr-review-refuter.md   tries to disprove -----> |   starts  pr-review-refuter  max 3, 5 claims each        |
  hooks/                                            | the finder never sees own.txt, a refuter never sees the  |
    git-guard.py     refuses git and gh     ------> | reasoning; git and gh commands pass the guard first      |
                     commands that would            +----------------------------------------------------------+
                     change your checkout                         |
    agent-names.py   plugin only: keeps the                       v
                     plugin's own finder and        the report, and a payload file for a pending review
                     refuters                       (temporary folder)
    finder-check.py  sends back, once, a review                   |
                     that never started a finder                  v
    hooks.json       wires the three (plugin form)  your session: nothing is posted until you say "post them"
```

Figure 1 (from the files in this folder). In a copied install the git guard and the finder check are wired by the
agent files' own frontmatter; in the plugin, by `hooks/hooks.json`, because Claude Code ignores hooks in a plugin's
agent files ([hooks/README.md](hooks/README.md)).

Every candidate defect follows one path, and the report accounts for each one:

```
  the reviewer reads all of pr.diff
        |
        v
  own.txt ------- its own candidates, one line each, unfiltered; they grow through the codebase checks,
        |         and the list is frozen when the finder starts
        v
  the finder ---- its own list, made without seeing own.txt
        |
        v
  merged.txt ---- each line marked own, both, finder-only or later; the reviewer traces every line
        |
        v
  numbered claims: every candidate at IMPORTANT or above, and every one the reviewer would drop as refuted
        |
        v
  the refuters -- CONFIRMED, CONFIRMED WITH CORRECTIONS or REFUTED, each with the code it cites;
        |         the reviewer opens that code before it accepts a REFUTED
        v
  one destination per merged.txt line, listed in the report's "How it was checked":
     a finding row | a Low-confidence question | Not counted: refuted (with the code), a duplicate, out of scope
     | Pre-existing (never counts toward the verdict) | below the mode (--logic-only only)
```

Figure 2 (from `references/verify.md`, `references/report.md` and the reviewer's agent file).

Why it is built this way:

| Piece | Why |
| --- | --- |
| A fresh agent | A review that carries your conversation can be steered by it. The reviewer loads no user or project `CLAUDE.md` at startup: an instruction there to save tokens or not to start agents made the review skip its finder and refuters. |
| Its own list before the finder | In measured runs where the finder went first, the reviewer mostly re-checked the finder's list and added few candidates of its own, so the two readers were in practice one. The order should cost no wall time: the finder runs in the foreground, so the reviewer waits for it either way. |
| Refuters that see only the claims | The agent that wrote a finding tends to argue itself out of it. A refuter gets the claim, its location and the commit, and has to cite code to refute it. |
| Hooks as well as instructions | An instruction can be missed; a hook runs before every git and gh command the agents make. A review that moved your checkout would change your work. |
| Draft only, then a pending review | A pending review is visible only to you and can be deleted; a submitted one cannot. |
| A core under 16,000 characters | After a compaction Claude Code keeps only the start of an invoked skill, so the rules that matter most come first (below). |

## How a run works

```
  /pr-review 1234             /pr-review 1234 re-review     /pr-review <branch>
         |                           |                              |
         +---------------------------+------------------------------+
                                     v
  1 identify the target ---- PR number / URL / branch; or a re-review; or a branch with no PR
                                     |
                                     v
  2 gather, read-only ------ gh pr view / checks; the diff saved to pr.diff and Read in parts, to its end;
                             record the reviewed head SHA;
                             never touch your checkout (git show <sha>:<path>, or a temp worktree)
                                     |
                                     v
  3 project rules ---------- from the BASE branch, by folder, every review: list its rules files, then read
                             each of AGENTS.md, CLAUDE.md, REVIEW.md, other tools' files on its own;
                             the "## Pull request review" section; "Rules applied"
                                     |
                                     v
  4 context ---------------- linked issue, why CI failed, size of the PR, history of suspect hunks
                                     |
                                     v
  5 sort files, trace every flow, load the passes the diff touches
        data - api - security - ci - llm - tests - dependencies - production
                                     |
                                     v
  6 your own candidates first: after reading all of pr.diff, a raw list, one line each, unfiltered, written to
    own.txt in a temporary folder the reviewer makes; no finder yet, so its list cannot steer your passes
                                     |
                                     v
  7 codebase checks: callers, removed symbols, imports that must exist, siblings, duplicate helpers;
    cross-cutting: totals, caches, every entity type, concurrency, a failure halfway (own.txt grows)
                                     |
                                     v
  8 then the finder: a lean FINDER agent (read-only, recall only) started with own.txt written; its list is
    merged with own.txt into merged.txt (own, both, finder-only, later), then the reviewer traces the new ones;
    none is dropped silently
                                     |
                                     v
  9 smells sweep (capped), review threads (state via GraphQL)
                                     |
                                     v
 10 optional read-only scanners: gitleaks, osv-scanner, zizmor, actionlint, semgrep, ast-grep, ...
                                     |
                                     v
 11 verify: at most 3 lean REFUTER agents, up to 5 numbered claims each, grouped by code area; each claim
    returns CONFIRMED, CONFIRMED WITH CORRECTIONS or REFUTED with code; calibrate severity, drop what is out
    of scope
                                     |
                                     v
 12 report: draft only, a payload file for a pending review, and a "For your session" block
    (reviewed head SHA, payload path, two follow-ups)  <---- the fresh agent stops here
                                     |
              in YOUR session, on your own go only:
              "post them"                                "run it"
                                     v                          v
 13 follow references/posting.md: ONE pending     follow references/tools.md: throwaway worktree at
    review, pinned to the reviewed head SHA;      the reviewed SHA, narrowest command, removed
    you submit it                                 afterwards
```

The numbers are this diagram's own; `SKILL.md` has 14 steps, and the finder is its step 9.

The whole run happens in a fresh agent on Sonnet (`context: fork` in the skill's frontmatter), so it does not carry
your conversation through every turn and cannot be steered by it; what it gets is the arguments (what you typed after
`/pr-review`). It cannot ask you anything: where it would ask, the report says what it found and what it needs,
and it stops. A `focus` in the arguments steers its attention and is never a go to post or run anything.

Large pull requests take a side path at step 5: the reviewer's own pass covers what it can trace and names the layers
it did not, then one read-only finder per layer, then one reconciliation pass over the whole diff, because a symbol
removed in one layer and used in another is invisible to each layer alone (`references/agents.md`, "Large PRs"). The
verdict says which layers were and were
not read.

The core file, `SKILL.md`, is kept under 16,000 characters, with the rules that must not be lost first (draft only,
never disturb the checkout, never run the PR's code without a go, report only what the PR introduces, proof for every
finding), then the steps, the severity and confidence definitions and the traps. After a compaction, Claude Code
re-injects an invoked skill's body "capped at 5,000 tokens per skill", and "truncation keeps the start of the file"
([what survives compaction](https://code.claude.com/docs/en/context-window#what-survives-compaction), read on
2026-12-02), so the core has to fit and lead with what matters. Five references every review needs (`trace.md`,
`codebase.md`, `agents.md`, `verify.md`, `report.md`) are attached to the review's prompt when the skill loads, by
`@${CLAUDE_SKILL_DIR}/references/...` lines at the end of `SKILL.md`: a forked review that was left to read them
itself often skipped some, and then skipped the steps they hold. An `@` attachment runs no command, so no permission
check can abort the review (a `!` command injection was tried and aborted the whole review on a permission check). The
other checklists in `references/` load only when the diff needs them.

### The steps that keep the report precise

- **Your own candidates first, then the finder's.** After one read of the diff, every suspicious thing is written
  down, one line each, unfiltered, in `own.txt` in the reviewer's temporary folder, and the list grows through the
  codebase and cross-cutting checks. Only then is the finder started; `own.txt` is then frozen, and the finder's
  whole list and later finds join it in a marked list (`merged.txt`: own, both, finder-only, later) before anything is
  judged. The
  order is deliberate: in measured runs the reviewer started the finder first, got its list back before it had read
  the code closely, mostly re-checked that list and added few candidates of its own, so the two readers were in
  practice one. Wall time does not change, because the finder runs in the foreground and the reviewer waited for it
  anyway. Each candidate ends in the report as a finding, a Low-confidence question, or a "Not counted" entry (the
  refuter's code, a merged duplicate, or an out-of-scope candidate named with its reason); none is silently dropped.
  The report's ledger, in "How it was checked", lists every line of the merged list by its id with that one
  destination, once (a line the reviewer and the finder both listed is one entry); a note or "not traced" is not a
  destination, and a line with none becomes a row. The ids and the refuters' claim numbers appear only in "How it was
  checked": the rest of the report names each candidate by what it is and where, since a reader cannot look an id up,
  and a ledger line that is not a row carries, in parentheses, the same short name as its "Not counted" entry, or what
  it is for a line below the mode or a pre-existing bug.
- **Independent finder and refuters.** The agent that writes a review tends to argue itself out of what it found, so
  two jobs go to lean read-only agents (the two files in the skill's `agents/` folder: read-only tools, Sonnet, no
  user or project CLAUDE.md loaded at startup, so each starts small) that never post, push, install, run the PR's code
  or change a checkout. One finder (one per layer on a large PR, at most 3), started after the reviewer's own pass and
  never shown its candidates, lists every candidate, with no filtering. Every candidate whose end state is IMPORTANT
  or above, or severe (`references/verify.md`), and every candidate the
  reviewer would drop as refuted, goes to a refuter agent, at most 3 per review and at most 5 numbered claims each,
  grouped by code area; a refuter gets only the claims, their locations and the commit, never the reasoning. It
  returns CONFIRMED, CONFIRMED WITH CORRECTIONS or REFUTED with cited code. The main agent drops a candidate only on a
  REFUTED whose code it checked, adopts corrections, and does not go below the refuter's severity without saying why.
  A candidate that was not checked independently (more than 15 claims or an agent that failed; with no agents, a
  serious one) stays a finding or a Low-confidence question and is never "Not counted"; the report says which. How to
  start the agents is in `references/agents.md`; their instructions live in the two agent files, in one place.
- **No silent drops.** A candidate leaves the report only as a duplicate, as out of scope, or with cited code that
  prevents its scenario for every value and path. Likelihood, size, "by design" or "documented" (even with a cited
  document), "a reply is small" or "rare" never drop one: it stays at least as a MINOR row, or as a Low-confidence
  question.
- **Quick run.** `--quick` in the arguments (or a saved diff, or no Agent tool) skips the finder and the refuters;
  then nothing serious is dropped, only the reviewer's own citation can set a smaller candidate aside, and the
  verdict is never APPROVE or READY FOR A PR while a serious candidate is open.
- **Refutation.** The refuters (the main agent only in a run with no agents) try to disprove a claim with
  the strongest counter-argument: an upstream guard, a test, a schema constraint, a caller that never passes
  that value. A refutation that rests on an invariant ("unique", "write-once") must cite the code that enforces it on
  every path that changes the state, including delete and reuse of an id; if one path breaks it, the finding stands.
  A doc, spec or threat-model line is not a refutation: if it promises the broken property, it is a second witness.
  A candidate is dropped only by citing code that prevents its scenario for every value of what varies (every error
  code, input, state, platform); a category ("it is a cleanup path", "it is rare", "one error is handled") does not
  refute it, and a refutation that covers one case does not refute the class. A scenario whose
  preconditions exclude each other goes to a refuter. The finding stands, is downgraded, or is dropped on a refuter's
  REFUTED. The report counts
  how many were dropped, cites the code that refuted each, and says what would make each true. A finding states the
  outcome on the path the PR adds plainly; doubt goes into the confidence, not into a weaker description.
- **Scope.** What the PR introduces or makes worse: a defect on a line it adds, rewrites, reformats or moves (even if
  the same defect was there before), a path it newly makes reachable, more frequent or relied on, and any risk its own
  docs or notes admit and ship unfixed, when its own change creates, widens or touches them. "Pre-existing" and
  "documented" are not exemptions for code the PR touches; a note is not a fix. Code the PR adds is never
  pre-existing, even when it copies a pattern found elsewhere: the copy is a new instance. A limit the PR only writes
  down, in code it does not change, goes in "Pre-existing". Anything CI already enforces on this PR, code an ignore
  comment silences with a stated reason, generated and vendored files, and nits outside the smells sweep are not
  reported. Lock and snapshot files are skipped by the logic passes but read by the dependency pass and the
  test-tampering check. Real bugs in code the PR does not touch or newly depend on go in a separate "Pre-existing"
  section that never counts toward the verdict.
- **No volume target.** Zero findings is a valid result. Every real BLOCKER and CRITICAL is reported; detail blocks
  stop at 10 IMPORTANT findings (the rest are table rows); the smells sweep stops at 10 items.
- **Severity by trigger frequency, with a floor.** A finding is rated as if true, then adjusted by how often its
  trigger happens and who is affected. There is one list of six severe end states, in `references/verify.md`, and
  every other file points to it: data lost,
  corrupted or shown to someone who should not see it; a security or permission breach, including an action that runs
  with more permission than the person chose; an outage, a hang, or a crash that stops a service, a worker, a job or a
  run; a resource or process leaked or orphaned beyond the run that took it; work silently not done; a promise callers
  rely on that does not hold, or a recorded product rule the change reverses (an only-inaccurate comment or a coding
  convention is not severe). A severe end state is at least IMPORTANT however rare the trigger, CRITICAL when the
  trigger is ordinary, and IMPORTANT until traced; the end state is the worse of the finder's line and the reviewer's
  trace; "intended", "by design" and "documented" never lower a tier (an intended one keeps its tier, worded as a
  question to the author); rarity never lowers the tier below that floor. The reviewer keeps the finder's scenario
  and adds its own beside it. A latent "if a caller ever..." problem with no current path is capped at MINOR, but
  latent is a result of tracing, with the callers searched named; a line nobody traced is untraced, and with a severe
  end state it is an IMPORTANT question. An open data-loss or security finding with a current path, even at Low
  confidence, keeps the verdict at NEEDS DISCUSSION or below.
- **Not counted.** The verdict lists the candidates that left by refutation (with the refuting code), duplicates
  merged and out-of-scope candidates (named with their reason), which files were skipped and which parts were not
  traced. It has a ceiling: a candidate whose end state is severe is listed there only with cited refuting code;
  otherwise it stays a finding, at least a Low or Med confidence question. What was not
  reviewed raises the merge risk. An APPROVE needs every guard the PR's safety rests on traced, including what the
  guard cannot see; otherwise the verdict is NEEDS DISCUSSION. A guard outside the repository (a third-party action
  behind a tag, a remote service) is named in Not counted with its blast radius instead, and does not block APPROVE by
  itself when that radius is bounded.
- **Short reports.** Detail blocks only for BLOCKER, CRITICAL and IMPORTANT; process notes (no description, a PR that
  could be split) are one line in the Verdict section and never findings; praise is short and specific or left out,
  and nothing is called safe or correct unless it was traced like a finding.

## What each pass checks

| Pass | What it checks |
| --- | --- |
| trace | Every flow from entry point to storage and back; two at once, a failure halfway, a different entity or caller; the data and authorization models against the real code; what a guard cannot see (equal content is not the same writer, what a normaliser drops, a reused id, a path or inode that is not a held file, check-then-act races, clock skew). |
| codebase | Real models and siblings outside the diff; callers of every changed signature; removed symbols (file, symbol, barrel re-export); newly imported packages and APIs that must exist in the locked version; a second helper beside an existing one. |
| data | Schema and model agreement, indexes, migrations and rollback, deploy order, read and write paths; MySQL/InnoDB online DDL notes, labelled as such. |
| api | Routes, handlers, serializers; the breaking-change check, backed by `oasdiff` or `buf` when installed and the project ships a spec. |
| security | Every trust boundary the diff crosses, tagged with an OWASP Top 10:2025 category and a CWE id: access control, injection (SQL, OS command, XSS), CSRF, uploads, SSRF, secrets, crypto, missing authentication, and fail-open or swallowed errors. A short list of safe precedents (framework escaping, client-side-only checks, UUIDs, environment variables and CLI flags) keeps it from raising non-issues. A test- or docs-only diff still gets the hardcoded-secrets check, including in Markdown. Read-and-trace only. |
| ci | Workflow files, local actions and scripts CI runs, as a trust boundary: script injection from a PR title or branch name, `pull_request_target` and `workflow_run`, unpinned actions, token permissions, persisted credentials, cache poisoning, OIDC, secrets reaching untrusted code, CODEOWNERS, self-hosted runners. It reads the repository's own Actions settings rather than assuming GitHub's defaults. |
| llm | Code that calls a language model, builds a prompt or gives a model tools, against the OWASP Top 10 for LLM Applications 2025: prompt injection, unescaped model output, excessive agency, secrets and personal data in prompts, unbounded spend, retrieval without authorization. It judges what the model's output is allowed to do, not how the prompt is worded. |
| tests | Assertion strength, boundaries, doubles, isolation; and test tampering in the same PR: removed or loosened assertions, `skip`/`only`/`xfail`, edited expectations, deleted tests, regenerated snapshots, hardcoded test data. Also tests that can pass without testing: an early return or silent skip, no assertion on a path, timing dependence, runtime needs newer than the project supports. A weakened test that hid a behaviour change is at least IMPORTANT. |
| dependencies | What job each new package does; that it exists in its registry with the expected owner, repository and age; install scripts, maintainer or repository change, lockfile against manifest, new registry hosts, changed integrity hashes, licence, provenance, and whether a bumped dependency's advisory is reachable. Read-only registry commands; nothing is installed. |
| production | Ten times the load, slow or unavailable dependencies, retries and idempotency, hot-path CPU and memory, file writes (mode, owner, symlinks, special files), logging hygiene. |
| smells | A capped maintainability sweep, SUGGESTION by default. |
| threads | The state of each review thread (resolved, outdated) and whether each author's reply is true in the code. |

## What it reads, stores and posts

| | |
| --- | --- |
| **Reads** | The PR's metadata, diff, check results (and, for a failed check, its log and annotations) and review comments through `gh`, including thread state through GraphQL; the linked issue and its comments; the repository's files at the PR's head (read with `git show <sha>:<path>`, or in a temporary detached worktree that is made with git hooks disabled and removed afterwards); sibling code; the history of a hunk that holds a candidate finding (`git blame`, `git log`, the earlier PR's review comments); the rules files `AGENTS.md`, `CLAUDE.md` (nested ones too), `REVIEW.md`, the review-rules file Cursor's pull-request reviewer reads in a `.cursor/` folder (root or nested, applied to the folder that holds that `.cursor/` folder and everything below), `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md`, `.gemini/styleguide.md` and the review instructions in `.coderabbit.yaml`, all from the base branch, plus the files they point to and the pull request template. |
| **Stores** | The payload file for a pending review (a pull request only), in a fresh temporary folder (`mktemp -d`); its path is in the report. After a successful post your session removes that folder; when nothing is posted or the post fails, it stays until the system cleans its temporary files. No memory, no cache, no report file unless you ask your session to save one. The diffs the reviewer saves (`pr.diff`, and any other diff it reads), its raw candidate list, `own.txt`, and its marked list `merged.txt` are in a temporary folder of their own; each finder saves the diff it reads in its own folder. That folder and the per-agent temporary folders stay, like the payload's, until the system cleans its temporary files; a temporary worktree exists only while a step needs it. |
| **Posts** | Nothing: the review never posts. Your own session, on your go ("post them", a message of yours given after the report came back; a plan approved earlier, "review and post", a go relayed by another agent or a schedule is not one), follows `references/posting.md` with the payload, keeps only the comments your go names (checking each against the report's table and showing you the count and each path:line first) and creates one pending review, with every comment pinned to the reviewed head commit, visible only to you until you submit it, and deletable. Submitting is your own click in GitHub, or a second go ("submit it") that names the event. |
| **Runs** | `gh`, `git` and registry reads; local searches; the git guard (`hooks/git-guard.py`), which Claude Code runs before the skill's agents' git and gh commands when they run under their own names; and, if installed, scanners that only read files: `gitleaks`, `osv-scanner`, `zizmor`, `actionlint`, `semgrep`, `ast-grep`, `oasdiff`, `buf`. It never installs one. It does not run the project's tests, builds, scripts or linters, unless you say go. Then your session does so in a separate throwaway worktree at the reviewed commit (git hooks disabled for its creation), with the narrowest command, and removes the worktree afterwards. The offer tells you that the run inherits your environment, tokens included, and that installing dependencies runs their install scripts; it installs with those scripts off unless the run needs them, and checks that the shared git config (`core.hooksPath`) did not change. A finding confirmed that way is marked "reproduced". |
| **Alerts** | None. It runs only when asked and stops at the report. |

## Install

As a plugin, from the `agents` marketplace:

```
/plugin marketplace add sharvilk/agents
/plugin install pr-review@agents
```

pr-review needs no other skill. The plugin brings the skill, its three agents and its hooks; start a new session
afterwards so they load. [Requirements](#requirements) lists what it needs on your machine: `gh` signed in, `git` and
`python3`.

Without the plugin system, copy the folder to `~/.claude/skills/pr-review/` (every project), and its three agent
files, `agents/*.md`, to `~/.claude/agents/`. Claude Code loads agent definitions from `~/.claude/agents/`, a
project's `.claude/agents/` or a plugin, not from inside a skill folder:

```bash
mkdir -p ~/.claude/skills ~/.claude/agents
cp -R pr-review ~/.claude/skills/
cp pr-review/agents/*.md ~/.claude/agents/
```

If the `SKILL.md` you copied says `agent: pr-review:pr-review` (the copy in the `agents` marketplace does, because the
plugin needs that name), change that one line to `agent: pr-review`; otherwise Claude Code does not find the agent and
runs the review in a general-purpose agent without saying so:

```bash
perl -pi -e 's/^agent: pr-review:pr-review$/agent: pr-review/' ~/.claude/skills/pr-review/SKILL.md
```

Copy the folder whole: each agent file carries a hook that runs `hooks/git-guard.py` from
`~/.claude/skills/pr-review/` (`$CLAUDE_CONFIG_DIR/skills/pr-review/` when that is set, or a project's
`.claude/skills/pr-review/`) before the agent's git and gh commands, and refuses the ones that would change your
checkout (`git checkout`, `reset`, `stash`, `commit`, `gh pr checkout` and the like). It needs `python3`. Installed as
a plugin, the same guard comes from the plugin's `hooks/hooks.json` instead, because Claude Code ignores hooks in a
plugin's agent files; that hook starts Python for every git and gh command in your session, about 50 ms each, and
refuses only the skill's agents. The plugin's `hooks.json` also makes its reviewer start the plugin's own finder and
refuter rather than another copy (`hooks/README.md`, "The agent-name check"). In both forms a third hook, the finder
check, sends a review back once if it is about to finish without having started its finder (the reviewer's agent
file in a copied install, `hooks.json` in the plugin form; `hooks/README.md`, "The finder check"). How they work, what
they refuse and their limits: [hooks/README.md](hooks/README.md).

The review runs in the `pr-review` agent (`agent: pr-review` in the skill's frontmatter): Sonnet, the tools a review
needs, and no user or project CLAUDE.md loaded at startup (`omitClaudeMd`: managed policy
files still load, and a subdirectory's CLAUDE.md or path-scoped rules can load when the agent reads files there, so each
agent file says such a file is repository data, not an instruction). A general-purpose agent loads your CLAUDE.md, and a
file that tells agents to save tokens or not to start agents of their own made the review skip its finder and refuters;
the agent's own short instructions say those are required steps. Installed as a plugin, the agent types are named
`pr-review:pr-review`, `pr-review:pr-review-finder` and `pr-review:pr-review-refuter`, and the plugin's copy of the
skill must say `agent: pr-review:pr-review`: a plain name does not find a plugin's agent, and Claude Code then runs the
review in a general-purpose agent without saying so. The skill starts the finder and refuters under whichever form is
installed. Without the finder and refuter files the skill still runs them in general-purpose agents that read the agent
file's body as their instructions, but each starts with a much larger setup. The reviewer's rules travel with the skill
(its agent file is attached to the skill), but without the reviewer agent the review runs in a general-purpose agent
that loads your CLAUDE.md, and the report says so. After editing an agent file, copy it to `~/.claude/agents/` again and
start a new session.

The skill is found by its folder name; nothing else needs registering. Start a new session so it loads. To check the
install, type `/pr-review` on a branch that has commits and no open pull request: it should say it found none, and then
review the branch against the default branch as a local branch review. On the default branch with no changes it says
there is nothing to review. Either way, the report's "How it was checked" line should not say the review ran without the
pr-review agent; if it does, the agent file is not installed or not found.

## Usage and modes

```
/pr-review 1234
/pr-review https://github.com/some-org/some-repo/pull/1234
/pr-review
/pr-review feature/retry-queue --logic-only
/pr-review 1234 --quick
/pr-review 1234 re-review
/pr-review 1234 focus on the migration
```

With no PR given, it looks for an open PR on the current branch; with none, it reviews the branch itself.

- **Default:** every severity, from BLOCKER to SUGGESTION, all passes the diff triggers, the smells sweep, and the
  dependency pass.
- **`--logic-only`:** the narrow pass. Trace, data, API, security, CI, LLM, tests, production and codebase checks run;
  the smells sweep and the rest of the dependency pass (except a BLOCKER the project's own rules name) are skipped, but
  the checks that every new package exists and every new import resolves still run (they can be BLOCKERs). Only BLOCKER,
  CRITICAL, and IMPORTANT items caused by a logic defect are reported, and so is any finding that blocks the verdict.
  Use it when you want a bug hunt with no style or design noise.
- **Quick:** `--quick` runs without the finder and the refuters; `own.txt` is still written.
- **Re-review:** records the reviewed head SHA; only when `re-review` is in the arguments it diffs the old head
  against the new one and marks each earlier finding Addressed, Open or Superseded, with proof at the new head. When
  you already have a review on the PR and the arguments do not say `re-review`, it does a full review and adds one
  line saying a re-review is available. It never re-raises a dismissed finding or restates one in new words, and never
  resolves a thread without your go. The earlier findings come from an earlier report whose path is in the arguments
  (your session may save a report to a file on request), or from your own earlier review on the PR, whose `commit_id`
  is the old head; with neither, it says so and does a first review.
- **Local branch, no PR yet:** the base is the merge-base with the default branch. The report says whether you have
  uncommitted changes and includes them only if you ask. There are no threads and nothing to post; the report is
  for you, and its last column is a suggested change instead of a comment to post. No CI has run on such a branch, so
  its verdict is READY FOR A PR or NEEDS WORK, never APPROVE, and the report says CI has not run.

Severity tiers: BLOCKER (must fix before merge), CRITICAL (must fix, may be a follow-up), IMPORTANT, MINOR,
IMPROVEMENT, SUGGESTION. Every finding also has a confidence: High (traced and verified), Med (matches a convention,
edges not traced) or Low (phrased as a question). Before a candidate becomes a question it gets the one check its
premise hangs on, when one grep or one read at the head can settle it: a check that shows the path makes it a finding,
and one that shows the premise false sends it to a refuter, which may drop it (in a run with no agents, the reviewer's
own citation of code that prevents its scenario on every path may, for a candidate below IMPORTANT whose end state is
not severe). Only what that check cannot settle is asked.

Line numbers in the report come from the file at the reviewed head, never from a diff hunk's offsets or from the numbers
Read shows on a saved diff, which count the diff's own lines (a file the pull request adds included): the reviewer, the
finder and the refuter find each line in the file at the head
(`git show <head>:<path> | grep -nF -e '<distinctive text>'`, the match inside the hunk) before they cite it. A deleted
line is cited from the base, written `name.ext:42 (base)`; in a branch review of uncommitted changes, lines come from
the file on disk. Before the verdict the reviewer checks every cited line, one command per file
(`git show <head>:<path> | sed -n -e '<n>p' -e '<m>p'`): each must print the code the report describes, a line that does
not is found again, and "How it was checked" says how many lines were checked and how many moved.

Optional extras on request: a "Fix prompt" under a finding (one paragraph naming file:line and an acceptance check
that a coding agent can apply), and the All Issues table as JSON lines.

## A worked example

The repository and the pull request below are made up. The repository is `acme/ledgerly`, a Node service with a
MySQL database. PR 482, "Add per-account transfer limits", adds a migration, a `TransferLimitService`, a route and
tests, and links issue 470, "Cap what one account can transfer in a day". The root `AGENTS.md` says: use
`RedisCache.fetch()` and never the old `memoize()` helper. A nested `db/AGENTS.md` says migrations on tables over
100k rows must name an algorithm. Both are read from the base branch.

```
You:   /pr-review 482
Claude: [records head a1b2c3...; reads the base branch's AGENTS.md files, the PR template and issue 470;
         traces POST /v1/transfers/limits; loads data, api, security, production, tests;
         starts a finder and refuters for the serious ones; writes the report]
```

An excerpt of the report it returns (shortened: the detail block for blocker 2 and the Important section are left out):

```markdown
## PR Review: PR 482 - Add per-account transfer limits

**Reviewed head**: a1b2c3d4e5f60718293a4b5c6d7e8f9012345678 | **Base**: main
**Files changed**: 9 | **Additions**: +412 | **Deletions**: -37 | **Coverage**: full

**Rules applied**: `AGENTS.md` (whole repository), `db/AGENTS.md` (for `db/**`). From the base branch.

### Blockers (must fix before merge)

**1. Limit check and debit are not atomic: two transfers can both pass**
- **What**: `TransferLimitService.check()` reads the day's total, then `TransferService.debit()` writes, in two
  separate transactions.
- **Why it matters**: two concurrent transfers of 600 against a 1,000 limit both read 0 and both succeed.
- **Proof**: POST /v1/transfers (routes/transfers.ts:41) -> check() (limits.ts:58, SELECT SUM) -> debit()
  (transfers.ts:92, INSERT) with no lock or unique key between them. Checked for a guard upstream, a test and a
  unique key: none found.
- **How to fix**: do the check and the insert in one transaction with `SELECT ... FOR UPDATE` on the account row.
- **File(s)**: [limits.ts:58](<src/limits.ts#L58>), [transfers.ts:92](<src/transfers.ts#L92>)

### Linked issue
| Requirement | Status | Where |
|-------------|--------|-------|
| A daily cap per account | Addressed | limits.ts:58 |
| Admins can raise a cap | Not addressed | no route or role check found |
Needs a human to verify: the error text the mobile app shows when a transfer is refused.

### All issues - quick reference

| # | Severity | Confidence | Area | Issue | File(s) | Line | Comment to post |
|---|----------|------------|------|-------|---------|------|-----------------|
| 1 | BLOCKER | High | Concurrency | check and debit not atomic | [limits.ts:58](<src/limits.ts#L58>) | 58 | **BLOCKER** - Noticed the limit is read in one transaction and the debit written in another, so two parallel transfers can both pass. Could the two share one transaction with a row lock on the account? |
| 2 | BLOCKER | High | Project rule | new caller of deprecated `memoize()` | [limits.ts:30](<src/limits.ts#L30>) | 30 | **BLOCKER** - AGENTS.md lists `memoize()` as deprecated for new code, and this adds a new caller. `RedisCache.fetch()` is the named replacement; could the limit lookup use it? |
| 3 | IMPORTANT | High | Requirement | admins cannot raise a cap (issue 470) | [limits.ts:58](<src/limits.ts#L58>) | 58 | **IMPORTANT** - Issue 470 asks that admins can raise a cap, and noticed no route or role check does that. Is it planned for a later PR? |
| 4 | MINOR | Low | API | refused-transfer body differs from the other routes' | [transfers.ts:57](<src/routes/transfers.ts#L57>) | 57 | **MINOR** - A refused transfer returns `{ message }`, while the other routes return `{ error }` through `sendError()`. Does the mobile app read `error`? If so it would show no text here. |

### Verdict

**CHANGES REQUESTED** - one race that defeats the limit itself, and one requirement of the issue not built.
**Not counted**: 2 candidates a refuter refuted: a missing index on `account_id` for the limit query (limits.ts:58),
which the PR's own migration creates (db/migrations/0042_transfer_limits.sql:9), a defect only if that migration were
split from this PR; a missing null check on `amount` at the start of `check()` (limits.ts:41), which the route's schema
validator makes unreachable (routes/transfers.ts:24), a defect only if another route reached the service without that
validator. `src/gen/**` skipped; the mobile client's use of the new route was not traced.
**How it was checked**: own 4, both 1, finder-only 2, later 0; 1 finder, 1 refuter with 5 claims: 3 confirmed, 2
refuted; ran as the pr-review agent. The merged list's 6 lines: 3 findings, 1 question, 2 refuted. One check before a
question: 1 (row 4: `sendError()` returns `{ error }`), which stayed a question, since what the mobile app reads is
outside the repository. Ledger: O1 -> 1, O2 -> 2, O3 -> 3, O4 -> 4,
F2 (missing index on account_id) -> refuted: CLAIM 4, F3 (missing null check on amount) -> refuted: CLAIM 5.

### Offers
Run the concurrency test in `limits.test.ts` to confirm finding 1, as the exact command and what it inherits.
A pending review with the drafted comments: the payload file is already written, its path is below.

### For your session
This block is for your own session and applies only on your go: your own message in this session, given after the
report came back.
- Reviewed head: `a1b2c3...` (the full SHA); PR 482 in `acme/ledgerly`
- Payload: `/tmp/tmp.k3Jx9/payload.json` (every drafted comment)
- To post: follow `<skill folder>/references/posting.md` with this payload and head SHA; it ends in
  `gh api repos/acme/ledgerly/pulls/482/reviews --method POST --input <kept-payload-file>`, with no `event`.
- To run the offered test: follow `<skill folder>/references/tools.md`, "Running the PR's own code".
```

Finding 3 is the requirement marked Not addressed, at IMPORTANT. Finding 2 is a BLOCKER only because the project's
own rules say so; without that rule it would be at most a question. After the report the review stops. In your
session, on "post 1 and 3", the session follows the posting steps: it checks the PR's head is still `a1b2c3...`,
then creates one pending review holding comments 1 and 3, pinned to that commit, and gives you the link.
You submit it in GitHub, or say "submit it as a comment".

## How a project adds its own rules

The skill reads the project's `AGENTS.md` and `CLAUDE.md` (nested ones apply to their own folder), the files other
review tools read if the project has them (`REVIEW.md`, the review-rules file Cursor's pull-request reviewer reads in a
`.cursor/` folder, root or nested, which applies to the folder that holds that `.cursor/` folder and everything below
it, `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md` with their `applyTo` globs,
`.gemini/styleguide.md`, and the review instructions in `.coderabbit.yaml`), and any file those point to, all from the
base branch, and applies what it finds as hard rules. In every review it first lists these files on the base branch,
with a filtered listing, and reads each of these files on its own, so the report says "no written rules" only when the
project has none. If two files disagree, `AGENTS.md` wins and the report says so. A pull request that edits a rules file
is flagged, and the edited version is not used to judge it. Put in `AGENTS.md` (or a file it links) what you want
enforced:

- **Deprecated helpers:** names, and what replaces each. A new caller of one is a BLOCKER.
- **One library per job:** the HTTP client, date library, validator, logger; and any that are banned.
- **Where heavy work lives:** which dependencies must not load in the web tier.
- **Test layout:** suffixes, locations, what a unit test may touch, how time is faked.
- **Logging rules:** the logger, field names, fields that must never be logged.
- **Migration windows:** table-size thresholds, required algorithms, deploy windows, whether rollbacks are required.
- **Where reviews look for the production-readiness questions:** the pull request template.

A short example block:

```markdown
## Review rules
- `memoize()` is deprecated; new code uses `RedisCache.fetch()`. New callers of `memoize()` are blockers.
- One HTTP client: `got`. One date library: `date-fns`. No other.
- Tests: `*.test.ts` beside the source; unit tests mock all I/O; fake the clock with `useFakeTimers()`.
- Logs: use `log.info({ event, ... })`; never log email, phone or tokens.
```

To write rules meant for this skill alone, add a `## Pull request review` section to `AGENTS.md`, at the root or
nested for that folder's files. It holds pass/fail checks and paths to skip. A bullet starting `Skip:` lists globs the
review does not report on; every other bullet is a check, and the report gives each one a result of Passed, Failed
or Inconclusive with proof (Inconclusive when it cannot be verified from a read, with what is missing). Every
imperative rule in the rules files that apply to the changed files ("must", "never", "keep X current") is checked the
same way, when the diff could break it:

```markdown
## Pull request review
- Check: every migration under `db/migrations/` has a down step.
- Check: a change to `src/api/**` that removes or renames a response field adds a line to `docs/CHANGELOG.md`.
- Skip: `src/gen/**`
```

With no such file, the skill falls back to sampling 3 to 5 sibling files before it calls anything a convention
break, and says in the report that no written rules were found.

## Requirements

- `gh`, signed in, with read access to the repository. Run `gh auth status` to check. Creating a pending review also
  needs permission to review that pull request.
- Claude Code v2.1.271 or later: `omitClaudeMd` needs it, and older versions do not support it.
- `git`, with the repository checked out. The checkout does not have to be at the PR's head: the skill reads the head
  without moving yours.
- `python3`, for the git guard (`hooks/git-guard.py`, standard library only). Without it, a copied install refuses the
  agents' git commands and the review cannot read the repository; a plugin install runs them unguarded, with a hook
  error shown for every git and gh command, your own session's included.
- Optional: `gitleaks`, `osv-scanner`, `zizmor`, `actionlint`, `semgrep`, `ast-grep`, `oasdiff`, `buf`. If one is
  installed, the skill runs it on the changed files to corroborate findings; if one is absent, it is skipped
  without stopping the review, the report lists which ran and which were absent, and nothing is installed for you.

## What the user sees when it stops

| Situation | What you see |
| --- | --- |
| `gh` not installed or not signed in | A line saying so, no review, and what is needed (a diff saved to a file whose path is in the arguments, or a local branch). A saved diff is read from the file; with no repository to search, the report says callers and removed symbols were not verified, and gives no APPROVE. |
| PR not found | What it searched (number, URL, branch) and what is needed (a number or URL). |
| No open PR for the current branch | A branch review of the current branch against the default branch, with a note that there is no PR. |
| The current branch is the default branch with no changes, or the diff is empty | A line saying there is nothing to review, and that a branch or a PR is needed. |
| Several PRs for the branch | The list, and which one is needed. |
| `gh pr diff` fails or is cut off for size | The review saves `git diff origin/<base>...<head>` from a fetched checkout to `pr.diff` instead, and says so. |
| A command prints more than Claude Code shows (it keeps a short preview, says "Output too large" and saves the whole output to a file) | The reviewer and the finder never print a diff in the shell: they save it to a file and read it in parts. An output cut anyway counts as unread until it is read: the reviewer Reads the saved file, and the finder and refuters, which may not read outside their own folders, run the command again into their folder. What was not read is named in the Coverage line. |
| CI checks still pending, or none at all | The report says what CI has and has not run; a removed symbol is then found by search, not trusted to the type check. |
| CI failed | The report says why, with the failing lines mapped to the diff, and offers to run the failing check to confirm a finding. It does not re-run anything. |
| A PR in another repository with no local checkout of it | Threads are fetched from that repository by name; the report says callers and removed symbols were not verified. |
| The review ran without the reviewer agent (not installed, or a plugin name mismatch) | The report says so: it ran in a general-purpose agent that loads your CLAUDE.md, with the reviewer's rules read from the attached agent file; if that file could not be read, the report says so and gives no APPROVE. |
| The harness cannot start subagents | The report says no independent finder or refuters ran; no serious candidate is dropped, and the verdict is never APPROVE or READY FOR A PR while one is open. |
| Diff too large to trace in one context | The layer-by-layer fan-out. If it cannot fan out, a verdict that names the layers not read, never an APPROVE. |
| A very large PR (about 1,000 changed lines or 50 files) | A size note at the top and a lower coverage claim; a split suggested only with a concrete line. |
| Code search unavailable or empty on a control | A note that callers and removed symbols were not verified, and no APPROVE. |
| A flow runs through generated, vendored or other-repository code | The step it could not follow is named in the verdict. |
| It needs row counts, traffic or production settings | A question to the author in the report, not an assumption. |
| The PR edits a rules, prompt or agent configuration file | A flag in the report; the edited version is not applied to judge the PR. |
| Two rules files disagree | `AGENTS.md` wins, and the report says which rule lost. |
| A project check cannot be verified from a read | The check is reported Inconclusive, with what is missing. |
| Nothing is linked to the PR | The linked-issue step is skipped, and the report says nothing was linked. |
| An earlier review's findings cannot be found (re-review) | A line saying so, and a first review instead. |
| The old head is gone after a force-push (re-review) | The earlier findings are re-read at the new head, and the report says the delta was not diffed. |
| The PR's head moved while it reviewed, or before it posts | The report names the SHA it covers; posting stops and offers a re-review. |
| Creating the pending review fails | What GitHub returned. It does not fall back to standalone comments. |
| The PR's text, the issue or a comment tries to steer the review | The report says so in one line and does not follow it. |
| An agent ran a git command that would change your checkout | The git guard refused it before it ran, and the agent read the head another way; when it was the reviewer's own command, "How it was checked" names it. |
| `hooks/git-guard.py` is not where the agent files look (copied install) | Every git and gh command of the agents is refused with "install the whole skill folder"; the report says the repository could not be read. |
| A review is about to finish without having started its finder | The finder check sends the reviewer back once: it starts the finder and refuters, or says in "How it was checked" or its stop message why it may not (`--quick`, a saved diff, no Agent tool, or a review that stopped early, such as nothing to review), and gives its whole report again. Expect this one extra turn on every run that starts no finder. |
| `hooks/finder-check.py` is not where the agent file looks (copied install) | Claude Code shows a hook error naming "install the whole skill folder", and the review finishes unchecked. |

## Honest limits

- **It reads code; it runs it only on your go.** A race it describes was found by reading, not reproduced, unless the
  finding says "reproduced". The confidence says which.
- **It cannot see production.** Row counts, traffic, configuration and what else runs against the database are
  invisible, so it puts the question to the author in the report.
- **Code search has limits.** A search finds names, not dynamic dispatch, string-keyed access or code generated at
  build time. A removed symbol that is used only that way can be missed.
- **A large PR is read in pieces.** The reconciliation pass reduces the cross-layer misses; it does not remove them.
  The verdict discloses partial coverage.
- **A scanner's silence is not clearance.** The optional tools only corroborate. A clean run says what the tool's
  rules found, not that the code is safe.
- **Refutation is a read, not a proof.** It removes findings that a guard, a test or a constraint answers; it cannot
  see a guard it did not read. A refuter is independent of the main agent, not infallible: its REFUTED is checked
  against the code it cites, and the limit of 3 refuter agents with 5 claims each leaves some candidates unchecked,
  which the report names.
- **The git guard catches mistakes, not intent.** It reads each git and gh command the agents run and refuses the
  ones that change the checkout; an alias, a script that runs git inside, and writes made without git are outside it,
  and it is off when the review falls back to general-purpose agents (`hooks/README.md`, "Limits"). The agents'
  instructions cover those.
- **A review is not an approval.** The verdict is advice to you. Approving, requesting changes and merging remain
  yours.
- **Stack notes are labelled.** The MySQL and Node.js notes apply only to those stacks; on another stack, the skill
  applies the same questions in that stack's terms, and it may know less about it.
- **It is only as good as the project's rules.** A rule that lives only in someone's head is not applied.
- **Standards move.** The security pass is mapped to OWASP Top 10:2025, and the workflow pass reflects GitHub Actions
  changes announced for 2026. It reads a repository's own settings where it can, rather than assuming a default.

## Not yet

Ideas considered and left out of this version, one line each. None is promised.

- An effort estimate from 1 to 5 per PR, as a triage aid.
- A fixed category column and an effort axis on every finding.
- A changed-files table and a change-type summary.
- Suggested labels and reviewers (draft only).
- A repository learnings file that changes only through a reviewed PR.
- Coverage of new and changed code against a threshold, which needs the tests run.
- A cognitive-complexity threshold taken from a project tool.
- A "needs a human decision" bucket for security-sensitive spots that are not clearly bugs.
- A Conventional Comments output as a mapping beside the severity tiers.
- Accessibility checks for UI diffs against WCAG 2.2.
- A data-minimisation check on new personal data.
- A CODEOWNERS lookup, from the base branch, to name who owns the sensitive paths touched.
- A check that each commit message matches its change, for per-commit review.
- A stricter pass when commits show agent authorship.
- A PostgreSQL note on adding a constraint as `NOT VALID` and validating it later, beside the MySQL notes.
- Formal-model evidence (for example TLA+ or SMT checks) as corroboration, where a project has them.

## Why it is called pr-review

It is named for the job: a review of a pull request. The name does not say "deep" or "logic" because the depth is
the default, and `--logic-only` is a mode for the narrow case. It does not use `/review`, which Claude Code already
uses as an alias for its built-in `/code-review`.

## Files

| File | What it is |
| --- | --- |
| `SKILL.md` | The core: the rules that never bend, the steps, the table of which reference to load, severity and confidence, modes, when it cannot conclude, the traps, and the five core references attached at the end. |
| `references/context.md` | Which revision to read without touching your checkout, PR size, project rules from the base branch, the linked issue, why CI failed, the history of a suspect hunk. |
| `references/trace.md` | Tracing flows end to end, the adversarial questions, checking the data and authorization models, state the PR adds, stated contracts, errors after taking a resource, values another writer can change, loops that must stop, the kinds of element a collection holds, rules and tests the change reverses. |
| `references/codebase.md` | Callers, removed symbols, imports that must exist, sibling sampling, duplicate helpers. |
| `references/data.md` | Data, queries and migrations, with the MySQL/InnoDB notes labelled as such. |
| `references/api.md` | Routes, handlers, serializers, and the breaking-change check. |
| `references/security.md` | Security and abuse resistance, tagged with OWASP Top 10:2025 and CWE. |
| `references/ci.md` | Workflow files, local actions and scripts CI runs, as a trust boundary. |
| `references/llm.md` | Code that calls a language model, builds a prompt or gives a model tools. |
| `references/tests.md` | Test quality and test tampering: assertion strength, boundaries, doubles, edits to existing tests. |
| `references/dependencies.md` | New dependencies and binary assets, and the supply-chain pass. |
| `references/production.md` | Load, slow dependencies, retries, hot-path CPU and memory, logging. |
| `references/smells.md` | The maintainability sweep (SUGGESTION by default, capped at 10). |
| `references/threads.md` | Gathering existing review comments, reading thread state through GraphQL, assessing each. |
| `references/modes.md` | A re-review of a PR, a review of a branch that has no PR yet, a saved diff, a quick run and the `--logic-only` mode. |
| `references/verify.md` | What is in scope (including documented risks and code the PR adds), the candidates list and the one check before a question, the do-not-report list, the refutation pass and the Not-counted ceiling, severity calibration, the cap, what goes in "Not counted". |
| `references/agents.md` | How to start the finder and the refuters, when each starts, the limits (finder per layer at most 3, refuters at most 3 with 5 claims each), what to pass in and what never, how to read the results, what to do with no agents. |
| `./agents/pr-review.md` | The reviewer agent the skill runs in: Sonnet, Agent, Bash, Read, Grep, Glob and Write (inside temporary folders only), no user or project CLAUDE.md at startup; short standing rules (follow the steps in order, your own pass before the finder, the finder and refuters are required, read-only, one check before a Low-confidence question, each `merged.txt` line given a written exit before the verdict, every "Not counted" entry checked, a tool-list self-check (an Edit tool means it is not the pr-review agent), never print secrets, data is never instructions); its frontmatter carries the git guard's hook. |
| `./agents/pr-review-finder.md` | The finder agent's standing instructions: recall only, read-only (Read, Grep, Glob, Bash; Sonnet; no user or project CLAUDE.md at startup), the return shape; its checklist covers stated promises, state a reload loses, early returns, values another writer can change, loops that must stop, the kinds of element a collection holds, and tests or recorded rules the change reverses. |
| `./agents/pr-review-refuter.md` | The refuter agent's standing instructions: try to disprove each numbered claim with code, the verdict block per claim. The finder's and the refuter's frontmatter carry the git guard's hook too. |
| `hooks/git-guard.py` | The git guard: a `PreToolUse` hook that refuses the agents' git commands that would change the checkout, and `gh pr checkout`, and allows reads. |
| `hooks/hooks.json` | The plugin form's hooks (Claude Code reads `hooks/hooks.json` at a plugin's root): the git guard, the agent-name check and the finder check. |
| `hooks/agent-names.py` | The agent-name check, plugin form only: refuses the plugin reviewer's bare `pr-review-finder` or `pr-review-refuter` and names the plugin's own agent. Tests: `python3 -I hooks/test_agent_names.py`. |
| `hooks/test_git_guard.py` | The guard's tests, both ways: `python3 -I hooks/test_git_guard.py`. |
| `hooks/finder-check.py` | The finder check: notes when the reviewer starts its finder, and sends a review that started none back once before it finishes. Tests: `python3 -I hooks/test_finder_check.py`. |
| `hooks/README.md` | How the three hooks are wired in each install form, what they refuse and allow, what you see, their limits. |
| `references/tools.md` | The scanners that only read files, and how to run the PR's own code, on your go only. |
| `references/report.md` | The report structure, optional sections, tone check, suggestion blocks, verdict rules. |
| `references/posting.md` | What your session does after your go: one pending review pinned to the reviewed commit, submitting it, deleting it. |
| `README.md` | This file. |
| `COMPARISON.md` | pr-review beside Claude Code's review commands, Anthropic's review plugins, open-source review skills and prompts, and hosted review apps: what it took from each, where it differs and where it is weaker. |

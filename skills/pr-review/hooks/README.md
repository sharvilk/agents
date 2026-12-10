# hooks: the git guard, the agent-name check and the finder check

The pr-review agents only read the checkout they review. Their instructions say so, and in the author's test runs
(headless reviews of recorded pull requests, December 2026) a reviewer still ran `git checkout <the PR's branch>` in
the user's checkout now and then, switching back afterwards. This folder
turns that rule into a check Claude Code runs before their git and gh commands: `git-guard.py` refuses a git command
that would move HEAD, the index, a branch or the working tree, or push, and `gh pr checkout`, and lets every read
through. In the plugin form a second hook, `agent-names.py`, makes the reviewer start the plugin's own finder and
refuter rather than another copy ("The agent-name check" below). A third, `finder-check.py`, sends a full review back
once when it is about to finish without having started its finder ("The finder check" below).

What they store: only the finder check writes anything, one empty marker file per review in a folder under the system
temporary folder ("The finder check" below). The git guard and the agent-name check store nothing and write nothing.
None of the three needs the network, and none raises an alert of its own: a hook that fails shows as Claude Code's
hook error line in the session ("Errors, and what you see" below).

| File | What it is |
| --- | --- |
| `git-guard.py` | The guard: a `PreToolUse` hook for the Bash tool, run as `git-guard.py [--plugin <plugin-name>]`. Reads the hook's JSON on stdin; prints a "deny" decision with the reason, or nothing. Python 3, standard library only (no minimum version is enforced; the tests ran on Python 3.14). |
| `hooks.json` | The hooks as a plugin declares them. Claude Code loads `hooks/hooks.json` from a plugin's root, which is this skill's folder in the plugin form. It passes `--plugin pr-review`, the plugin's name, which is the skill folder's name. In a copied install (`~/.claude/skills/pr-review/`) this file is never read. |
| `test_git_guard.py` | The tests, both ways: the changes it must refuse and the reads that look like them but must pass. `python3 -I test_git_guard.py`. |
| `agent-names.py` | A second, smaller hook, in the plugin form only: when the plugin's reviewer starts its finder or refuter by a bare name, it refuses the call and names the plugin's own agent. See "The agent-name check" below. |
| `test_agent_names.py` | Its tests, both ways. `python3 -I test_agent_names.py`. |
| `finder-check.py` | The finder check: a `PreToolUse` hook for the Agent tool (`mark`) and a `SubagentStop` hook (`check`), run as `finder-check.py mark\|check [--plugin <plugin-name>]`. Sends the reviewer back once if it is about to finish a review that started no finder. See "The finder check" below. |
| `test_finder_check.py` | Its tests, both ways. `python3 -I test_finder_check.py`. |

## How it is wired

The guard is wired twice, once for each way the skill is installed, and the same script serves both.

```
 Copied install: ~/.claude/agents/pr-review*.md         Plugin install: the plugin's hooks/hooks.json
 ---------------------------------------------         ----------------------------------------------
 each of the three agent files carries a hook in        one hook for the whole session (a plugin's
 its frontmatter; Claude Code runs it only while        agent files may not carry hooks; Claude Code
 that agent runs                                        ignores the field there)
          |                                                       |
          |  before a Bash call that runs git or gh: four handlers, `if: "Bash(git *)"`,
          |  `"Bash(*/git *)"` (a path such as /usr/bin/git), `"Bash(gh *)"`, `"Bash(*/gh *)"`
          v                                                       v
 sh: find git-guard.py in                               python3 ${CLAUDE_PLUGIN_ROOT}/hooks/git-guard.py
   ${CLAUDE_CONFIG_DIR:-~/.claude}/skills/pr-review/       --plugin pr-review
   hooks/, then
   $CLAUDE_PROJECT_DIR/.claude/skills/pr-review/hooks/
   (neither: refuse, "install the whole skill folder")
          |                                                       |
          +--------------------------+----------------------------+
                                     v
                     git-guard.py reads the hook JSON
                                     |
              agent_type is pr-review, pr-review-finder or pr-review-refuter,
              bare, or as pr-review:<name> when given --plugin pr-review?
                                     |  -- no --> allow (prints nothing)
                                     | yes
                                     v
              every git and gh call in the command line; any that changes the checkout?
                                     |                               |
                                    yes                              no
                                     v                               v
              print the "deny" decision (shape below)       allow (prints nothing)
              Claude Code refuses the call and shows the
              reason to the agent
```

The name check matters in the plugin form, where the hook runs for every git and gh command in the session. Your own
session's commands carry no `agent_type` and pass untouched; so do other agents' commands, including another plugin's
agents that share these names (`acme:pr-review`), since only this plugin's prefix counts. One exception: an agent of
your own with one of the three bare names (your own `~/.claude/agents/pr-review.md`, say) has its checkout-changing
commands refused by the plugin's hook too (`our_agent()` in `git-guard.py` is that rule). Bare names count because the
copied install runs the agents under them, and
a plugin review that starts them by bare name is still this skill. In the copied install the agent's own hook runs only
while that agent runs; the check is kept there too, so a hook that outlives its agent can never refuse anyone else.

The plugin hook costs one Python start for every command in the session that begins with git or gh (or a path to
them): a median of 44 to 56 ms, at most about 120 ms, measured over 25 runs at load 9 on 2026-12-05. Almost all of it
is the interpreter starting; the copied install pays it only inside the three agents.

`onFailure: block` on the agent-file hook means a guard that cannot run (no `python3`, a crash) refuses the agent's git
command instead of letting it through; it touches only that agent. The plugin hook leaves `onFailure` unset, so a
broken guard can never block the git commands of your own session; Claude Code shows a hook error and runs the command.

### Every hook, in one table

Each handler has `timeout: 10` (seconds). The plugin form's handlers are in `hooks.json`; the copied install's are in
the frontmatter of the agent files in `../agents/`.

| Install | Event | Matcher | `if` filter | Runs | When the script fails |
| --- | --- | --- | --- | --- | --- |
| plugin | `PreToolUse` | `Bash` | four handlers: `Bash(git *)`, `Bash(*/git *)`, `Bash(gh *)`, `Bash(*/gh *)` | `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/git-guard.py --plugin pr-review` | `onFailure` unset: a hook error, and the command runs |
| plugin | `PreToolUse` | `Agent` | none | `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/agent-names.py --plugin pr-review` | the same |
| plugin | `PreToolUse` | `Agent` | none | `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/finder-check.py mark --plugin pr-review` | the same |
| plugin | `SubagentStop` | none | none | `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/finder-check.py check --plugin pr-review` | the same |
| copied, in all three agent files | `PreToolUse` | `Bash` | the same four | a `sh` command that finds `git-guard.py` (diagram above) and runs it with no arguments | `onFailure: block`: the call is refused; a missing script exits 2, which also refuses it |
| copied, the reviewer's file only | `PreToolUse` | `Agent` | none | the same search for `finder-check.py`, then `mark` | `onFailure` unset: a missing script exits 1, a hook error, and the review goes on |
| copied, the reviewer's file only | `Stop` (Claude Code runs it as `SubagentStop`) | none | none | the same search, then `check` | the same |

### What each script reads, prints and exits with

| Script | Reads from the hook JSON on stdin | Also reads | Prints on stdout | Exit code |
| --- | --- | --- | --- | --- |
| `git-guard.py` | `agent_type`; `tool_input.command` (a missing or non-text command is let through) | its `--plugin` argument | a "deny" decision, or nothing | 0; 1 for bad input or arguments |
| `agent-names.py` | `agent_type`; `tool_input.subagent_type` | `--plugin` (required) | a "deny" decision, or nothing | 0; 1 for bad input or arguments |
| `finder-check.py` | `agent_type`, `session_id`, `agent_id`; for `mark`, `tool_input.subagent_type` and the first line of `tool_input.prompt`; for `check`, `stop_hook_active` | `mark` or `check`, optional `--plugin`; the temporary folder (`TMPDIR`, `TEMP`, `TMP`, else `/tmp`, `/var/tmp`, `/usr/tmp`, else the working folder, as Python's `tempfile.gettempdir()` chooses) | for `check`, a "block" decision, or nothing; `mark` prints nothing | 0; 1 for bad input or arguments, or when `mark` cannot write its marker |

The copied install's `sh` commands also read `CLAUDE_CONFIG_DIR` (else `$HOME/.claude`) and `CLAUDE_PROJECT_DIR` to find
the script. The two decisions, exactly as printed (one line each, shown wrapped here):

```
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
 "permissionDecisionReason": "pr-review git guard: refused: ..."}}

{"decision": "block", "reason": "pr-review finder check: this review started no finder agent. ..."}
```

`agent-names.py` prints the first shape, with its own reason. Claude Code refuses the call and shows the reason to
the agent for "deny", and sends the finishing agent back with the reason as its next instruction for "block".

## What it refuses and what it allows

It finds every git and gh call in a command line: after `&&`, `||`, `;` and `|`, inside `$(...)`, backticks and
`<(...)`, behind leading `VAR=value` assignments and `env`, `xargs`, `timeout`, `nice`, `sudo`, `command`, `exec`,
inside `sh -c '...'`, `bash -c "..."` and `eval`, and after `if`, `then`, `do` and the like. It skips git's own options
(`-C <dir>`, `-c <key>=<value>`, `--git-dir=...`, `--no-pager`) to reach the subcommand. Quoted text that is not run,
a here-document's body, a `#` comment and a redirection's target are not git calls, so `grep -rn "git checkout" docs`
and `git log -5  # don't page` pass.

| Refused | Allowed |
| --- | --- |
| Always: `checkout`, `switch`, `reset`, `restore`, `commit`, `add`, `stage`, `rm`, `mv`, `rebase`, `merge`, `mergetool`, `cherry-pick`, `revert`, `am`, `clean`, `pull`, `push`, `read-tree`, `checkout-index`, `update-index`, `update-ref`, `bisect`, `sparse-checkout`, `filter-branch`, `filter-repo`, `replace`, `gc`, `prune`, `repack`, `maintenance`, `pack-refs`, `rerere`, `fast-import`, `commit-tree`, `mktree`, `citool`, `gui` (the set `ALWAYS_REFUSED` in the script) | `show`, `diff`, `log`, `grep`, `blame`, `merge-base`, `merge-tree`, `rev-parse`, `ls-files`, `ls-tree`, `cat-file`, `status`, and any subcommand not named on the left |
| `stash` except `stash list` and `stash show` | `stash list`, `stash show` |
| `branch <name>`, and `branch` with `-d`, `-D`, `--delete`, `-m`, `-M`, `--move`, `-c`, `-C`, `--copy`, `-f`, `--force`, `-u`, `--set-upstream-to`, `--set-upstream`, `--unset-upstream`, `-t`, `--track`, `--no-track`, `--edit-description` or `--create-reflog` | `branch --show-current`, `-a`, `-r`, `-v`, `--format`, and a name only with `-l`, `--list`, `--contains`, `--no-contains`, `--merged`, `--no-merged` or `--points-at` |
| `tag <name>`, and `tag` with `-a`, `--annotate`, `-s`, `--sign`, `-u`, `--local-user`, `-f`, `--force`, `-d`, `--delete`, `-m`, `--message`, `-F`, `--file`, `-e`, `--edit` or `--create-reflog` | `tag`, and a name only with `-l`, `--list`, `--contains`, `--no-contains`, `--merged`, `--no-merged`, `--points-at`, `-v`, `--verify` or `-n<num>` |
| `config set`, `unset`, `rename-section`, `remove-section`, `edit`; `config` with `--unset`, `--unset-all`, `--add`, `--replace-all`, `--rename-section`, `--remove-section`, `-e` or `--edit`; `config <key> <value>` | `config <key>`, `config get`, `config list`, `--get`, `--get-all`, `--get-regexp`, `--get-urlmatch`, `--get-color`, `--get-colorbool`, `-l`, `--list` |
| `remote add`, `remove`, `rm`, `rename`, `set-url`, `set-head`, `set-branches`, `prune` | `remote -v`, `remote get-url`, `remote show` |
| `symbolic-ref <name> <ref>`, `-d`, `--delete` | `symbolic-ref --short <name>` |
| `apply` with `--apply`, `--index`, `--cached`, `--3way`, `-3`, `--intent-to-add` or `-N`, or without any of `--check`, `--stat`, `--numstat`, `--summary` | `apply --check`, `--stat`, `--numstat`, `--summary` |
| `format-patch` without `--stdout` (it writes files into the checkout) | `format-patch --stdout` |
| `fetch <remote> <src>:<dst>` (a leading `+` ignored) where `<dst>` is not under `refs/remotes/` or `refs/tags/`, and `fetch -u` or `--update-head-ok` | `fetch <remote> pull/<n>/head`, `fetch <remote> <branch>`, a destination under `refs/remotes/` or `refs/tags/` |
| `worktree add` without `--detach` (or `-d`), with `-b`, `-B` or `--orphan`, or with git hooks on (no `-c core.hooksPath=/dev/null` and no `--no-checkout`); `worktree move`, `repair` | `git -c core.hooksPath=/dev/null worktree add --detach <temp-folder> <sha>`, `worktree remove`, `list`, `prune` |
| `submodule` with a subcommand other than `status` and `summary`; `notes` with one other than `list` and `show`; `reflog expire`, `reflog delete` | a bare `submodule` or `notes`, `submodule status`, `submodule summary`, `notes list`, `notes show`, `reflog` |
| `gh pr checkout` (with `-R`/`--repo` anywhere) | `gh pr view`, `gh pr diff`, `gh pr checks`, `gh api`, and every other gh command |

A worktree for the review must have hooks off because creating one runs the repository's `post-checkout` hook inside
the PR's files, and a hook path the PR can change would run the PR's code.

## Worked examples

The reviewer runs `git checkout -q pr-88`. The agent sees:

```
pr-review git guard: refused: `git checkout` changes the checkout, a branch or the repository; the pr-review agents
only read the checkout under review. Read the head with `git show <sha>:<path>` or `git grep <pattern> <sha>`, or
search it in a temporary worktree made with `git -c core.hooksPath=/dev/null worktree add --detach <temp-folder> <sha>`.
```

Claude Code puts its own prefix before that text (`PreToolUse:Bash hook error:` in version 2.1.331) even though the
hook ran correctly and refused on purpose.

Every refusal has that form: `pr-review git guard: refused: <reason>; ` and then the same hint, from "the pr-review
agents only read" to the end. The reviewer runs `git worktree add --detach /tmp/r abc123` without turning hooks off.
The agent sees:

```
pr-review git guard: refused: creating a worktree runs the repository's post-checkout hook in the PR's files; turn
hooks off with `git -c core.hooksPath=/dev/null worktree add ...`; the pr-review agents only read the checkout under
review. Read the head with `git show <sha>:<path>` or `git grep <pattern> <sha>`, or search it in a temporary worktree
made with `git -c core.hooksPath=/dev/null worktree add --detach <temp-folder> <sha>`.
```

The finder runs `gh pr checkout 88`. The agent sees a refusal that starts "pr-review git guard: refused: `gh pr
checkout` checks the pull request's branch out in this checkout".

Your own session runs `git checkout main` while the plugin is installed: the hook runs, sees no pr-review agent, and
prints nothing; the command runs.

## Errors, and what you see

| Situation | What happens |
| --- | --- |
| A pr-review agent runs a git command that changes the checkout | The call is refused with `pr-review git guard: refused: <reason>; ` and the hint (reasons below); the agent reads the head another way. The reviewer's instructions tell it not to try another route and to say in the report that a command was refused. |
| A command it cannot split | If the word git or gh is in it, refused with `pr-review git guard: refused, the command could not be read (<reason>); write it more simply. ` and the hint, where the reason is one of `unclosed single quote`, `unclosed double quote`, `unclosed quote` (in a redirection's target), `unclosed $(`, `unclosed backtick`, `a redirection with no target` (`git log >`) or `nested too deeply` (more than 8 levels of `$(...)`, `sh -c` and the like). The shell would have failed on most of these too. Otherwise allowed: Claude Code starts the hook for a command it cannot split, whatever it runs. |
| The hook input has no command, or one that is not text | Allowed, silently: there is nothing to check. |
| `git-guard.py` is missing in a copied install | The agent-file hook's `sh` command prints `pr-review git guard: hooks/git-guard.py is in neither <config folder>/skills/pr-review nor the project .claude/skills/pr-review; install the whole skill folder` on stderr and exits 2, which refuses the call, for every git and gh command of that agent; the config folder is `$CLAUDE_CONFIG_DIR`, or `~/.claude` when that is unset. The review cannot read the repository until the folder is installed whole. |
| `python3` is missing | Copied install: the agent's git and gh commands are refused (`onFailure: block`). Plugin install: Claude Code shows a hook error for every git and gh command, your own session's included, and runs it; the guard is off. |
| The arguments are wrong | Exit 1, on stderr: `pr-review git guard: usage: git-guard.py [--plugin <plugin-name>]`; `pr-review agent names: usage: agent-names.py --plugin <plugin-name>`; `pr-review finder check: usage: finder-check.py mark\|check [--plugin <plugin-name>]`. A hook failure, handled as the row above for the git guard; for the other two, a hook error Claude Code shows and then goes on from. |
| The hook input is not JSON, or not a JSON object | Exit 1, on stderr: `pr-review git guard: the hook input is not JSON (<parser error>)` or `... is not a JSON object`, and the same with `pr-review agent names:` and `pr-review finder check:`. Handled as the row above. |
| The agent files are in a project's `.claude/agents/` | Per Claude Code's documentation, their hooks run only after you accept the workspace trust dialog for that folder, and not in a `claude -p` run (not probed here): the guard is then off. `~/.claude/agents/` has no such rule. |

The reasons a git or gh call is refused, exactly as printed (`<sub>` is the subcommand or its first word, `<dst>` the
fetch destination):

- `` `git <sub>` changes the checkout, a branch or the repository `` (the always-refused subcommands)
- `` `git stash` changes the working tree; only `git stash list` and `git stash show` read ``
- `` `git notes <sub>` writes notes ``; `` `git submodule <sub>` changes submodules ``; `` `git reflog <sub>` deletes
  history ``
- `a worktree for the review must not create a branch`; `` a worktree for the review must be detached (`--detach`),
  so no branch is checked out in it ``; the hooks-off reason in the worked example above; `` `git worktree <sub>`
  changes other worktrees ``
- `` `git branch` with that option changes a branch ``; `` `git branch <name>` creates a branch ``
- `` `git tag` with that option creates or deletes a tag ``; `` `git tag <name>` creates a tag ``
- `` `git config <sub>` changes configuration ``; `` `git config` with that option changes configuration ``;
  `` `git config <key> <value>` changes configuration ``
- `` `git remote <sub>` changes the remotes ``; `` `git symbolic-ref <name> <ref>` moves a ref ``
- `` `git apply` changes the working tree; only `--check`, `--stat`, `--numstat` and `--summary` read ``
- `` `git format-patch` writes files into the checkout; use `--stdout` ``
- `` `git fetch --update-head-ok` can move the checked-out branch ``; `` `git fetch` into `<dst>` writes a local
  branch; fetch without a destination (`git fetch <remote> pull/<n>/head`) and read FETCH_HEAD or the commit id ``
- `` `gh pr checkout` checks the pull request's branch out in this checkout ``

The git guard and the agent-name check store nothing, write nothing, need no network and raise no alerts; the finder
check's one file is described in its own section.

## Limits

- It guards git, not every write. A `rm`, a redirection or the Write tool aimed at the checkout is outside it; the
  agents' instructions cover those.
- A git or gh alias (`git co`, `gh co`) is not resolved, and a script that runs git inside is not read. Deliberate
  evasion is out of scope: this catches honest mistakes, which is what the author's test runs showed.
- Of gh, it refuses only `gh pr checkout`. Posting with gh is the instructions' business, not this guard's.
- In the copied install it needs the skill folder in `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/pr-review/` or the
  project's `.claude/skills/pr-review/`; a skill folder anywhere else is not found, and the agents' git and gh commands
  are refused.
- It knows the agents by name. When a review falls back to general-purpose agents (the skill's agents are not
  installed, or the plugin's names do not match), no agent carries these names, and the guard is off for them; their
  instructions still forbid changing the checkout.
- Claude Code starts the hook only for commands its `if` filters match. `Bash(git *)` alone did not start it for
  `/usr/bin/git checkout ...`, which then ran; the second handler, `Bash(*/git *)`, covers a path to git. When Claude
  Code cannot split a command, it starts the hook anyway.

## The agent-name check (plugin form only)

Installed as a plugin, the skill's agents are `pr-review:pr-review-finder` and `pr-review:pr-review-refuter`. The
reviewer's instructions say so (`references/agents.md`), and in the author's test runs it still started its agents by
their bare names now and then: before this hook, both agents in 2 runs over four test rounds of 24 runs each after the
instructions said so; with it, the finder in 3 of one round's 24 runs, each refused and retried with the scoped name. A
bare name starts another copy of the agent, such as an older one left in `~/.claude/agents/`, whose instructions and
guard may differ; with no such copy, the call fails and the review falls back to a general-purpose agent, which the git
guard does not know by name. `hooks.json` therefore also runs `agent-names.py` before every Agent call in the session:

```
 Agent call  -- caller's agent_type is pr-review:pr-review, and subagent_type is a bare
                pr-review-finder or pr-review-refuter? --
      | no                                                     | yes
      v                                                        v
 allow (prints nothing)              deny: "this review runs as the plugin agent `pr-review:pr-review`, so start
                                     `pr-review:pr-review-finder` ... Retry the same call with that subagent_type."
```

Every other Agent call passes: your own session's, other agents', the scoped names, and every call in a copied
install, where the bare names are the right ones (that install does not run this hook at all). It costs one Python
start per Agent call in the session while the plugin is installed. Bad input or arguments exit 1, a hook failure
Claude Code shows and then runs the call anyway. Tests: `python3 -I test_agent_names.py`, 8 tests on 2026-12-05, all
passing; breaking it in six ways (allowing everything, refusing every type, any caller, any `<prefix>:pr-review`
caller, dropping the scope from the message, ignoring the arguments) made them fail each time. Probed in Claude Code
2.1.331 with a stand-in plugin: the forked reviewer's bare `pr-review-finder` was refused with the message above, its
retry with `pr-review:pr-review-finder` ran, and the main session's own bare call ran.

## The finder check

The reviewer's instructions make its finder and refuter agents steps of the review, to be skipped only for `--quick`, a
saved diff or no Agent tool, and never to save time or tokens. In the author's test runs a reviewer still skipped both
now and then (2 of one round's 24 runs, each giving cost as the reason). `finder-check.py` turns that rule into a check
at the one moment it can be judged: when the reviewer is about to finish.

```
 the reviewer starts an agent   -- PreToolUse, Agent -->   finder-check.py mark
      caller is the reviewer, and the call is for its finder (or general-purpose given the finder's file)?
        yes: create <temp>/pr-review-finder-check/<session>-<agent id>        no: nothing
      (it never refuses a call and prints nothing)

 the reviewer is about to finish   -- SubagentStop -->   finder-check.py check
      caller is the reviewer?  -- no -->  finish (prints nothing)
        | yes
      its marker exists?  -- yes -->  finish (the marker stays)
        | no
      stop_hook_active (sent back once already)?  -- yes -->  finish
        | no
      write the marker (so it is sent back once at most), then
      block: "this review started no finder agent. If the arguments said --quick, the target is a saved diff,
              the Agent tool is not available to you, or you stopped before step 9 (nothing to review, no PR
              found, several PRs match, no gh and no saved diff, or a task message that is not the pr-review
              skill), say which ...
              Otherwise do steps 9 and 13 now ...; never skip them to save time or tokens. Either way, end
              by giving your whole report or stop message again: only your last message is returned."
```

It is wired as the git guard is. In a copied install the reviewer's own agent file
([pr-review.md](../agents/pr-review.md)) carries a `PreToolUse` hook for the Agent tool (`mark`) and a `Stop` hook
(`check`; Claude Code runs an agent file's `Stop` hook as `SubagentStop`), each finding the script the way the git
guard's command does; they run only while the reviewer runs. In the plugin form `hooks.json` declares both for the
session with `--plugin pr-review`, and they let every other agent through. The reviewer is `pr-review` in a copied
install and `pr-review:pr-review` in the plugin form, and its finder `pr-review-finder` or `pr-review:pr-review-finder`
likewise. When the finder agent is not installed, the reviewer starts `general-purpose` with a task message whose
first line points at `pr-review-finder.md` (`references/agents.md`), and that call counts too. In the plugin form a
bare `pr-review-finder` from the reviewer leaves no marker, since the agent-name check refuses that call. With both
forms installed, each checks only its own reviewer.

What it writes: one empty file per review that called for its finder or was sent back, in `pr-review-finder-check/`
under the temporary folder Python's `tempfile.gettempdir()` gives (`$TMPDIR`, else `$TEMP` or `$TMP`, else `/tmp`,
`/var/tmp` or `/usr/tmp`, else the working folder), named `<session id>-<agent id>` with every character other than
letters, digits, `-` and `_` replaced by `_` (session `s 1/../x` and agent `a.b` give `s_1____x-a_b`), so an id cannot
lead out of that folder. It is written when the reviewer makes the call: a
`PreToolUse` hook runs before Claude Code's permission check, so a finder call that is then refused still counts (seen
with the auto-mode classifier in the copied-form probe below; Claude Code's hooks documentation says `PreToolUse` runs
before every tool call, whether or not it needs permission, so a permission rule's refusal should count too); the
reviewer reports that agent as failed (`references/agents.md`). The check writes the file too when it sends a reviewer
back, and never deletes it, so a reviewer is sent back at most once, even if it is continued after it finished; nothing
in the skill deletes these files, and nothing watches the folder: it grows by one empty file per review. It reads no
transcript: a headless run with `--no-session-persistence` writes none for
the hook to read, and the marker works either way.

What it costs: one Python start when the reviewer starts an agent and one when it finishes; in the plugin form also
one for every other Agent call and every other finishing agent in the session, which pass straight through. The hook
cannot see the review's arguments, so a `--quick` review, a saved diff, a run without the Agent tool, and a review
that stopped before step 9 (nothing to review, no PR found, several PRs match, no `gh` and no saved diff) are sent
back once too; the reviewer then says which applies and gives its report or stop message again, one more turn.

What can go wrong, and what you see:

| What happens | What you see |
| --- | --- |
| A full review is about to finish without having started its finder | The reviewer gets the block reason above as its next instruction, starts the finder and refuters and updates the report, or says why it may not; either way it gives its whole report again, since only its last message is returned, and its next stop finishes. |
| The hook input is not JSON, or not an object; or the arguments are not `mark` or `check`, with an optional `--plugin <name>` | Exit 1 with the reason on stderr: a hook failure Claude Code shows and then goes on from, so a broken check never stops a review from finishing. |
| `finder-check.py` is missing in a copied install | Both agent-file hooks exit 1 with "pr-review finder check: hooks/finder-check.py is in neither <config folder>/skills/pr-review nor the project .claude/skills/pr-review; install the whole skill folder", and the review finishes unchecked. |
| The hook input has no session or agent id | No marker is written, and the reviewer finishes unchecked. |
| The marker cannot be written (the marker folder is read-only, or a file sits where it goes; a `$TMPDIR` that cannot be used makes Python fall back to `/tmp` instead) | `mark` exits 1 with "pr-review finder check: cannot write the marker <path> (<reason>)", a hook error Claude Code shows and goes on from; the review is then sent back once even though it called for its finder (the check still sends it back once only, through `stop_hook_active`). When `check` sends a reviewer back and cannot write the marker, it says nothing and sends it back anyway; the next stop still finishes through `stop_hook_active`, but a reviewer continued after it finished would be sent back again. |

Tests: `python3 -I test_finder_check.py`, 19 tests on 2026-12-06, all passing, each with a temporary folder of its own
as `TMPDIR`. They send back a reviewer that started no finder (copied and plugin names, a marker left by another
reviewer or session, a refuter alone, `general-purpose` on another file, a marker that cannot be written, a bare finder
in the plugin form), let everything else finish (a review that called for its finder, stopping twice, the
`general-purpose` fallback finder, a reviewer continued after being sent back, the second stop, other agents, the copied
reviewer under the plugin hook, other callers and types, missing ids, ids that try to leave the marker folder), and
check bad input and arguments. Breaking it in eleven ways (always finishing, ignoring `stop_hook_active`, any caller,
any finder name, one marker per session, deleting the marker when the review finishes, not counting the fallback,
counting any `general-purpose` call, finding the finder's file anywhere in the task message, ignoring a marker that
cannot be written, and writing no marker when sending a reviewer back) made them fail each time. The agent-file commands
were run under sh and zsh with an empty environment: sent back with no marker, finished after `mark`, and exit 1 with
the message above when the script was missing.

Probed in Claude Code 2.1.331 with a stand-in plugin and stand-in agents. In the plugin form the forked reviewer's
stop reached `SubagentStop` with the plugin-scoped `agent_type`, `stop_hook_active` false, its `agent_id` and
`last_assistant_message` (an earlier run, where the fork ran as `general-purpose`, also showed `agent_transcript_path`);
a "block" decision sent it back, it started the agent the reason named (a `PreToolUse` from the same `agent_id`), and
its next stop came with `stop_hook_active` true and finished. In the copied form, definitions passed with `--agents`
ran the agent's `Stop` hook as `SubagentStop` with the bare `agent_type`, and the block sent it back the same way;
there the `PreToolUse` hook ran for the agent it then called, but the auto-mode classifier refused that call, so the
agent never started, and the run returned only the message the reviewer wrote after the block. With
`--no-session-persistence` the transcript file the hook is given was not written. Not probed: agent files in
`~/.claude/agents/`, which the git guard's probes did not cover either.

## Tests

The three test files are plain `unittest` scripts: they need nothing beyond Python's standard library (no pytest), and
each finds the script it tests next to itself, so it runs from any folder.

`python3 -I test_git_guard.py` runs the script as Claude Code would, with the hook JSON on stdin, over 82 commands
that must be refused and 80 that must pass, the names of all three agents bare and with the plugin's prefix, another
plugin's agents with the same names, other agents and the main session, and bad input and arguments. Nothing touches
a repository. On 2026-12-05 with Python 3.14: 13 tests, all passing, in about 9 seconds. Breaking the guard in twenty
ways made the tests fail each time: refusing nothing, refusing everything, and dropping each of process substitution,
here-documents, `$(...)`, wrappers, `sh -c`, the agent check, the hooks-off check, the fetch destination check, the
branch check, the config check, gh, comments, the plugin-prefix check (both ways), the unreadable-command rule (both
ways), gh's `--repo` option and the argument check.

Checked in Claude Code 2.1.331 with stand-in agents that carry the real names and run what they are told: in the
plugin form (`--plugin-dir`), the hook saw `agent_type` `pr-review:pr-review` in the forked skill and
`pr-review:pr-review-finder` in the finder it started, refused `git checkout` in both, allowed the reads and the
hooks-off worktree, and left the main session's own `git checkout` alone; plugin agent files that carry the
frontmatter hook loaded, and that hook stayed off. With only the `Bash(git *)` handler, the finder's
`/usr/bin/git checkout -q feature` ran; with the `Bash(*/git *)` handler added, it was refused. A second plugin probe
with the four handlers and `--plugin pr-review` refused `gh pr checkout 1` in the forked skill and in the finder,
refused `git checkout` and `/usr/bin/git checkout`, ran `git log -1 --oneline  # don't page`, and left the main
session's own `gh pr checkout 1` alone; the branch did not move. In the copied form, definitions passed with `--agents`
ran their frontmatter hooks: the hooks saw `pr-review` and `pr-review-finder`, the shell command found the script
under the project's `.claude/skills/pr-review/`, and refused `git checkout` in both. That files in `~/.claude/agents/`
run their hooks the same way, and the config-folder search path, were not probed in Claude Code; the shell command
itself was run under sh and zsh with the script in the config folder, under `$HOME/.claude`, in the project, and in
none of them (the last exits 2 with the message above).

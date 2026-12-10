#!/usr/bin/env python3
"""Refuse git commands that would change the checkout a pr-review agent is reviewing.

A Claude Code PreToolUse hook for the Bash tool. Claude Code sends the hook's JSON on stdin; this reads the shell
command in it, finds every git call (after `&&`, `;` and `|`, inside `$(...)` and backticks, behind `env`, `xargs`
or `timeout`, and inside `sh -c '...'` or `eval`), and refuses the ones that move HEAD, the index, a branch or the
working tree, or that push; it refuses `gh pr checkout` too, which runs git checkout. Reads are allowed: show, diff,
log, grep, blame, merge-base, ls-files, fetch into FETCH_HEAD or a remote-tracking ref, and a temporary worktree made
with git hooks off.

It acts only for the pr-review agents: it checks the hook's `agent_type`, which must be `pr-review`,
`pr-review-finder` or `pr-review-refuter`, bare (an agent file in ~/.claude/agents), or with the prefix of the plugin
named by `--plugin` (`pr-review:pr-review`). Every other agent, and the main session, is left alone, so the same
script serves a plugin's hooks.json, which runs for every git command in the session, and an agent file's own hook.

Usage: git-guard.py [--plugin <plugin-name>]    (reads the hook JSON on stdin)
Exits 0. To refuse, it prints a PreToolUse "deny" decision with the reason on stdout, which Claude Code shows to the
agent; to allow, it prints nothing. Exits 1, with the reason on stderr, if the input is not hook JSON or the
arguments are wrong.
"""
import json
import os
import re
import sys

AGENTS = {'pr-review', 'pr-review-finder', 'pr-review-refuter'}

# Commands that run the command after them: `env git ...`, `xargs -n1 git ...`, `timeout 30 git ...`.
# For each, its options whose value is the next word.
WRAPPERS = {
    'env': {'-u', '-C'}, 'command': set(), 'builtin': set(), 'exec': set(), 'nohup': set(), 'time': set(),
    'caffeinate': set(), 'nice': {'-n'}, 'stdbuf': {'-i', '-o', '-e'}, 'timeout': {'-s', '-k'},
    'gtimeout': {'-s', '-k'}, 'xargs': {'-n', '-L', '-P', '-s', '-I', '-E', '-d', '-a'},
    'sudo': {'-u', '-g', '-C', '-h', '-p', '-U', '-r', '-t'},
}
SHELLS = {'sh', 'bash', 'zsh', 'dash', 'ksh'}
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=')
NUMBER_OR_DURATION = re.compile(r'^\d+(\.\d+)?[smhd]?$')

# git's own options before the subcommand that take the next word as their value.
GIT_VALUE_OPTIONS = {'-C', '-c', '--git-dir', '--work-tree', '--namespace', '--super-prefix', '--config-env',
                     '--list-cmds', '--attr-source'}

# Subcommands that change HEAD, the index, a branch, the working tree or the object store, or publish.
ALWAYS_REFUSED = {
    'checkout', 'switch', 'reset', 'restore', 'commit', 'add', 'rm', 'mv', 'rebase', 'merge', 'cherry-pick',
    'revert', 'am', 'clean', 'pull', 'push', 'read-tree', 'checkout-index', 'update-index', 'update-ref', 'bisect',
    'sparse-checkout', 'filter-branch', 'filter-repo', 'replace', 'gc', 'prune', 'repack', 'maintenance',
    'pack-refs', 'mergetool', 'stage', 'rerere', 'fast-import', 'commit-tree', 'mktree', 'citool', 'gui',
}

GUARD_HINT = ('the pr-review agents only read the checkout under review. Read the head with `git show <sha>:<path>` '
              'or `git grep <pattern> <sha>`, or search it in a temporary worktree made with '
              '`git -c core.hooksPath=/dev/null worktree add --detach <temp-folder> <sha>`.')


class Unreadable(Exception):
    """The command could not be split the way a shell would split it."""


# ---------------------------------------------------------------------------------------------------- the lexer

def _matching_paren(s, i):
    """Index of the `)` closing the `(` at s[i], skipping quoted text."""
    depth, quote = 0, None
    while i < len(s):
        c = s[i]
        if quote:
            if c == '\\' and quote == '"':
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in '\'"':
            quote = c
        elif c == '\\':
            i += 2
            continue
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise Unreadable('unclosed $(')


def _closing_backtick(s, i):
    while i < len(s):
        if s[i] == '\\':
            i += 2
            continue
        if s[i] == '`':
            return i
        i += 1
    raise Unreadable('unclosed backtick')


def lex(s):
    """Split a shell command into simple commands (lists of words) and the inner commands of `$(...)` and
    backticks found outside single quotes. Redirections and their targets are dropped; a here-document's body and
    a `#` comment are skipped."""
    segments, inner, words = [], [], []
    word = None
    i, n = 0, len(s)
    heredocs = []

    def flush():
        nonlocal word
        if word is not None:
            words.append(word)
            word = None

    def end_segment():
        nonlocal words
        flush()
        if words:
            segments.append(words)
        words = []

    while i < n:
        c = s[i]
        if c == "'":
            j = s.find("'", i + 1)
            if j < 0:
                raise Unreadable('unclosed single quote')
            word = (word or '') + s[i + 1:j]
            i = j + 1
        elif c == '"':
            i += 1
            buf = ''
            while True:
                if i >= n:
                    raise Unreadable('unclosed double quote')
                c = s[i]
                if c == '\\' and i + 1 < n:
                    buf += s[i + 1] if s[i + 1] in '"\\$`\n' else s[i:i + 2]
                    i += 2
                elif c == '"':
                    i += 1
                    break
                elif s.startswith('$(', i):
                    j = _matching_paren(s, i + 1)
                    inner.append(s[i + 2:j])
                    buf += s[i:j + 1]
                    i = j + 1
                elif c == '`':
                    j = _closing_backtick(s, i + 1)
                    inner.append(s[i + 1:j])
                    buf += s[i:j + 1]
                    i = j + 1
                else:
                    buf += c
                    i += 1
            word = (word or '') + buf
        elif c == '\\':
            if i + 1 < n and s[i + 1] != '\n':
                word = (word or '') + s[i + 1]
            i += 2
        elif s.startswith('$(', i):
            j = _matching_paren(s, i + 1)
            inner.append(s[i + 2:j])
            word = (word or '') + s[i:j + 1]
            i = j + 1
        elif c == '`':
            j = _closing_backtick(s, i + 1)
            inner.append(s[i + 1:j])
            word = (word or '') + s[i:j + 1]
            i = j + 1
        elif c == '#' and word is None:
            # A comment runs to the end of the line; quotes in it mean nothing.
            j = s.find('\n', i)
            i = n if j < 0 else j
        elif c in ' \t':
            flush()
            i += 1
        elif c == '\n':
            end_segment()
            i += 1
            while heredocs:
                # Skip a here-document's body: every line up to its delimiter.
                delimiter = heredocs.pop(0)
                while i < n:
                    j = s.find('\n', i)
                    line = s[i:] if j < 0 else s[i:j]
                    i = n if j < 0 else j + 1
                    if line.strip() == delimiter:
                        break
        elif c in ';&|(){}':
            if c in '{}' and (word is not None or (i + 1 < n and s[i + 1] not in ' \t\n;')):
                word = (word or '') + c  # a brace inside a word, such as {} or a{b}
                i += 1
                continue
            end_segment()
            i += 1
        elif c in '<>' and i + 1 < n and s[i + 1] == '(':
            # Process substitution, <(...) or >(...): its command runs too.
            j = _matching_paren(s, i + 1)
            inner.append(s[i + 2:j])
            word = (word or '') + s[i:j + 1]
            i = j + 1
        elif c in '<>':
            # A redirection: drop a file-descriptor number before it, the operator, and its target word.
            if word is not None and word.isdigit():
                word = None
            flush()
            j = i
            while j < n and s[j] in '<>&|-':
                j += 1
            operator = s[i:j]
            i = j
            if operator.endswith('&') and i < n and (s[i].isdigit() or s[i] == '-'):
                while i < n and (s[i].isdigit() or s[i] == '-'):
                    i += 1
                continue
            while i < n and s[i] in ' \t':
                i += 1
            target, i = _read_word(s, i)
            if operator in ('<<', '<<-'):
                heredocs.append(target)
        else:
            word = (word or '') + c
            i += 1
    end_segment()
    return segments, inner


def _read_word(s, i):
    """Read one word starting at s[i] (for a redirection target); return it unquoted and the index after it."""
    start = i
    out = ''
    while i < len(s) and s[i] not in ' \t\n;&|()<>':
        c = s[i]
        if c in '\'"':
            j = s.find(c, i + 1)
            if j < 0:
                raise Unreadable('unclosed quote')
            out += s[i + 1:j]
            i = j + 1
        else:
            out += c
            i += 1
    if i == start:
        raise Unreadable('a redirection with no target')
    return out, i


# ---------------------------------------------------------------------------------------------- finding git calls

def git_calls(command, depth=0):
    """Yield (tool, argument list after it) for every `git` and `gh` call in a shell command."""
    if depth > 8:
        raise Unreadable('nested too deeply')
    segments, inner = lex(command)
    for text in inner:
        yield from git_calls(text, depth + 1)
    for words in segments:
        yield from _calls_in_simple_command(words, depth)


def _calls_in_simple_command(words, depth):
    i = 0
    while i < len(words):
        word = words[i]
        base = os.path.basename(word)
        if ASSIGNMENT.match(word) or word in ('!', 'then', 'do', 'else', 'elif', 'if', 'while', 'until'):
            i += 1
        elif base in WRAPPERS:
            value_options = WRAPPERS[base]
            i += 1
            while i < len(words) and (words[i].startswith('-') or NUMBER_OR_DURATION.match(words[i])
                                      or ASSIGNMENT.match(words[i]) or words[i] == '{}'):
                i += 2 if words[i] in value_options else 1
        else:
            break
    if i >= len(words):
        return
    base = os.path.basename(words[i])
    rest = words[i + 1:]
    if base in ('git', 'gh'):
        yield base, rest
    elif base in SHELLS:
        for k, word in enumerate(rest):
            if re.match(r'^-[a-zA-Z]*c[a-zA-Z]*$', word) and k + 1 < len(rest):
                yield from git_calls(rest[k + 1], depth + 1)
                break
    elif base == 'eval' and rest:
        yield from git_calls(' '.join(rest), depth + 1)


# ------------------------------------------------------------------------------------------------- the decision

def split_git_args(args):
    """Return (subcommand, its arguments, whether git hooks are off) from the words after `git`."""
    hooks_off = False
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == '-c' and i + 1 < len(args):
            key, _, value = args[i + 1].partition('=')
            if key.strip().lower() == 'core.hookspath' and value.strip() == '/dev/null':
                hooks_off = True
            i += 2
        elif arg in GIT_VALUE_OPTIONS:
            i += 2
        elif arg.startswith('-'):
            i += 1
        else:
            return arg, args[i + 1:], hooks_off
    return None, [], hooks_off


def _positionals(args, value_options=()):
    out, i = [], 0
    while i < len(args):
        arg = args[i]
        if arg == '--':
            out.extend(args[i + 1:])
            break
        if arg in value_options:
            i += 2
            continue
        if not arg.startswith('-'):
            out.append(arg)
        i += 1
    return out


def _has(args, *flags):
    return any(a in flags or any(a.startswith(f + '=') for f in flags if f.startswith('--')) for a in args)


def refusal(args):
    """The reason a git call is refused, or None if it only reads."""
    sub, rest, hooks_off = split_git_args(args)
    if sub is None:
        return None
    if sub in ALWAYS_REFUSED:
        return f'`git {sub}` changes the checkout, a branch or the repository'
    first = next((a for a in rest if not a.startswith('-')), None)
    if sub == 'stash' and first not in ('list', 'show'):
        return '`git stash` changes the working tree; only `git stash list` and `git stash show` read'
    if sub == 'notes' and first not in (None, 'list', 'show'):
        return f'`git notes {first}` writes notes'
    if sub == 'submodule' and first not in (None, 'status', 'summary'):
        return f'`git submodule {first}` changes submodules'
    if sub == 'reflog' and first in ('expire', 'delete'):
        return f'`git reflog {first}` deletes history'
    if sub == 'worktree':
        if first == 'add':
            if _has(rest, '-b', '-B', '--orphan'):
                return 'a worktree for the review must not create a branch'
            if not _has(rest, '--detach', '-d'):
                return 'a worktree for the review must be detached (`--detach`), so no branch is checked out in it'
            if not hooks_off and not _has(rest, '--no-checkout'):
                return ("creating a worktree runs the repository's post-checkout hook in the PR's files; turn hooks "
                        'off with `git -c core.hooksPath=/dev/null worktree add ...`')
        elif first in ('move', 'repair'):
            return f'`git worktree {first}` changes other worktrees'
        return None
    if sub == 'branch':
        if _has(rest, '-d', '-D', '--delete', '-m', '-M', '--move', '-c', '-C', '--copy', '-f', '--force', '-u',
                '--set-upstream-to', '--unset-upstream', '--edit-description', '-t', '--track', '--no-track',
                '--create-reflog', '--set-upstream'):
            return '`git branch` with that option changes a branch'
        listing = _has(rest, '-l', '--list', '--contains', '--no-contains', '--merged', '--no-merged', '--points-at')
        if not listing and _positionals(rest, ('--format', '--sort', '--color', '--column', '--abbrev')):
            return '`git branch <name>` creates a branch'
        return None
    if sub == 'tag':
        if _has(rest, '-a', '--annotate', '-s', '--sign', '-u', '--local-user', '-f', '--force', '-d', '--delete',
                '-m', '--message', '-F', '--file', '-e', '--edit', '--create-reflog'):
            return '`git tag` with that option creates or deletes a tag'
        listing = _has(rest, '-l', '--list', '--contains', '--no-contains', '--merged', '--no-merged',
                       '--points-at', '-v', '--verify') or any(re.match(r'^-n\d*$', a) for a in rest)
        if not listing and _positionals(rest, ('--format', '--sort', '--color', '--column')):
            return '`git tag <name>` creates a tag'
        return None
    if sub == 'config':
        if first in ('set', 'unset', 'rename-section', 'remove-section', 'edit'):
            return f'`git config {first}` changes configuration'
        if _has(rest, '--unset', '--unset-all', '--add', '--replace-all', '--rename-section', '--remove-section',
                '-e', '--edit'):
            return '`git config` with that option changes configuration'
        reading = first in ('get', 'list') or _has(rest, '--get', '--get-all', '--get-regexp', '--get-urlmatch',
                                                    '--get-color', '--get-colorbool', '-l', '--list')
        positionals = _positionals(rest, ('-f', '--file', '--blob', '--type', '--default', '--comment'))
        if not reading and len(positionals) >= 2:
            return '`git config <key> <value>` changes configuration'
        return None
    if sub == 'remote' and first in ('add', 'remove', 'rm', 'rename', 'set-url', 'set-head', 'set-branches', 'prune'):
        return f'`git remote {first}` changes the remotes'
    if sub == 'symbolic-ref':
        if _has(rest, '-d', '--delete') or len(_positionals(rest, ('-m',))) >= 2:
            return '`git symbolic-ref <name> <ref>` moves a ref'
        return None
    if sub == 'apply':
        if _has(rest, '--apply', '--index', '--cached', '--3way', '-3', '--intent-to-add', '-N') or not _has(
                rest, '--check', '--stat', '--numstat', '--summary'):
            return '`git apply` changes the working tree; only `--check`, `--stat`, `--numstat` and `--summary` read'
        return None
    if sub == 'format-patch' and not _has(rest, '--stdout'):
        return '`git format-patch` writes files into the checkout; use `--stdout`'
    if sub == 'fetch':
        if _has(rest, '--update-head-ok', '-u'):
            return '`git fetch --update-head-ok` can move the checked-out branch'
        for spec in _positionals(rest, ('--depth', '--deepen', '--shallow-since', '--shallow-exclude', '-j',
                                        '--jobs', '--upload-pack', '--negotiation-tip', '--refmap', '-o',
                                        '--server-option', '--recurse-submodules-default')):
            source, colon, destination = spec.lstrip('+').partition(':')
            if colon and destination and not destination.startswith(('refs/remotes/', 'refs/tags/')):
                return (f'`git fetch` into `{destination}` writes a local branch; fetch without a destination '
                        '(`git fetch <remote> pull/<n>/head`) and read FETCH_HEAD or the commit id')
        return None
    return None


def gh_refusal(args):
    """The reason a gh call is refused, or None. Only `gh pr checkout` changes the checkout."""
    if _positionals(args, ('-R', '--repo', '--hostname'))[:2] == ['pr', 'checkout']:
        return "`gh pr checkout` checks the pull request's branch out in this checkout"
    return None


def decide(command):
    """The first refusal reason among the git and gh calls in a shell command, or None."""
    for tool, args in git_calls(command):
        reason = refusal(args) if tool == 'git' else gh_refusal(args)
        if reason:
            return reason
    return None


MENTIONS_GIT = re.compile(r'(?<![A-Za-z0-9_.-])(git|gh)(?![A-Za-z0-9_-])')


def our_agent(agent, plugin):
    """Whether the hook's agent_type names one of the three agents: bare, or with this plugin's prefix."""
    prefix, colon, name = agent.rpartition(':')
    return name in AGENTS and (not colon or (plugin is not None and prefix == plugin))


def main(argv):
    plugin = None
    if argv[:1] == ['--plugin'] and len(argv) == 2 and argv[1]:
        plugin = argv[1]
    elif argv:
        print('pr-review git guard: usage: git-guard.py [--plugin <plugin-name>]', file=sys.stderr)
        return 1
    try:
        event = json.load(sys.stdin)
    except (ValueError, UnicodeDecodeError) as exc:
        print(f'pr-review git guard: the hook input is not JSON ({exc})', file=sys.stderr)
        return 1
    if not isinstance(event, dict):
        print('pr-review git guard: the hook input is not a JSON object', file=sys.stderr)
        return 1
    if not our_agent(str(event.get('agent_type') or ''), plugin):
        return 0
    tool_input = event.get('tool_input')
    command = tool_input.get('command') if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        return 0
    try:
        reason = decide(command)
        message = f'pr-review git guard: refused: {reason}; {GUARD_HINT}' if reason else None
    except Unreadable as exc:
        # Claude Code starts the hook for a command it cannot split, whatever it runs; refuse only if git may be in it.
        message = None if not MENTIONS_GIT.search(command) else (
            f'pr-review git guard: refused, the command could not be read ({exc}); write it more simply. '
            + GUARD_HINT)
    if message:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                                 'permissionDecisionReason': message}}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

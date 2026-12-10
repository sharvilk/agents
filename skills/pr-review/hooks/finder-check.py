#!/usr/bin/env python3
"""Send a full pr-review back, once, when it is about to finish without having started its finder.

Two Claude Code hooks share this script:
- `mark`, a PreToolUse hook for the Agent tool: when the pr-review reviewer calls for its finder (by the finder's
  name, or `general-purpose` with a task message whose first line names `pr-review-finder.md`, the fallback when the
  finder is not installed), it writes an empty marker file named for the session and the reviewer's agent id, in
  `pr-review-finder-check/` under the system temporary folder. PreToolUse runs before Claude Code's permission check,
  so a call that is then refused still counts. It never refuses a call and prints nothing.
- `check`, a SubagentStop hook (a `Stop` hook in the reviewer's agent file becomes one): when the reviewer is about to
  finish, it lets it finish if the marker is there, and leaves the marker. With no marker it writes one and prints a
  "block" decision whose reason tells the reviewer to start its finder and refuters, or to say why it may not
  (`--quick`, a saved diff, no Agent tool, or a review that stopped before step 9), and then to give its whole report
  again, since only its last message is returned. So a reviewer is sent back at most once, even if it is continued
  later; Claude Code also sets `stop_hook_active` on the stop after a block, and that stop always finishes.

The reviewer is `pr-review` in a copied install, or `<plugin>:pr-review` with `--plugin <plugin>` in the plugin form;
its finder is `pr-review-finder` or `<plugin>:pr-review-finder` likewise. Every other agent passes untouched.

Usage: finder-check.py mark|check [--plugin <plugin-name>]    (reads the hook JSON on stdin)
Exits 0. Exits 1, with the reason on stderr, if the input is not hook JSON, the arguments are wrong, or the marker
cannot be written; Claude Code then shows a hook error and goes on, so a broken check never stops a review from
finishing.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

USAGE = 'pr-review finder check: usage: finder-check.py mark|check [--plugin <plugin-name>]'


def marker(event):
    session, agent = event.get('session_id'), event.get('agent_id')
    if not isinstance(session, str) or not isinstance(agent, str) or not session or not agent:
        return None
    name = re.sub(r'[^A-Za-z0-9_-]', '_', f'{session}-{agent}')
    return Path(tempfile.gettempdir()) / 'pr-review-finder-check' / name


def calls_finder(tool_input, prefix):
    if not isinstance(tool_input, dict):
        return False
    requested, prompt = tool_input.get('subagent_type'), tool_input.get('prompt')
    if requested == f'{prefix}pr-review-finder':
        return True
    return requested == 'general-purpose' and isinstance(prompt, str) and \
        'pr-review-finder.md' in prompt.lstrip().split('\n', 1)[0]


def main(argv):
    if not argv or argv[0] not in ('mark', 'check') or len(argv) not in (1, 3) or \
            (len(argv) == 3 and (argv[1] != '--plugin' or not argv[2])):
        print(USAGE, file=sys.stderr)
        return 1
    mode, plugin = argv[0], (argv[2] if len(argv) == 3 else None)
    prefix = f'{plugin}:' if plugin else ''
    try:
        event = json.load(sys.stdin)
    except (ValueError, UnicodeDecodeError) as exc:
        print(f'pr-review finder check: the hook input is not JSON ({exc})', file=sys.stderr)
        return 1
    if not isinstance(event, dict):
        print('pr-review finder check: the hook input is not a JSON object', file=sys.stderr)
        return 1
    if event.get('agent_type') != f'{prefix}pr-review':
        return 0
    path = marker(event)
    if mode == 'mark':
        if path is not None and calls_finder(event.get('tool_input'), prefix):
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            except OSError as exc:
                print(f'pr-review finder check: cannot write the marker {path} ({exc})', file=sys.stderr)
                return 1
        return 0
    if path is None or path.exists() or event.get('stop_hook_active'):
        return 0
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    except OSError:
        pass
    finder = f'{prefix}pr-review-finder'
    reason = (f'pr-review finder check: this review started no finder agent. If the arguments said --quick, the '
              f'target is a saved diff, the Agent tool is not available to you, or you stopped before step 9 as your '
              f'instructions say (nothing to review, no PR found, several PRs match, no gh and no saved diff, or a '
              f'task message that is not the pr-review skill), say which in "How it was checked" or in your stop '
              f'message. Otherwise do steps 9 and 13 now: start `{finder}` as references/agents.md says, then the '
              f'refuters, and update the report; never skip them to save time or tokens. Either way, end by giving '
              f'your whole report or stop message again: only your last message is returned.')
    print(json.dumps({'decision': 'block', 'reason': reason}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

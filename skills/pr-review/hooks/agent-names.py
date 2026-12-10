#!/usr/bin/env python3
"""Refuse a bare agent name when the plugin's pr-review agent starts its finder or refuter.

A Claude Code PreToolUse hook for the Agent tool, declared only in the plugin's hooks.json. Installed as a plugin,
the skill's agents are `<plugin>:pr-review-finder` and `<plugin>:pr-review-refuter`. A bare `pr-review-finder`
starts another copy (an older one in ~/.claude/agents, say) or, if there is none, no agent at all, and the review then
falls back to a general-purpose agent. So when the caller is `<plugin>:pr-review` and the requested type is a bare
name of one of the skill's agents, this refuses the call and names the scoped type to use instead.

Usage: agent-names.py --plugin <plugin-name>    (reads the hook JSON on stdin)
Exits 0. To refuse, it prints a PreToolUse "deny" decision with the reason on stdout; to allow, it prints nothing.
Exits 1, with the reason on stderr, if the input is not hook JSON or the arguments are wrong.
"""
import json
import sys

STARTED = {'pr-review-finder', 'pr-review-refuter'}


def main(argv):
    if len(argv) != 2 or argv[0] != '--plugin' or not argv[1]:
        print('pr-review agent names: usage: agent-names.py --plugin <plugin-name>', file=sys.stderr)
        return 1
    plugin = argv[1]
    try:
        event = json.load(sys.stdin)
    except (ValueError, UnicodeDecodeError) as exc:
        print(f'pr-review agent names: the hook input is not JSON ({exc})', file=sys.stderr)
        return 1
    if not isinstance(event, dict):
        print('pr-review agent names: the hook input is not a JSON object', file=sys.stderr)
        return 1
    if str(event.get('agent_type') or '') != f'{plugin}:pr-review':
        return 0
    tool_input = event.get('tool_input')
    requested = tool_input.get('subagent_type') if isinstance(tool_input, dict) else None
    if not isinstance(requested, str) or requested not in STARTED:
        return 0
    message = (f'pr-review agent names: refused: this review runs as the plugin agent `{plugin}:pr-review`, so start '
               f'`{plugin}:{requested}`; the bare `{requested}` is another copy of the agent, or none. Retry the same '
               'call with that subagent_type.')
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                             'permissionDecisionReason': message}}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

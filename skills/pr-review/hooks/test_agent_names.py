"""Tests for agent-names.py, both ways: the bare names it must refuse from the plugin's reviewer, and every other
Agent call, which must pass. Each test runs the script as Claude Code would, with the hook JSON on stdin.
Run: python3 -I test_agent_names.py"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'agent-names.py'


def run(subagent_type, caller='pr-review:pr-review', args=('--plugin', 'pr-review'), raw=None):
    event = {'hook_event_name': 'PreToolUse', 'tool_name': 'Agent', 'session_id': 's',
             'tool_input': {'subagent_type': subagent_type, 'description': 'x', 'prompt': 'y'}}
    if caller is not None:
        event['agent_type'] = caller
        event['agent_id'] = 'agent-1'
    done = subprocess.run([sys.executable, '-I', str(SCRIPT), *args], input=raw if raw is not None else
                          json.dumps(event), capture_output=True, text=True, timeout=30)
    if done.returncode != 0:
        return done.returncode, done.stderr
    if not done.stdout.strip():
        return 0, done.stderr
    decision = json.loads(done.stdout)['hookSpecificOutput']
    assert decision['hookEventName'] == 'PreToolUse' and decision['permissionDecision'] == 'deny', decision
    return 'deny', decision['permissionDecisionReason']


class RefusesBareNames(unittest.TestCase):
    def test_the_plugin_reviewer_starting_a_bare_name_is_refused_and_told_the_scoped_one(self):
        for bare in ('pr-review-finder', 'pr-review-refuter'):
            with self.subTest(bare=bare):
                code, reason = run(bare)
                self.assertEqual(code, 'deny')
                self.assertIn(f'`pr-review:{bare}`', reason)

    def test_a_renamed_plugin_names_its_own_scope(self):
        code, reason = run('pr-review-finder', caller='renamed:pr-review', args=('--plugin', 'renamed'))
        self.assertEqual(code, 'deny')
        self.assertIn('`renamed:pr-review-finder`', reason)


class AllowsEverythingElse(unittest.TestCase):
    def test_scoped_names_and_other_agents_pass(self):
        for requested in ('pr-review:pr-review-finder', 'pr-review:pr-review-refuter', 'general-purpose', 'Explore',
                          'pr-review', 'acme:pr-review-finder', None):
            with self.subTest(requested=requested):
                self.assertEqual(run(requested)[0], 0)

    def test_other_callers_pass_even_with_a_bare_name(self):
        for caller in (None, '', 'pr-review', 'pr-review-finder', 'pr-review:pr-review-finder', 'acme:pr-review',
                       'general-purpose'):
            with self.subTest(caller=caller):
                self.assertEqual(run('pr-review-finder', caller=caller)[0], 0)

    def test_odd_tool_input_passes(self):
        event = {'hook_event_name': 'PreToolUse', 'tool_name': 'Agent', 'agent_type': 'pr-review:pr-review',
                 'tool_input': 'not an object'}
        self.assertEqual(run(None, raw=json.dumps(event))[0], 0)

    def test_a_subagent_type_that_is_not_a_string_passes(self):
        for requested in (['pr-review-finder'], {'name': 'pr-review-finder'}, 7, True):
            with self.subTest(requested=requested):
                self.assertEqual(run(requested)[0], 0)


class BadInput(unittest.TestCase):
    def test_input_that_is_not_json_or_not_an_object_is_an_error(self):
        self.assertEqual(run(None, raw='not json')[0], 1)
        self.assertEqual(run(None, raw='[1]')[0], 1)

    def test_wrong_arguments_are_an_error(self):
        for args in ((), ('--plugin',), ('--plugin', ''), ('pr-review',), ('--plugin', 'a', 'b')):
            with self.subTest(args=args):
                code, err = run('pr-review-finder', args=args)
                self.assertEqual(code, 1)
                self.assertIn('usage', err)


if __name__ == '__main__':
    unittest.main()

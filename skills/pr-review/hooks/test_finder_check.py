"""Tests for finder-check.py, both ways: a full review that started no finder is sent back once, and every other stop
and Agent call passes untouched. Each test runs the script as Claude Code would, with the hook JSON on stdin, and a
temporary folder of its own as TMPDIR so the markers never touch the real temporary folder.
Run: python3 -I test_finder_check.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'finder-check.py'


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'TMPDIR': self.tmp.name}

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, mode, event, plugin=None, raw=None, args=None):
        argv = args if args is not None else [mode] + (['--plugin', plugin] if plugin else [])
        done = subprocess.run([sys.executable, '-I', str(SCRIPT), *argv], input=raw if raw is not None else
                              json.dumps(event), capture_output=True, text=True, timeout=30, env=self.env)
        if done.returncode != 0:
            return done.returncode, done.stderr
        if not done.stdout.strip():
            return 0, done.stderr
        decision = json.loads(done.stdout)
        assert decision.get('decision') == 'block', decision
        return 'block', decision['reason']

    def start(self, caller, requested, plugin=None, agent_id='agent-1', session='s-1', prompt='y'):
        event = {'hook_event_name': 'PreToolUse', 'tool_name': 'Agent', 'session_id': session,
                 'tool_input': {'subagent_type': requested, 'description': 'x', 'prompt': prompt}}
        if caller is not None:
            event['agent_type'] = caller
            event['agent_id'] = agent_id
        return self.call('mark', event, plugin)

    def stop(self, agent_type, plugin=None, agent_id='agent-1', session='s-1', active=False):
        event = {'hook_event_name': 'SubagentStop', 'session_id': session, 'agent_type': agent_type,
                 'agent_id': agent_id, 'stop_hook_active': active, 'last_assistant_message': 'report'}
        return self.call('check', event, plugin)

    def markers(self):
        folder = Path(self.tmp.name) / 'pr-review-finder-check'
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


class SendsBackAFullReviewWithNoFinder(Base):
    def test_copied_install_reviewer_with_no_finder_is_sent_back_once(self):
        code, reason = self.stop('pr-review')
        self.assertEqual(code, 'block')
        for words in ('no finder', '--quick', 'saved diff', 'Agent tool is not available', 'nothing to review',
                      'no PR found', 'several PRs match', 'no gh and no saved diff', 'not the pr-review skill',
                      '`pr-review-finder`', 'time or tokens', 'whole report or stop message again'):
            self.assertIn(words, reason)

    def test_plugin_reviewer_with_no_finder_is_told_the_scoped_name(self):
        code, reason = self.stop('pr-review:pr-review', plugin='pr-review')
        self.assertEqual(code, 'block')
        self.assertIn('`pr-review:pr-review-finder`', reason)

    def test_a_marker_from_another_reviewer_does_not_count(self):
        self.assertEqual(self.start('pr-review', 'pr-review-finder', agent_id='agent-A')[0], 0)
        self.assertEqual(self.stop('pr-review', agent_id='agent-B')[0], 'block')
        self.assertEqual(self.stop('pr-review', agent_id='agent-A', session='s-2')[0], 'block')

    def test_a_refuter_alone_does_not_count(self):
        self.assertEqual(self.start('pr-review', 'pr-review-refuter')[0], 0)
        self.assertEqual(self.stop('pr-review')[0], 'block')

    def test_a_general_purpose_agent_on_another_file_does_not_count(self):
        refuter = 'Read `/x/agents/pr-review-refuter.md`; its body, below the frontmatter, is your instructions.'
        late = 'Check this.\nRead `/x/agents/pr-review-finder.md`.'
        self.assertEqual(self.start('pr-review', 'general-purpose', prompt=refuter)[0], 0)
        self.assertEqual(self.start('pr-review', 'general-purpose', prompt=late)[0], 0)
        self.assertEqual(self.stop('pr-review')[0], 'block')

    def test_a_marker_that_cannot_be_written_is_an_error_and_the_review_is_sent_back(self):
        (Path(self.tmp.name) / 'pr-review-finder-check').write_text('')
        code, err = self.start('pr-review', 'pr-review-finder')
        self.assertEqual(code, 1)
        self.assertIn('cannot write the marker', err)
        self.assertEqual(self.stop('pr-review')[0], 'block')

    def test_the_plugin_reviewer_starting_a_bare_finder_does_not_count(self):
        # The agent-name hook refuses that call, so no finder ran.
        self.assertEqual(self.start('pr-review:pr-review', 'pr-review-finder', plugin='pr-review')[0], 0)
        self.assertEqual(self.stop('pr-review:pr-review', plugin='pr-review')[0], 'block')


class LetsEverythingElseFinish(Base):
    def test_a_review_that_started_its_finder_finishes_and_finishes_again_if_continued(self):
        self.assertEqual(self.start('pr-review', 'pr-review-finder')[0], 0)
        self.assertEqual(len(self.markers()), 1)
        self.assertEqual(self.stop('pr-review')[0], 0)
        self.assertEqual(self.stop('pr-review')[0], 0)
        self.assertEqual(len(self.markers()), 1)

    def test_plugin_review_with_the_scoped_finder_finishes(self):
        self.assertEqual(self.start('pr-review:pr-review', 'pr-review:pr-review-finder', plugin='pr-review')[0], 0)
        self.assertEqual(self.stop('pr-review:pr-review', plugin='pr-review')[0], 0)
        self.assertEqual(self.stop('pr-review:pr-review', plugin='pr-review')[0], 0)

    def test_the_general_purpose_fallback_finder_counts(self):
        task = 'Read `/x/agents/pr-review-finder.md`; its body, below the frontmatter, is your instructions.\nPR: 1'
        self.assertEqual(self.start('pr-review', 'general-purpose', prompt=task)[0], 0)
        self.assertEqual(self.stop('pr-review')[0], 0)
        self.assertEqual(self.start('pr-review:pr-review', 'general-purpose', plugin='pr-review', agent_id='agent-2',
                                    prompt=task)[0], 0)
        self.assertEqual(self.stop('pr-review:pr-review', plugin='pr-review', agent_id='agent-2')[0], 0)

    def test_a_reviewer_sent_back_once_is_not_sent_back_again_when_continued(self):
        self.assertEqual(self.stop('pr-review')[0], 'block')
        self.assertEqual(self.stop('pr-review', active=True)[0], 0)
        self.assertEqual(self.stop('pr-review')[0], 0)
        self.assertEqual(len(self.markers()), 1)

    def test_the_second_stop_always_finishes(self):
        self.assertEqual(self.stop('pr-review', active=True)[0], 0)
        self.assertEqual(self.stop('pr-review:pr-review', plugin='pr-review', active=True)[0], 0)

    def test_other_agents_finish_untouched(self):
        for agent_type in ('pr-review-finder', 'pr-review-refuter', 'pr-review:pr-review-finder', 'general-purpose',
                           'acme:pr-review', 'Explore', '', None):
            with self.subTest(agent_type=agent_type):
                self.assertEqual(self.stop(agent_type)[0], 0)
                self.assertEqual(self.stop(agent_type, plugin='pr-review')[0], 0)

    def test_a_copied_install_reviewer_is_not_checked_by_the_plugin_hook(self):
        # With both installed, the bare reviewer is the copied install's; its own agent-file hook checks it.
        self.assertEqual(self.stop('pr-review', plugin='pr-review')[0], 0)

    def test_other_callers_and_types_write_no_marker(self):
        for caller, requested in ((None, 'pr-review-finder'), ('pr-review-finder', 'pr-review-finder'),
                                  ('acme:pr-review', 'acme:pr-review-finder'), ('general-purpose', 'pr-review-finder'),
                                  ('pr-review', 'general-purpose'), ('pr-review', ['pr-review-finder']),
                                  ('pr-review', None)):
            with self.subTest(caller=caller, requested=requested):
                self.assertEqual(self.start(caller, requested)[0], 0)
        task = 'Read `/x/agents/pr-review-finder.md`; its body, below the frontmatter, is your instructions.'
        self.assertEqual(self.start('acme:pr-review', 'general-purpose', prompt=task)[0], 0)
        self.assertEqual(self.start('pr-review', 'general-purpose', plugin='pr-review', prompt=task)[0], 0)
        self.assertEqual(self.markers(), [])

    def test_missing_ids_fail_open(self):
        self.assertEqual(self.call('check', {'hook_event_name': 'SubagentStop', 'agent_type': 'pr-review'})[0], 0)
        self.assertEqual(self.call('mark', {'agent_type': 'pr-review',
                                            'tool_input': {'subagent_type': 'pr-review-finder'}})[0], 0)
        self.assertEqual(self.markers(), [])

    def test_ids_cannot_leave_the_marker_folder(self):
        self.assertEqual(self.start('pr-review', 'pr-review-finder', agent_id='../../x', session='../y')[0], 0)
        made = [p for p in Path(self.tmp.name).rglob('*') if p.is_file()]
        self.assertEqual(len(made), 1)
        self.assertEqual(made[0].parent, Path(self.tmp.name) / 'pr-review-finder-check')
        self.assertNotIn('..', made[0].name.split('_'))
        self.assertEqual(self.stop('pr-review', agent_id='../../x', session='../y')[0], 0)


class BadInput(Base):
    def test_input_that_is_not_json_or_not_an_object_is_an_error(self):
        for mode in ('mark', 'check'):
            with self.subTest(mode=mode):
                self.assertEqual(self.call(mode, None, raw='not json')[0], 1)
                self.assertEqual(self.call(mode, None, raw='[1]')[0], 1)

    def test_wrong_arguments_are_an_error(self):
        for args in ([], ['look'], ['mark', '--plugin'], ['check', '--plugin', ''], ['mark', 'x'],
                     ['check', '--plugin', 'a', 'b']):
            with self.subTest(args=args):
                code, err = self.call(None, {}, args=args)
                self.assertEqual(code, 1)
                self.assertIn('usage', err)


if __name__ == '__main__':
    unittest.main()

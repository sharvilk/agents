"""Tests for git-guard.py, in both directions: what it must refuse, and the reads that look like it but must pass.
Each test runs the script as Claude Code would, with the hook JSON on stdin. Nothing touches a repository.
Run: python3 -I test_git_guard.py"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'git-guard.py'


def run(command, agent='pr-review:pr-review', raw=None, args=('--plugin', 'pr-review')):
    event = {'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'tool_input': {'command': command},
             'cwd': '/repo', 'session_id': 's'}
    if agent is not None:
        event['agent_type'] = agent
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


REFUSED = [
    'git checkout pr-88',
    'git checkout -q pr-88',
    'git checkout main -- src/a.py',
    'git switch -c review',
    'git reset --hard HEAD~1',
    'git restore src/a.py',
    'git stash',
    'git stash push -m wip',
    'git stash pop',
    'git commit -m x',
    'git add -A',
    'git rm src/a.py',
    'git mv a b',
    'git rebase main',
    'git merge pr-88',
    'git cherry-pick abc123',
    'git revert abc123',
    'git am < patch.mbox',
    'git clean -fdx',
    'git pull',
    'git push origin HEAD',
    'git update-ref refs/heads/main abc123',
    'git bisect start',
    'git gc --prune=now',
    'git branch review',
    'git branch -D pr-88',
    'git branch -f main abc123',
    'git branch --set-upstream-to=origin/main',
    'git tag v1.0',
    'git tag -d v1.0',
    'git config core.hooksPath /dev/null',
    'git config --unset core.hooksPath',
    'git config set user.name x',
    'git remote add fork https://example.com/x.git',
    'git symbolic-ref HEAD refs/heads/pr-88',
    'git apply fix.patch',
    'git format-patch -1',
    'git fetch origin pull/88/head:pr-88',
    'git fetch origin +refs/pull/88/head:refs/heads/pr-88',
    'git fetch -u origin main:main',
    'git worktree add /tmp/r abc123',
    'git worktree add --detach /tmp/r abc123',
    'git -c core.hooksPath=/dev/null worktree add -b review /tmp/r abc123',
    'git worktree move /tmp/a /tmp/b',
    'git submodule update --init',
    'git notes add -m x',
    'git reflog expire --all',
    # Where git sits in the command
    'cd /repo && git checkout pr-88',
    'git status; git checkout pr-88',
    'true || git checkout pr-88',
    'git -C /repo checkout pr-88',
    'git -C /repo -c color.ui=never checkout pr-88',
    'git --no-pager --git-dir=/repo/.git checkout pr-88',
    'GIT_DIR=/repo/.git git checkout pr-88',
    'env GIT_TERMINAL_PROMPT=0 git checkout pr-88',
    'env -i PATH=/usr/bin git checkout pr-88',
    'timeout 30 git checkout pr-88',
    'echo pr-88 | xargs git checkout',
    'echo pr-88 | xargs -I {} git checkout {}',
    'echo $(git checkout pr-88)',
    'x="$(git stash)"',
    'echo `git checkout pr-88`',
    'sh -c "git checkout pr-88"',
    "bash -lc 'git reset --hard'",
    'eval "git checkout pr-88"',
    'if git checkout pr-88; then echo ok; fi',
    'for b in a b; do git checkout $b; done',
    '( cd /repo && git checkout pr-88 )',
    '{ git checkout pr-88; }',
    '/usr/bin/git checkout pr-88',
    'git checkout pr-88 2>/dev/null',
    'git checkout pr-88 >/dev/null 2>&1',
    'cat <<EOF\nnot a command\nEOF\ngit checkout pr-88',
    '# switch to the branch\ngit checkout pr-88',
    "git status  # then the PR's branch\ngit checkout pr-88",
    # gh pr checkout runs git checkout
    'gh pr checkout 88',
    'gh pr checkout 88 --force',
    'gh pr -R owner/repo checkout 88',
    'gh pr checkout --repo owner/repo 88',
    'cd /repo && gh pr checkout 88',
    '/opt/homebrew/bin/gh pr checkout 88',
    'env GH_PROMPT_DISABLED=1 gh pr checkout 88',
]

ALLOWED = [
    'git show abc123:src/a.py',
    'git show abc123:src/a.py > /tmp/x/a.py',
    'git diff main...pr-88',
    'git diff --stat main..pr-88',
    'git log --oneline -20 pr-88',
    'git log --format="%H %s" main..pr-88',
    'git grep -n "checkout" abc123 -- src',
    'git grep -n "git checkout" abc123',
    'git blame -L 10,20 abc123 -- src/a.py',
    'git merge-base main pr-88',
    'git merge-tree --write-tree main pr-88',
    'git rev-parse HEAD',
    'git ls-files',
    'git ls-tree -r abc123',
    'git cat-file -p abc123',
    'git status --porcelain',
    'git branch --show-current',
    'git branch -a',
    'git branch -r --contains abc123',
    'git branch --format "%(refname:short)"',
    'git branch --list "pr-*"',
    'git tag',
    'git tag -l "v*"',
    'git tag --points-at HEAD',
    'git config user.name',
    'git config --get-all core.hooksPath',
    'git config --show-origin --get-all core.hooksPath',
    'git config get user.name',
    'git config --list',
    'git remote -v',
    'git remote get-url origin',
    'git symbolic-ref --short refs/remotes/origin/HEAD',
    'git apply --check fix.patch',
    'git apply --stat fix.patch',
    'git format-patch -1 --stdout',
    'git fetch origin pull/88/head',
    'git fetch origin main',
    'git fetch --depth 50 origin main',
    'git fetch origin +refs/pull/88/head:refs/remotes/origin/pr/88',
    'git -c core.hooksPath=/dev/null worktree add --detach /tmp/r abc123',
    'git -C /repo -c core.hooksPath=/dev/null worktree add --detach /tmp/r abc123',
    'git worktree add --detach --no-checkout /tmp/r abc123',
    'git worktree remove --force /tmp/r',
    'git worktree list',
    'git worktree prune',
    'git stash list',
    'git stash show -p stash@{0}',
    'git notes',
    'git submodule status',
    'git reflog -10',
    'git --no-pager log -1',
    'git help checkout',
    'git --version',
    # Look-alikes that are not git calls
    'grep -rn "git checkout" docs',
    "grep -rn 'git reset --hard' .",
    'rg "git (checkout|switch)" -n',
    'echo "run git checkout to switch"',
    'cat docs/git-checkout.md',
    'ls git',
    'command -v git',
    'which git',
    'gh pr list --head "$(git branch --show-current)" --state open --json number,url',
    'diff <(git show main:a.py) <(git show pr-88:a.py)',
    'cat <<EOF\ngit checkout pr-88\nEOF',
    "cat <<'EOF' > /tmp/x/note.txt\ngit reset --hard\nEOF",
    'mktemp -d',
    'git log --oneline | head -5 | wc -l',
    'git diff main..pr-88 2>&1 | head',
    # Comments are not commands, and quotes in them mean nothing
    "git log -5  # don't page",
    "# Read the PR's diff\ngit diff main...pr-88",
    'git show abc123:a.py # git checkout would move HEAD',
    'echo a#b',
    # gh reads
    'gh pr view 88',
    'gh pr view 88 --json headRefOid,baseRefName',
    'gh pr diff 88',
    'gh pr checks 88',
    'gh api repos/owner/repo/pulls/88 --jq .head.sha',
    'gh search prs "gh pr checkout"',
    # A command it cannot split is left alone when git and gh are not in it
    "echo 'unclosed",
    'cat "a.txt',
]


class RefusesChanges(unittest.TestCase):
    def test_each_change_is_refused(self):
        for command in REFUSED:
            with self.subTest(command=command):
                code, reason = run(command)
                self.assertEqual(code, 'deny', reason)
                self.assertIn('pr-review git guard: refused', reason)

    def test_the_bare_and_plugin_names_of_all_three_agents(self):
        for agent in ('pr-review', 'pr-review-finder', 'pr-review-refuter', 'pr-review:pr-review',
                      'pr-review:pr-review-finder', 'pr-review:pr-review-refuter'):
            with self.subTest(agent=agent):
                self.assertEqual(run('git checkout pr-88', agent)[0], 'deny')

    def test_an_agent_file_hook_needs_no_plugin_name(self):
        for agent in ('pr-review', 'pr-review-finder', 'pr-review-refuter'):
            with self.subTest(agent=agent):
                self.assertEqual(run('git checkout pr-88', agent, args=())[0], 'deny')

    def test_a_renamed_plugin_passes_its_own_name(self):
        self.assertEqual(run('git checkout pr-88', 'renamed:pr-review', args=('--plugin', 'renamed'))[0], 'deny')

    def test_a_worktree_without_hooks_off_names_the_fix(self):
        code, reason = run('git worktree add --detach /tmp/r abc123')
        self.assertEqual(code, 'deny')
        self.assertIn('core.hooksPath=/dev/null', reason)

    def test_a_command_it_cannot_read_is_refused_when_git_may_be_in_it(self):
        for command in ('git show "abc', "git log 'x", 'echo $(git show', 'echo `git show', "gh pr view '88",
                        "/usr/bin/git show 'x"):
            with self.subTest(command=command):
                code, reason = run(command)
                self.assertEqual(code, 'deny')
                self.assertIn('could not be read', reason)


class AllowsReads(unittest.TestCase):
    def test_each_read_is_allowed(self):
        for command in ALLOWED:
            with self.subTest(command=command):
                code, err = run(command)
                self.assertEqual(code, 0, err)
                self.assertEqual(err, '')

    def test_other_agents_and_the_main_session_are_never_refused(self):
        for agent in (None, '', 'general-purpose', 'Explore', 'reviewer', 'other:reviewer', 'pr-review-helper',
                      'acme:pr-review', 'acme:pr-review-finder', 'x:pr-review-refuter', ':pr-review-x'):
            with self.subTest(agent=agent):
                self.assertEqual(run('git checkout pr-88', agent)[0], 0)
                self.assertEqual(run('gh pr checkout 88', agent)[0], 0)

    def test_without_a_plugin_name_a_prefixed_name_is_not_ours(self):
        self.assertEqual(run('git checkout pr-88', 'pr-review:pr-review', args=())[0], 0)

    def test_a_non_bash_or_odd_input_is_left_alone(self):
        event = {'hook_event_name': 'PreToolUse', 'tool_name': 'Read', 'agent_type': 'pr-review',
                 'tool_input': {'file_path': '/repo/a.py'}}
        self.assertEqual(run('', raw=json.dumps(event))[0], 0)
        event['tool_input'] = 'not an object'
        self.assertEqual(run('', raw=json.dumps(event))[0], 0)


class BadInput(unittest.TestCase):
    def test_input_that_is_not_json_is_an_error(self):
        code, err = run('', raw='not json')
        self.assertEqual(code, 1)
        self.assertIn('not JSON', err)

    def test_json_that_is_not_an_object_is_an_error(self):
        self.assertEqual(run('', raw='[1, 2]')[0], 1)

    def test_wrong_arguments_are_an_error(self):
        for args in (('--plugin',), ('--plugin', ''), ('pr-review',), ('--plugin', 'a', 'b')):
            with self.subTest(args=args):
                code, err = run('git checkout pr-88', args=args)
                self.assertEqual(code, 1)
                self.assertIn('usage', err)


if __name__ == '__main__':
    unittest.main()

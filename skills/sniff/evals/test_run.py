"""Tests for run.py's helpers (no Claude Code calls). Run from the skill folder: python3 -m unittest discover -s evals"""
import json
import tempfile
import unittest
from pathlib import Path

from run import DENIED, LIMIT_RE, build_sandbox, command, parse_stream


def event(**fields):
    return json.dumps(fields)


class ParseStream(unittest.TestCase):
    def test_reads_answer_cost_and_tools(self):
        lines = [
            event(type="assistant", message={"content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": "design/x.html"}},
                {"type": "tool_use", "name": "Agent", "input": {"subagent_type": "sniff-checker"}}]}),
            event(type="assistant", parent_tool_use_id="t1", message={"content": [
                {"type": "tool_use", "name": "Skill", "input": {"skill": "sniff"}}]}),
            "not json",
            event(type="result", result="**Checker**\n- No changes.", total_cost_usd=0.12, duration_ms=9000,
                  subtype="success"),
        ]
        meta = parse_stream(lines)
        self.assertEqual(meta["tools"], ["Read", "Agent"])
        self.assertTrue(meta["checker_called"])
        self.assertFalse(meta["skill_tool_called"], "a subagent's tool calls don't count")
        self.assertEqual((meta["cost_usd"], meta["status"], meta["result_events"]), (0.12, "success", 1))
        self.assertTrue(meta["answer"].startswith("**Checker**"))

    def test_second_turn_holds_the_answer(self):
        lines = [event(type="result", result="Waiting for the checker.", total_cost_usd=0.2),
                 event(type="result", result="**Checker**\n- No changes.", total_cost_usd=0.4)]
        meta = parse_stream(lines)
        self.assertEqual((meta["result_events"], meta["cost_usd"]), (2, 0.4))
        self.assertTrue(meta["answer"].startswith("**Checker**"))

    def test_plugin_checker_name_counts(self):
        lines = [event(type="assistant", message={"content": [
            {"type": "tool_use", "name": "Task", "input": {"subagent_type": "sniff:sniff-checker"}}]})]
        self.assertTrue(parse_stream(lines)["checker_called"])

    def test_usage_limit_message_is_recognised(self):
        self.assertTrue(LIMIT_RE.search("You've hit your 5-hour limit · resets 4:20pm"))
        self.assertFalse(LIMIT_RE.search("**Checker**\n- No changes."))

    def test_init_records_what_loaded(self):
        lines = [event(type="system", subtype="init", skills=["sniff", "loop"], agents=["sniff-checker", "Plan"])]
        meta = parse_stream(lines)
        self.assertEqual((meta["loaded_skills"], meta["loaded_agents"]), (["sniff", "loop"], ["sniff-checker", "Plan"]))

    def test_an_error_result_is_marked(self):
        self.assertEqual(parse_stream([event(type="result", result="x", is_error=True, subtype="success")])["status"],
                         "error")

    def test_empty_transcript(self):
        self.assertEqual(parse_stream([])["status"], "no result")


class Sandbox(unittest.TestCase):
    def test_skill_checker_and_fixtures_are_copied(self):
        with tempfile.TemporaryDirectory() as tmp:
            sandbox = build_sandbox(Path(tmp), ["pricing.html"])
            self.assertTrue((sandbox / ".claude/skills/sniff/SKILL.md").is_file())
            self.assertTrue((sandbox / ".claude/skills/sniff/references/honesty.md").is_file())
            self.assertTrue((sandbox / ".claude/agents/sniff-checker.md").is_file())
            self.assertTrue((sandbox / "design/pricing.html").is_file())
            self.assertFalse((sandbox / ".claude/skills/sniff/evals").exists(), "evals never ship to a run")

    def test_baseline_has_no_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            sandbox = build_sandbox(Path(tmp), [], with_skill=False)
            self.assertFalse((sandbox / ".claude").exists())


class Isolation(unittest.TestCase):
    def test_sandbox_is_outside_any_git_repository(self):
        import subprocess
        import tempfile as tf
        work = Path(tf.mkdtemp(prefix="sniff-eval-test-"))
        try:
            sandbox = build_sandbox(work, [])
            inside = subprocess.run(["git", "-C", str(sandbox), "rev-parse", "--is-inside-work-tree"],
                                    capture_output=True, text=True)
            self.assertNotEqual(inside.stdout.strip(), "true", "a run must not see a project's git history")
        finally:
            import shutil
            shutil.rmtree(work)

    def test_run_case_runs_outside_the_repo_and_cleans_up(self):
        import subprocess as sp
        import run
        seen = {}
        original = run.subprocess.run

        def fake_run(cmd, cwd, **kwargs):
            seen["cwd"], seen["stdin"] = Path(cwd), kwargs.get("stdin")
            seen["inside_repo"] = original(["git", "-C", str(cwd), "rev-parse", "--is-inside-work-tree"],
                                           capture_output=True, text=True).stdout.strip() == "true"
            return sp.CompletedProcess(cmd, 0, stdout=event(type="result", result="ok", total_cost_usd=0.01), stderr="")

        run.subprocess.run = fake_run
        try:
            with tempfile.TemporaryDirectory() as out:
                meta = run.run_case({"id": "t", "prompt": "/sniff x", "fixtures": []}, Path(out), "sonnet", 1.0,
                                    False, 10)
        finally:
            run.subprocess.run = original
        self.assertFalse(seen["inside_repo"], "a run must not see a project's git history")
        self.assertEqual(seen["stdin"], sp.DEVNULL)
        self.assertFalse(seen["cwd"].exists(), "the sandbox is removed after the run")
        self.assertEqual(meta["status"], "")

    def test_a_timeout_is_marked(self):
        import subprocess as sp
        import run

        def slow(cmd, cwd, **kwargs):
            raise sp.TimeoutExpired(cmd, 1)

        original = run.subprocess.run
        run.subprocess.run = slow
        try:
            with tempfile.TemporaryDirectory() as out:
                meta = run.run_case({"id": "t", "prompt": "/sniff x", "fixtures": []}, Path(out), "sonnet", 1.0,
                                    False, 1)
        finally:
            run.subprocess.run = original
        self.assertEqual(meta["status"], "timeout")


class Sealed(unittest.TestCase):
    def test_user_skills_and_agents_are_found_and_ours_are_excluded(self):
        from run import leaks, user_level_names
        with tempfile.TemporaryDirectory() as home:
            home = Path(home)
            (home / "skills" / "todo-sync").mkdir(parents=True)
            (home / "skills" / "sniff").mkdir(parents=True)
            (home / "agents").mkdir()
            (home / "agents" / "crossfire-reviewer.md").write_text("x")
            (home / "agents" / "sniff-checker.md").write_text("x")
            names = user_level_names(home)
        self.assertEqual(names, {"todo-sync", "crossfire-reviewer"})
        self.assertEqual(leaks({"loaded_skills": ["sniff", "todo-sync"], "loaded_agents": ["Plan"]}, names),
                         ["todo-sync"])
        self.assertEqual(leaks({"loaded_skills": ["sniff", "loop"], "loaded_agents": ["sniff-checker"]}, names), [])


class Command(unittest.TestCase):
    def test_hermetic_and_read_only(self):
        cmd = command("/sniff x", "sonnet", 3.0)
        for flag in ("--setting-sources", "--strict-mcp-config", "--no-session-persistence", "--max-budget-usd"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")
        for tool in ("Bash", "Write", "Edit"):
            self.assertIn(tool, DENIED)
            self.assertIn(tool, cmd[cmd.index("--disallowedTools"):])
        allowed = cmd[cmd.index("--allowedTools") + 1:cmd.index("--disallowedTools")]
        self.assertEqual(sorted(allowed), sorted(["Read", "Glob", "Grep", "Skill", "Agent", "Task"]))


if __name__ == "__main__":
    unittest.main()

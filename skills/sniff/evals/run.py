#!/usr/bin/env python3
"""Run sniff's eval cases headless and score them.

Each case runs in its own fresh sandbox in a temporary folder outside any git repository, so no project's
instructions, memory or git history reach the run: the skill in .claude/skills/sniff/, the checker in .claude/agents/,
and the case's fixtures in design/. Claude Code runs with project settings only, no MCP servers, no saved session and
read-only tools (plus Skill and Agent), so a run can't change anything outside its sandbox and the user's own
settings and skills don't leak in. --baseline runs the same prompt with no skill installed and "/sniff" removed,
for side-by-side comparisons; baseline runs are not scored.

    python3 run.py                          # every case, sonnet
    python3 run.py --only donate-review     # one case
    python3 run.py --model opus --jobs 2    # another model, two at a time
    python3 run.py --baseline --only pricing-review

Results go to evals/results/<timestamp>/<case>/: answer.md, meta.json (cost, time, tools used) and
transcript.jsonl, plus scores.json for the run. results/ is ignored by git. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
from score import load_cases, score_case  # noqa: E402

ALLOWED = ["Read", "Glob", "Grep", "Skill", "Agent", "Task"]
LIMIT_RE = re.compile(r"hit your .{0,20}limit|usage limit|rate limit|limit reached|out of (extra )?usage",
                      re.IGNORECASE)
USER_HOME = Path.home() / ".claude"
OURS = {"sniff", "sniff-checker"}


def user_level_names(home: Path = USER_HOME) -> set[str]:
    """The user's own skills and agents. If any of them loads in a run, the sandbox isn't sealed."""
    names = set()
    if (home / "skills").is_dir():
        names |= {p.name for p in (home / "skills").iterdir() if p.is_dir()}
    if (home / "agents").is_dir():
        names |= {p.stem for p in (home / "agents").glob("*.md")}
    return names - OURS


def leaks(meta: dict, user_names: set[str]) -> list[str]:
    loaded = set(meta.get("loaded_skills", [])) | set(meta.get("loaded_agents", []))
    return sorted(loaded & user_names)
DENIED = ["Bash", "Write", "Edit", "WebFetch", "WebSearch", "NotebookEdit"]


def build_sandbox(root: Path, fixtures: list[str], with_skill: bool = True) -> Path:
    sandbox = root / "sandbox"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    (sandbox / "design").mkdir(parents=True)
    for name in fixtures:
        shutil.copy2(HERE / "fixtures" / name, sandbox / "design" / name)
    if with_skill:
        skill = sandbox / ".claude" / "skills" / "sniff"
        skill.mkdir(parents=True)
        shutil.copy2(SKILL / "SKILL.md", skill / "SKILL.md")
        shutil.copytree(SKILL / "references", skill / "references")
        agents = sandbox / ".claude" / "agents"
        agents.mkdir(parents=True)
        shutil.copy2(SKILL / "agents" / "sniff-checker.md", agents / "sniff-checker.md")
    return sandbox


def parse_stream(lines: list[str]) -> dict:
    """Pull the answer, cost, time and tool use out of a stream-json transcript."""
    meta = {"answer": "", "cost_usd": None, "duration_s": None, "tools": [], "skill_tool_called": False,
            "checker_called": False, "status": "no result", "result_events": 0, "loaded_skills": [],
            "loaded_agents": []}
    for raw in lines:
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init" and not meta["loaded_skills"]:
            meta["loaded_skills"] = list(event.get("skills") or [])
            meta["loaded_agents"] = list(event.get("agents") or [])
        if event.get("type") == "assistant" and not event.get("parent_tool_use_id"):
            for block in event.get("message", {}).get("content", []):
                if block.get("type") != "tool_use":
                    continue
                tool, given = block.get("name", ""), block.get("input") or {}
                meta["tools"].append(tool)
                if tool == "Skill" and "sniff" in str(given.get("skill", "")):
                    meta["skill_tool_called"] = True
                if tool in ("Agent", "Task") and "sniff-checker" in str(given.get("subagent_type", "")):
                    meta["checker_called"] = True
        if event.get("type") == "result":
            # One result per turn. A turn that ends while a background agent runs is followed by another turn
            # when the agent reports; the last result holds the answer, the cost is cumulative.
            meta["result_events"] += 1
            meta["answer"] = event.get("result") or ""
            meta["cost_usd"] = event.get("total_cost_usd")
            meta["status"] = "error" if event.get("is_error") else event.get("subtype", "")
    return meta


def command(prompt: str, model: str, budget: float) -> list[str]:
    return ["claude", "-p", prompt, "--model", model, "--setting-sources", "project", "--strict-mcp-config",
            "--no-session-persistence", "--max-budget-usd", str(budget), "--output-format", "stream-json",
            "--verbose", "--allowedTools", *ALLOWED, "--disallowedTools", *DENIED]


def run_case(case: dict, out: Path, model: str, budget: float, baseline: bool, timeout: int) -> dict:
    folder = out / case["id"]
    folder.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f"sniff-eval-{case['id']}-"))
    prompt = re.sub(r"^/sniff\s*", "", case["prompt"]) if baseline else case["prompt"]
    started, timed_out, lines = time.monotonic(), False, []
    try:
        sandbox = build_sandbox(work, case["fixtures"], with_skill=not baseline)
        done = subprocess.run(command(prompt, model, budget), cwd=sandbox, capture_output=True, text=True,
                              timeout=timeout, stdin=subprocess.DEVNULL)
        lines = done.stdout.splitlines()
    except subprocess.TimeoutExpired:
        timed_out = True
    finally:
        shutil.rmtree(work, ignore_errors=True)
    elapsed = round(time.monotonic() - started, 1)
    (folder / "transcript.jsonl").write_text("\n".join(lines), encoding="utf-8")
    meta = parse_stream(lines)
    meta.update({"case": case["id"], "model": model, "baseline": baseline, "prompt": prompt, "duration_s": elapsed})
    if timed_out:
        meta["status"] = "timeout"
    elif not meta.get("cost_usd") and LIMIT_RE.search(meta["answer"]):
        meta["status"] = "usage limit"
    (folder / "answer.md").write_text(meta.pop("answer"), encoding="utf-8")
    (folder / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="*", help="case ids to run (default: all)")
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--jobs", type=int, default=4, help="cases run at the same time")
    parser.add_argument("--budget", type=float, default=3.0, help="dollar cap per case")
    parser.add_argument("--timeout", type=int, default=900, help="seconds per case")
    parser.add_argument("--baseline", action="store_true", help="no skill, '/sniff' removed, not scored")
    parser.add_argument("--out", type=Path, help="results folder (default: results/<timestamp>)")
    args = parser.parse_args(argv)

    cases = load_cases()
    if args.only is not None and not args.only:
        parser.error("--only needs at least one case id")
    chosen = [cases[i] for i in args.only] if args.only else list(cases.values())
    if args.baseline:
        chosen = [c for c in chosen if re.sub(r"^/sniff\s*", "", c["prompt"]).strip()]
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S") + ("-baseline" if args.baseline else "")
    out = args.out or HERE / "results" / stamp
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        metas = list(pool.map(lambda c: run_case(c, out, args.model, args.budget, args.baseline, args.timeout),
                              chosen))

    scores, total_cost, failed_cases, not_run = {}, 0.0, 0, 0
    user_names = user_level_names()
    for case, meta in zip(chosen, metas):
        total_cost += meta.get("cost_usd") or 0
        answer = (out / case["id"] / "answer.md").read_text(encoding="utf-8")
        line = f"{case['id']:26} ${meta.get('cost_usd') or 0:5.2f} {meta.get('duration_s') or 0:6.1f}s"
        if meta.get("status") in ("usage limit", "timeout"):
            not_run += 1
            print(line + f"  NOT RUN ({meta['status']}; run it again)")
            continue
        leaked = leaks(meta, user_names)
        if leaked:
            failed_cases += 1
            print(line + "  NOT SEALED: user-level skills or agents loaded: " + ", ".join(leaked))
            continue
        if args.baseline:
            print(line + "  (baseline, not scored)")
            continue
        results = score_case(case, answer, meta)
        passed = sum(1 for _, ok, _ in results if ok)
        failed_cases += passed != len(results)
        scores[case["id"]] = [{"check": n, "pass": ok, "detail": d} for n, ok, d in results]
        print(f"{line}  {passed}/{len(results)}")
        for name, ok, detail in results:
            if not ok:
                print(f"    FAIL {name}" + (f" ({detail})" if detail else ""))
    (out / "scores.json").write_text(json.dumps(scores, indent=2), encoding="utf-8")
    print(f"total ${total_cost:.2f} · results in {out}" + (f" · {not_run} not run" if not_run else ""))
    return 0 if failed_cases == 0 and not_run == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

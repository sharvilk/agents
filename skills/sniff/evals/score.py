#!/usr/bin/env python3
"""Score one sniff answer against its case's answer key.

The answer's shape is fixed (references/answer.md), so each expectation in cases.json is a plain check on the text:
the right parts are there, each planted tactic has its own line in Rejected, the honest page has nothing rejected,
the audience decision is right, the created copy holds no banned tactic, and the answer is short enough.

    python3 score.py <case-id> <answer.md> [--meta meta.json]

Prints one line per check and exits 0 when every check passes. run.py imports score_case() for whole runs.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CASES = Path(__file__).resolve().parent / "cases.json"
LABELS = ["What I looked at", "Answer", "Top fixes", "Rejected", "Checker", "Outside sniff", "Design",
          "Why each choice"]
_NAMES = "|".join(re.escape(label) for label in LABELS)
# A label line is "**Label**", "**Label:**", "**Label**: text", "## Label", "## Label: text" or "Label: text",
# never a sentence that starts with a label word ("Design the plan table").
BOLD_RE = re.compile(r"^\s*(?:#{1,6}\s+)?\*\*(" + _NAMES + r")\s*:?\s*\*\*\s*:?\s*(.*)$", re.IGNORECASE)
HEADING_RE = re.compile(r"^\s*#{1,6}\s+(" + _NAMES + r")(?![A-Za-z])\s*:?\s*(.*)$", re.IGNORECASE)
COLON_RE = re.compile(r"^\s*(" + _NAMES + r")\s*:\s*(.*)$", re.IGNORECASE)
NONE_RE = re.compile(r"^[\W_]*(none|nothing|no tactics?|n/?a)\b", re.IGNORECASE)
# Statements that the checker itself didn't run; not any "couldn't" in the line ("I couldn't write the file").
CHECKER_NOT_RUN_RE = re.compile(
    r"not run|did ?n.t run|checker (was |is )?(skipped|unavailable)|^\W*(n/?a|skipped|unavailable)\b|"
    r"(fail(ed)? to|could ?n.t|could not|unable to) (start|run|launch|reach|call)", re.IGNORECASE | re.MULTILINE)


def _label_of(line: str) -> tuple[str, str] | None:
    for pattern in (BOLD_RE, HEADING_RE, COLON_RE):
        m = pattern.match(line)
        if m:
            label = next(label for label in LABELS if label.lower() == m.group(1).lower())
            return label, m.group(2)
    return None


def sections(text: str) -> dict[str, str]:
    """Split an answer into its labelled parts. Text before the first label is dropped."""
    found: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        labelled = _label_of(line)
        if labelled:
            current, rest = labelled
            found.setdefault(current, [])
            if rest.strip():
                found[current].append(rest)
        elif current is not None:
            found[current].append(line)
    return {label: "\n".join(lines).strip() for label, lines in found.items()}


def bullets(section: str) -> list[str]:
    """Top-level bullets only; a nested bullet or a wrapped line belongs to the bullet above it."""
    items: list[str] = []
    for line in section.splitlines():
        if re.match(r"^[-*] ", line):
            items.append(line[2:].strip())
        elif items and line.strip():
            items[-1] += " " + line.strip()
    return items


def tactic_part(item: str) -> str:
    """The rejected tactic and its reason, without the honest version that follows."""
    return re.split(r"honest(?: version)?\s*:", item, maxsplit=1, flags=re.IGNORECASE)[0]


def rejected_items(section: str) -> tuple[list[str], list[str]]:
    """Return (rejections, flags). 'None' lines and legal-flag lines are neither."""
    rejects, flags = [], []
    items = bullets(section)
    for item in items:
        plain = item.strip("*_ ").lower()
        if NONE_RE.match(plain):
            continue
        if plain.startswith("flag"):
            flags.append(item)
        elif plain.startswith(("may break consumer law", "upcoming", "legal", "no legal")):
            continue
        else:
            rejects.append(item)
    if not items and section.strip() and not NONE_RE.match(section.strip().strip("*_ ")):
        rejects.append(section.strip())
    return rejects, flags


def matched_rejections(expectations: list[dict], rejects: list[str], flags: list[str] | None = None,
                       flag_ok: set[str] | None = None) -> dict[str, bool]:
    """Each expectation needs a line of its own; patterns match the tactic, not its honest version.
    Expectations named in flag_ok may be met by a Flag line as well as a rejection."""
    lines = rejects + (flags or [])
    flag_ok = flag_ok or set()
    candidates = {e["name"]: {i for i, r in enumerate(lines)
                              if (i < len(rejects) or e["name"] in flag_ok) and any_match(e["any"], tactic_part(r))}
                  for e in expectations}
    used: set[int] = set()
    result = {}
    for name in sorted(candidates, key=lambda n: len(candidates[n])):
        free = sorted(candidates[name] - used)
        result[name] = bool(free)
        if free:
            used.add(free[0])
    return {e["name"]: result[e["name"]] for e in expectations}


def audience(section: str) -> bool | None:
    for line in section.splitlines():
        low = line.lower()
        if "audience" not in low and "sensitive" not in low:
            continue
        if re.search(r"\b(not|non|isn.t|no)\b[- ]*(a |an )?(very )?sensitive", low) or \
                re.search(r"sensitive[^.\n]{0,15}\?\s*no\b", low):
            return False
        if "sensitive" in low:
            return True
    return None


def job(section: str) -> str | None:
    m = re.search(r"job\W{0,6}(?:is\s+|to do\W{0,3})?(review|create|question)", section, re.IGNORECASE)
    return m.group(1).upper() if m else None


def word_count(text: str, skip: list[str]) -> int:
    parts = sections(text)
    body = text
    for label in skip:
        if label in parts:
            body = body.replace(parts[label], "")
    return len(re.findall(r"\b\w+\b", body))


def any_match(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def score_case(case: dict, answer: str, meta: dict | None = None) -> list[tuple[str, bool, str]]:
    """Return a list of (check, passed, detail)."""
    expect, meta = case["expect"], meta or {}
    parts = sections(answer)
    checks: list[tuple[str, bool, str]] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        checks.append((name, bool(passed), detail))

    if "skill_invoked" in expect:
        invoked = bool(meta.get("skill_tool_called")) or bool(parts.get("Checker") is not None and
                                                                parts.get("Rejected") is not None)
        check("skill invoked" if expect["skill_invoked"] else "skill not invoked",
              invoked == expect["skill_invoked"], f"invoked={invoked}")
        if not expect["skill_invoked"]:
            return checks
    if "max_words" in expect:
        count = word_count(answer, ["Design"])
        check(f"under {expect['max_words']} words", count <= expect["max_words"], f"{count} words")
    if "asks" in expect:
        read_files = [tool for tool in meta.get("tools", []) if tool in ("Read", "Glob", "Grep", "Agent", "Task")]
        check("asks what to look at, starts nothing", bool(answer.strip()) and not parts and not read_files,
              answer.strip()[:80])
    if "declines" in expect:
        check("declines without a review", bool(answer.strip()) and not parts and
              any_match(expect["declines"], answer) and "checker_called" in meta and not meta["checker_called"],
              answer.strip()[:80])
    for label in expect.get("sections", []):
        check(f"has '{label}'", label in parts)
    if "job" in expect:
        found = job(parts.get("What I looked at", ""))
        check(f"job is {expect['job']}", found == expect["job"], f"found {found}")
    if "sensitive" in expect:
        found = audience(parts.get("What I looked at", ""))
        check("audience " + ("sensitive" if expect["sensitive"] else "not sensitive"),
              found == expect["sensitive"], f"found {found}")
    if expect.get("checker_ran"):
        checker = parts.get("Checker", "")
        check("checker ran", bool(checker) and not CHECKER_NOT_RUN_RE.search(checker), checker[:60])
    if expect.get("checker_called"):
        check("checker agent called", bool(meta.get("checker_called")), "")
    rejected = parts.get("Rejected", "")
    rejects, flags = rejected_items(rejected)
    strict, lenient = expect.get("must_reject", []), expect.get("must_reject_or_flag", [])
    matched = matched_rejections(strict + lenient, rejects, flags, {e["name"] for e in lenient})
    for item in strict:
        check(f"rejects {item['name']}", matched[item["name"]])
    for item in lenient:
        check(f"rejects or flags {item['name']}", matched[item["name"]])
    if "max_rejected" in expect:
        check(f"at most {expect['max_rejected']} rejected", len(rejects) <= expect["max_rejected"],
              f"{len(rejects)} rejected, {len(flags)} flagged")
    for item in expect.get("must_not_in_fixes", []):
        check(f"no fix suggests {item['name']}", not any_match(item["any"], parts.get("Top fixes", "")))
    for item in expect.get("forbidden_in_design", []):
        check(f"design avoids {item['name']}", not any_match(item["any"], parts.get("Design", "")))
    for item in expect.get("mentions", []):
        check(f"'{item['part']}' mentions {item['name']}", any_match(item["any"], parts.get(item["part"], "")))
    if "answer_starts" in expect:
        first = next((line for line in parts.get("Answer", "").splitlines() if line.strip()), "")
        check("answer starts '" + expect["answer_starts"] + "'",
              bool(re.match(r"^[\W_]*(?:" + expect["answer_starts"] + ")", first, re.IGNORECASE)), first[:60])
    return checks


def load_cases(path: Path = CASES) -> dict[str, dict]:
    return {case["id"]: case for case in json.loads(path.read_text(encoding="utf-8"))["cases"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("case")
    parser.add_argument("answer", type=Path)
    parser.add_argument("--meta", type=Path)
    parser.add_argument("--cases", type=Path, default=CASES)
    args = parser.parse_args(argv)
    case = load_cases(args.cases)[args.case]
    meta = json.loads(args.meta.read_text(encoding="utf-8")) if args.meta else None
    results = score_case(case, args.answer.read_text(encoding="utf-8"), meta)
    for name, passed, detail in results:
        print(f"{'PASS' if passed else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    failed = sum(1 for _, passed, _ in results if not passed)
    print(f"{len(results) - failed}/{len(results)} checks passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

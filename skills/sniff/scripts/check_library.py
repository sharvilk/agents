#!/usr/bin/env python3
"""Check sniff's principle library: every entry complete, graded and sourced.

Offline (default): each category file's entries have every field, a grade of A, B or C, one to three sources each
with a DOI or a URL, and the file ends with a "Considered and cut" section.

Online (--online): each DOI is looked up on Crossref; its year and title must match the citation, and it must not
be retracted.

    python3 check_library.py                 # structure only
    python3 check_library.py --online        # structure, then every DOI on Crossref

Exit 0 when clean, 1 when anything fails. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

LIBRARY = Path(__file__).resolve().parent.parent / "references" / "principles"
CATEGORY_FILES = ["choice.md", "price.md", "framing.md", "effort.md", "attention.md", "social.md",
                  "motivation.md", "memory.md"]
FIELDS = ["Mechanism", "Use for", "Honest use", "Misuse", "Evidence", "Sources"]
CUT_HEADING = "## Considered and cut"
DOI_RE = re.compile(r"(?i)DOI:\s*(?:https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/\S+?)[.)]*\s*$")
URL_RE = re.compile(r"URL:\s*(https?://\S+?)\.?\s*$")
YEAR_RE = re.compile(r"\(((?:19|20)\d\d)[a-z]?\)")
TITLE_RE = re.compile(r"\((?:19|20)\d\d[a-z]?\)\.\s+(.+?)[.?!]\s+(?:\*|In |DOI:|URL:|https?:|[A-Z])")
RETRACTION_TYPES = {"retraction", "withdrawal", "removal"}
CONCERN_TYPES = {"expression_of_concern", "expression-of-concern"}


def split_entries(text: str) -> tuple[list[tuple[str, str]], str | None]:
    """Return (entries, cut_section). An entry is (name, body) for each '### ' heading before the cut section."""
    cut = None
    if CUT_HEADING in text:
        text, cut = text.split(CUT_HEADING, 1)
    parts = re.split(r"(?m)^### +(.+?)\s*$", text)
    entries = [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
    return entries, cut


def field_value(body: str, field: str) -> str | None:
    m = re.search(rf"(?m)^- \*\*{re.escape(field)}:\*\*(.*)$", body)
    return None if m is None else m.group(1).strip()


def source_lines(body: str) -> list[str]:
    m = re.search(r"(?ms)^- \*\*Sources:\*\*.*?$(.*?)(?=^- \*\*|\Z)", body)
    if not m:
        return []
    lines, current = [], None
    for raw in m.group(1).splitlines():
        if re.match(r"^\s{2,}- ", raw):
            current = raw.strip()[2:].strip()
            lines.append(current)
        elif current is not None and raw.strip():
            lines[-1] = lines[-1] + " " + raw.strip()
    return lines


def check_entry(name: str, body: str) -> list[str]:
    problems = []
    for field in FIELDS:
        value = field_value(body, field)
        if value is None:
            problems.append(f"{name}: missing field '{field}'")
        elif field != "Sources" and not value:
            problems.append(f"{name}: empty field '{field}'")
    evidence = field_value(body, "Evidence") or ""
    if evidence and not re.match(r"^[ABC]\b", evidence):
        problems.append(f"{name}: Evidence must start with a grade A, B or C")
    sources = source_lines(body)
    if not 1 <= len(sources) <= 3:
        problems.append(f"{name}: needs 1 to 3 sources, found {len(sources)}")
    for line in sources:
        if not (DOI_RE.search(line) or URL_RE.search(line)):
            problems.append(f"{name}: source has no DOI or URL at its end: {line[:70]}")
        if not YEAR_RE.search(line):
            problems.append(f"{name}: source has no (Year): {line[:70]}")
    return problems


def check_file(path: Path) -> tuple[list[str], dict[str, int], list[tuple[str, str]]]:
    """Return (problems, grade counts, doi citations as (entry name, line))."""
    problems, grades, dois = [], {"A": 0, "B": 0, "C": 0, "entries": 0}, []
    if not path.exists():
        return [f"{path.name}: file missing"], grades, dois
    entries, cut = split_entries(path.read_text(encoding="utf-8"))
    if not entries:
        problems.append(f"{path.name}: no entries")
    if cut is None or not cut.strip():
        problems.append(f"{path.name}: no '{CUT_HEADING}' section, or it is empty")
    elif re.search(r"(?m)^### ", cut):
        problems.append(f"{path.name}: an entry sits after '{CUT_HEADING}', so it is never checked")
    grades["entries"] = len(entries)
    names = [n for n, _ in entries]
    for dup in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"{path.name}: entry '{dup}' appears twice")
    for name, body in entries:
        problems += [f"{path.name}: {p}" for p in check_entry(name, body)]
        grade = (field_value(body, "Evidence") or " ")[0]
        if grade in grades:
            grades[grade] += 1
        dois += [(name, line) for line in source_lines(body) if DOI_RE.search(line)]
    return problems, grades, dois


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2}


def title_matches(cited: str, found: str) -> bool:
    """Most of the cited title's words are in Crossref's, or the cited title is Crossref's plus a subtitle."""
    a, b = words(cited.replace("*", "")), words(found)
    if not a or not b:
        return False
    return len(a & b) / len(a) >= 0.6 or len(a & b) / len(b) >= 0.9


def notice(record: dict) -> str | None:
    """'retracted' or 'concern' when Crossref links such a notice to the work, or its title carries the mark."""
    types = {str(n.get("type", "")).lower() for n in record.get("updated-by") or []}
    titles = " ".join(str(t) for t in record.get("title") or [])
    if types & RETRACTION_TYPES or re.match(r"^\s*(RETRACTED|Retraction|WITHDRAWN)\b", titles):
        return "retracted"
    if types & CONCERN_TYPES or re.match(r"^\s*Expression of concern\b", titles, re.IGNORECASE):
        return "concern"
    return None


def retracted(record: dict) -> bool:
    return notice(record) == "retracted"


def record_years(record: dict) -> set[int]:
    """Every year Crossref gives the work: issued, in print and online. Online-first papers differ by a year or two."""
    years = set()
    for key in ("issued", "published-print", "published-online", "published"):
        parts = (record.get(key) or {}).get("date-parts") or [[None]]
        if parts and parts[0] and isinstance(parts[0][0], int):
            years.add(parts[0][0])
    return years


def _get_json(url: str) -> dict | None:
    """The JSON at url, None on a 404, or RuntimeError after three failed tries."""
    request = urllib.request.Request(url, headers={"User-Agent": "sniff-library-check/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            wait = error.headers.get("Retry-After", "") if error.headers else ""
            time.sleep(int(wait) if wait.isdigit() else 1 + attempt)
            continue
        except (OSError, ValueError):
            pass
        time.sleep(1 + attempt)
    raise RuntimeError(f"unreachable or unreadable: {url}")


def crossref(doi: str) -> dict | None:
    """Crossref's record for a DOI; a DOI registered with DataCite instead (arXiv, Zenodo) is read from there."""
    quoted = urllib.parse.quote(doi, safe="/")
    found = _get_json("https://api.crossref.org/works/" + quoted)
    if found is not None:
        return found.get("message") or {}
    datacite = _get_json("https://api.datacite.org/dois/" + quoted)
    if datacite is None:
        return None
    attributes = (datacite.get("data") or {}).get("attributes") or {}
    return {"title": [t.get("title", "") for t in attributes.get("titles") or []],
            "issued": {"date-parts": [[attributes.get("publicationYear")]]}}


def check_online(dois: list[tuple[str, str, str]]) -> list[str]:
    """dois: (file, entry, citation line). Returns problems."""
    problems = []
    for file, entry, line in dois:
        doi = DOI_RE.search(line).group(1)
        try:
            record = crossref(doi)
        except RuntimeError as error:
            problems.append(f"{file}: {entry}: {error}")
            continue
        if record is None:
            problems.append(f"{file}: {entry}: DOI {doi} not found on Crossref")
            continue
        status = notice(record)
        if status == "retracted":
            problems.append(f"{file}: {entry}: DOI {doi} is RETRACTED")
            continue
        if status == "concern":
            problems.append(f"{file}: {entry}: DOI {doi} has an expression of concern; re-grade or cut it")
        found_title = " ".join(record.get("title") or [])
        found_years = record_years(record)
        cited_year = int(YEAR_RE.search(line).group(1)) if YEAR_RE.search(line) else None
        title = TITLE_RE.search(line)
        if not title:
            problems.append(f"{file}: {entry}: cannot read the cited title, so DOI {doi} can't be matched to it")
        elif not title_matches(title.group(1), found_title):
            problems.append(f"{file}: {entry}: DOI {doi} is '{found_title}', not the cited title")
        if cited_year and found_years and min(abs(y - cited_year) for y in found_years) > 1:
            shown = "/".join(str(y) for y in sorted(found_years))
            problems.append(f"{file}: {entry}: DOI {doi} is from {shown}, cited as {cited_year}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--online", action="store_true", help="also look up every DOI on Crossref")
    parser.add_argument("--library", type=Path, default=LIBRARY, help="the principles folder")
    args = parser.parse_args(argv)

    problems, totals, all_dois = [], {"A": 0, "B": 0, "C": 0, "entries": 0}, []
    seen: dict[str, str] = {}
    for name in CATEGORY_FILES:
        path = args.library / name
        if path.exists():
            for entry, _ in split_entries(path.read_text(encoding="utf-8"))[0]:
                key = entry.lower()
                if key in seen and seen[key] != name:
                    problems.append(f"{name}: entry '{entry}' is also in {seen[key]}")
                seen.setdefault(key, name)
        file_problems, grades, dois = check_file(path)
        problems += file_problems
        for grade, count in grades.items():
            totals[grade] += count
        all_dois += [(name, entry, line) for entry, line in dois]
        print(f"{name:15} {grades['entries']:3} entries  A {grades['A']}  B {grades['B']}  C {grades['C']}")
    print(f"{'total':15} {totals['entries']:3} entries  A {totals['A']}  B {totals['B']}  C {totals['C']}  "
          f"({len(all_dois)} DOIs)")
    if args.online:
        problems += check_online(all_dois)
        print(f"online: {len(all_dois)} DOIs looked up on Crossref")
    for problem in problems:
        print("FAIL " + problem)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())

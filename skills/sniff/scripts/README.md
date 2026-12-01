# sniff's library check

[`check_library.py`](check_library.py) keeps the principle library honest: every entry complete, graded and
sourced, and every source real. It runs before any change to the library merges, and it is what the build
requirement "the library is complete and correct" rests on.

```
 references/principles/<category>.md  ×8
        │
        ▼
 check_library.py ──── offline ────► every entry has Mechanism, Use for, Honest use, Misuse, Evidence, Sources
        │                            Evidence starts with A, B or C (the rule is in references/grades.md)
        │                            1 to 3 sources, each with a (Year) and a DOI or a URL at its end
        │                            no entry twice in a file; the file ends with "## Considered and cut"
        │
        └──── --online ────────────► each DOI looked up on Crossref: not retracted; its title must share 60%
                                     of the cited title's words (or the cited title is Crossref's plus a
                                     subtitle); any of its issued, print or online years within one year;
                                     a DOI not on Crossref is looked up on DataCite (arXiv, Zenodo)
```

## Run it

From the skill's folder. The first checks the structure only, with no network; the second also looks up every DOI on
Crossref (about a minute):

```bash
python3 ./scripts/check_library.py
python3 ./scripts/check_library.py --online
```

It prints one line per category file (entries and grades), a total, then one `FAIL` line per problem, and ends with
`OK` (exit 0) or the count of problems (exit 1). `--library <folder>` checks another folder, which the tests use.

## What each failure means

| Output | Meaning | Fix |
| --- | --- | --- |
| `<file>: file missing` | one of the eight category files isn't there | restore it, or remove it from `CATEGORY_FILES` if the category was merged |
| `<file>: no entries` | the file has no `### ` entries | write them, or merge the category |
| `<file>: no '## Considered and cut' section, or it is empty` | the file doesn't say what was left out | list each candidate cut and why |
| `<file>: entry '<name>' appears twice` | a duplicate entry | merge them |
| `<file>: entry '<name>' is also in <other file>` | the same principle in two categories | keep it in one |
| `<file>: an entry sits after '## Considered and cut', so it is never checked` | a `### ` entry below the cut heading | move it above, or into the cut list |
| `<entry>: missing field '<field>'` / `empty field` | a field line is missing or blank | write it (Misuse may be "Rarely misused.") |
| `<entry>: Evidence must start with a grade A, B or C` | no grade, or another word first | grade it by `references/grades.md` |
| `<entry>: needs 1 to 3 sources, found N` | none, or too many | keep the strongest one to three |
| `<entry>: source has no DOI or URL at its end` | a citation can't be followed | add `DOI: 10.…` or `URL: https://…` |
| `<entry>: source has no (Year)` | the year isn't in `(YYYY)` form | add it |
| `DOI <doi> not found on Crossref` (online) | the DOI is wrong or doesn't exist | find the real DOI, or drop the source |
| `DOI <doi> is RETRACTED` (online) | Crossref links a retraction or withdrawal notice to the paper, or its title starts "RETRACTED", "Retraction" or "WITHDRAWN" | drop the source; if the principle rested on it, re-grade it or cut it |
| `DOI <doi> has an expression of concern` (online) | the publisher flagged the paper without retracting it | re-grade the entry or cut the source |
| `cannot read the cited title` (online) | the citation's title couldn't be found between `(Year).` and the venue, so the DOI can't be matched to it | write the citation in the README's format |
| `DOI <doi> is '<title>', not the cited title` (online) | the DOI points at a different paper | fix the DOI or the title |
| `DOI <doi> is from <year>, cited as <year>` (online) | the year is off by more than one | fix the year |
| `unreachable or unreadable: <url>` (online) | three tries failed: network down, Crossref down, or a reply that wasn't JSON (a 429 waits for its Retry-After) | run again later; offline checks still count |

## Tests

```bash
cd scripts && python3 -B -m unittest test_check_library
```

Some tests feed the checker broken libraries on purpose, so the output includes `FAIL` lines and problem counts;
the run passed when it ends with `OK`.

22 tests cover a good entry, each kind of failure, URL sources, the title match (and a cited subtitle), print and
online years, the retraction, withdrawal and concern checks, the DOI forms, a volume(issue) that isn't a year, an
unreadable title failing closed, an entry after the cut section, the same entry in two files, and the exit codes. On 2026-11-25, 8 bugs planted in copies of the checker (the grade check, an
entry after the cut, cross-file duplicates, the retraction check, the subtitle match, a volume read as a year, a
title that can't be read, and print and online years) were each caught by the tests. The retraction check was also run against Crossref
itself that day: it marks the retracted 2002 paper on deadlines and procrastination (DOI 10.1111/1467-9280.00441,
retraction notice dated 2026-09-02) as retracted, and passes Johnson & Goldstein (2003).

# The principle library

About 70 behavioural principles that matter for product work, written from public sources in sniff's own words. They
are split into one file per category, so a run loads only the categories that fit the design
([routing.md](../routing.md)). Each entry's grade follows [grades.md](../grades.md).

| File | Category | Covers |
| --- | --- | --- |
| [choice.md](choice.md) | Choice & defaults | how options are set up: defaults, how many, how they're grouped, commitment |
| [price.md](price.md) | Price & value | how prices and costs are shown and felt |
| [framing.md](framing.md) | Framing, loss & time | how the same facts read as gains or losses, now or later, certain or risky |
| [effort.md](effort.md) | Effort & usability | steps, fields, load, errors, status: what makes doing the thing hard |
| [attention.md](attention.md) | Attention & salience | what gets noticed, in what order, and when |
| [social.md](social.md) | Social proof & trust | what others do, who says it, and whether it can be believed |
| [motivation.md](motivation.md) | Motivation & habit | starting, keeping going, and coming back |
| [memory.md](memory.md) | Memory & experience | what people remember of an experience, and what they value afterwards |

## The entry format

Every entry has exactly these fields, in this order. [`check_library.py`](../../scripts/check_library.py)
fails if one is missing or empty.

```
### <Principle name>

- **Mechanism:** what happens in people's heads, in one or two plain sentences.
- **Use for:** the kinds of design where it matters.
- **Honest use:** how to apply it so the user would be fine seeing why.
- **Misuse:** the dark-pattern version, or "Rarely misused." when there is none worth naming.
- **Evidence:** <A|B|C>: the claim graded, field or lab, the size of the effect where known, and any failed or
  disputed replication.
- **Sources:**
  - Author, A., & Author, B. (Year). Title. *Journal*, volume(issue), pages. DOI: 10.xxxx/yyyy
```

- One to three sources, each with a DOI that resolves on Crossref (`check_library.py --online` checks every DOI's
  title and year, and that it isn't retracted). Volume, issue and pages are given where known. A source with no DOI
  (a book, a report) gives a stable URL instead: `URL: https://...`.
- Every category file ends with **Considered and cut**: the candidates not included and why (a duplicate, no
  checkable source, not about product behaviour, or visual design rather than behaviour). So nothing is silently
  missing.
- Plain English, sniff's own words. No quotation longer than a short phrase from any source.

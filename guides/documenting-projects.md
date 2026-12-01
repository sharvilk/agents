# Documenting projects: docs as the system of record

This guide is for you if you build software with other people or with agents, and decisions keep getting lost in
chats. It sets one rule, that the repository is the record, and shows what to write down, where it goes, and how to
keep it true. It also covers what to do when a project is public and its plans are not.

## Table of contents

- [The rule](#the-rule)
- [1. Know what to write down and what to leave in the chat](#1-know-what-to-write-down-and-what-to-leave-in-the-chat)
- [2. Put how it works beside the code](#2-put-how-it-works-beside-the-code)
- [3. Keep comments about behaviour](#3-keep-comments-about-behaviour)
- [4. Separate what you saw from what you infer](#4-separate-what-you-saw-from-what-you-infer)
- [5. Habits in brief](#5-habits-in-brief)
- [Checklist](#checklist)

## The rule

The git repository that owns a project is its record. Chats, review threads, terminal transcripts, notes and talks
are ways of working together. They are not documentation.

A conclusion is unfinished until it is in a tracked file, proposed through the project's normal review. A chat may
link to the file for convenience. The file and its history are the authority.

```
 conversation / review / incident / experiment
                   |
                   v
          did it settle something?
            /               \
          no                 yes
          |                   |
   leave it in the chat       v
                       pick the repo and file that own it
                              |
                              v
              update that file and its indexes
                              |
                              v
                 check, commit, review
                              |
                              v
                   git is the authority
```

Keeping a transcript is still worth it: it holds the reasoning and the dead ends. Keep it as a backup of the
conversation, never as the place the decision lives.

## 1. Know what to write down and what to leave in the chat

| Write it down | Leave it out |
| --- | --- |
| Requirements, outcomes, non-goals | Step-by-step narration of what you ran |
| Architecture, data, security and compatibility decisions | Secrets, tokens, keys, environment dumps |
| Rejected options, with the reason and what would reopen them | Raw private material you only analysed |
| Public interfaces: commands, options, settings, errors | Personal paths, process ids, task titles |
| Benchmark method, results, corrections and limits | Unfiltered logs, screenshots, transcripts |
| Incidents and the requirements they produced | Guesses that changed no decision |
| Roadmap changes, open work, deferrals | |
| Policies for dependencies, releases, migrations | |

Write the conclusion with enough provenance to review it. Don't paste a whole chat when a decision, its reason, an
observation and its uncertainty say it.

## 2. Put how it works beside the code

Planning documents (requirements, specs, trackers) say why and when. They get renumbered and go stale. Someone new to
a module, a person or an agent, needs how it works, next to the code.

Every module, and every script or tool someone runs, has a README beside it. One README may cover a folder of
scripts. A user guide somewhere else does not replace it. Write it for a newcomer, and let it be long:

- what it does, and how its pieces connect, in an ASCII diagram;
- what it stores and where;
- worked examples;
- every error it can raise, and what a user sees for each;
- the alerts that watch it.

Write it and update it in the same pull request as the code.

> What happened to me: an agent I was running shipped a backup script with a user guide on how to make and open an
> archive, and no README on how the script works inside. It had taken a README to be something only a module needs,
> and the user guide to be enough.

> What happened to me: one module's README cited spec sections and decision numbers a dozen times. Understanding the
> code meant reading the plans. Stating the substance in the README made it stand alone.

## 3. Keep comments about behaviour

- A comment says what the code does, briefly, and why when that is not obvious. An entry point may carry a short
  diagram or example.
- Don't put tracker ids, planning-document links, ticket or pull-request numbers in source. They rot when the tracker
  renumbers, and in a public repo they point at something readers cannot reach. The reason for a change goes in the
  decision record or the module README, in the same change.
- A comment is not the decision log. Before you say who uses a component, check where decisions are recorded.

> What happened to me: an agent I was running called a component unused because a code comment said so. The decision
> log recorded a consumer. The comment was stale.

## 4. Separate what you saw from what you infer

- Record observation, inference, decision and public claim as four different things. A measurement is not yet a
  cause, a requirement or a marketing claim.
- Say which statements you checked in the code and which you read in a document. Never present an inference about
  what the code does as a fact.
- Words like "faster", "saved" or "reduced" need comparison evidence and a nearby link to its limits. An incident
  seen before the fix is problem evidence, not a before-and-after result.
- Give a substantial document a status (draft, proposed, accepted, superseded), its scope, what it establishes and
  what it does not, and the document that replaces it.
- Before you describe or build a component, find the one document that describes where the whole effort is going
  (its end state, the phases, what each covers) and say where the component sits in it. Keep one such document per
  effort, with the same status legend everywhere.
- Mark an interim or minimal version of something as interim at the top, and say where the full version is
  described.

An evidence record for an incident or benchmark holds: purpose and authorization, environment and time window, how
you collected and attributed, sanitised results, confounders and limits, what it does and does not establish, the
requirements that came out of it, its privacy and publication boundary, and its correction history. For a family of
incidents, keep an indexed folder with stable, sortable names:

```
 docs/evidence/incidents/
 ├── README.md                                      scope, naming, how to add one
 ├── 001-2026-03-04-SLOW-STARTUP-AFTER-UPGRADE.md   the sequence number never changes
 └── 002-2026-03-19-SLOW-STARTUP-ON-LOW-DISK.md     the date is when it was observed
```

Name the observed shape, not an assumed cause.

## 5. Habits in brief

Each of these is a short rule; the reason is in the line.

- **Capture a conclusion in the same pull request as the work.** Name what you learned or decided and what is still
  unknown, put it in the one file that owns it, and check its links, indexes and tests. It is not documented while it
  exists only in a local file or a chat.
- **Give every fact one owner.** Duplicated state is how documents drift. Keep one root README, one roadmap file (never
  a second tracker), one API reference beside the code, and one instructions file with the real rules written in it,
  because an agent should see the rule without following a link. Link to the owner from everywhere else.
- **Keep one progress narrative** for a project that runs longer than a few weeks. A tracker says what state each item
  is in; only a narrative says how the project got here, and its best part is the reversals. It runs from the
  beginning to now, says what each era settled, separates blocked work from queued work, carries a freshness date,
  and never restates item status: where it and the tracker disagree, the tracker wins.
- **Point only at what the reader can open.** A public document carries no link into a private tree and no bare
  citation (an internal decision, phase or finding number): state the substance in place. This covers code comments,
  which ship in published type declarations and source maps. Removing a reference means rewriting the sentence, not
  deleting the id. Check a repo's visibility before you commit documentation to it, keep the scanner's list of private
  names out of the repo it guards, and write a [gate](writing-gates.md) once it goes wrong a second time.
- **Move and correct documents completely.** A move is finished when every consumer has moved: links, indexes,
  instruction files, manifests, tests, ignore paths and public copies. Never rewrite history silently: keep a
  correction, narrow every claim that depended on it, and change a decision with a new one that supersedes it.

## Checklist

- [ ] The conclusion is in a tracked file in the repo that owns it, in the same pull request as the work.
- [ ] There is one owner for each fact, and nothing is duplicated.
- [ ] Each module and script has a README that explains how it works, with diagrams, examples and every error.
- [ ] Comments say what the code does, with no tracker ids or ticket numbers.
- [ ] Observation, inference and claim are labelled, with limits stated.
- [ ] No public document points at something its reader cannot open, and the published source is checked.
- [ ] Anything moved took its links, tests, manifests and indexes along.
- [ ] No secrets, personal paths or raw private material are in the commit.

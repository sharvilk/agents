# agents

The AI-agent kit I use and share. It starts with skills for Claude Code: plain folders you can browse, read and
copy. It also has guides to ways of working with agents, an instructions-file starter to copy, and prompts to paste.
Each skill's own README is its front page.

Everything here is meant to be useful to you, not only to me: each skill, guide, template and prompt works without my
setup, or says plainly what it needs. If something falls short of that,
[an issue](https://github.com/sharvilk/agents/issues) saying so helps; see [CONTRIBUTING.md](CONTRIBUTING.md) for
what to include.

## Start here

In Claude Code, add the marketplace once, then install the skill you want:

```
/plugin marketplace add sharvilk/agents
/plugin install todo-sync@agents
```

Swap `todo-sync` for any Claude Code skill in the tables below (the chat apps' skills are uploaded to those apps
instead). Installing `checkpoint`, `away-loop` or `on-loop` also installs `todo-sync`, which they need. Start a new
session afterwards so the skill is loaded. A skill runs with your permissions, so read it before you install it: each
skill's README says what it reads, writes and runs.

You need Claude Code (the install was tested on 2.1.331), git, and Python 3.8 or later for the helper scripts (the
`todo-sync` and `checkpoint` READMEs state that minimum). It was tested on macOS. Copying a skill without the plugin
system, updating and removing are covered under [Use with Claude Code](#use-with-claude-code).

## Skills

Each Claude Code skill has one category, named by what it is about; the chat apps' skills have a section of their own.

### Sessions

Keeping an agent's work tracked, safe and moving through compactions, restarts and absences. They work in any kind
of project, not only in code.

| Skill | What it does |
| --- | --- |
| [`todo-sync`](skills/todo-sync/README.md) | Keeps each session's todo list complete in its own file, and rebuilds it from the transcript when it goes missing. |
| [`checkpoint`](skills/checkpoint/README.md) | Brings a session to a safe stopping point before a restart, records where it stands, and resumes from that record. |
| [`away-loop`](skills/away-loop/README.md) | Keeps a session working, visibly, while you are away for hours, and gives one summary when you return. |
| [`on-loop`](skills/on-loop/README.md) | Keeps a session working a project's roadmap while you come and go, and logs each decision it makes for you to keep, change or veto. New: its parts were probed, but no full run is reported yet. |

**away-loop or on-loop?** away-loop is for hours away on a plan you approved, and stops at your first message back.
on-loop works a roadmap while you come and go, and logs each decision for you to keep, change or veto. Each README
has a section comparing the two.

### Engineering

Reviewing and building software: plans, pull requests and code.

| Skill | What it does |
| --- | --- |
| [`crossfire`](skills/crossfire/README.md) | Reviews a plan, design doc, pull request or open decision before you build it, with independent read-only reviewers and a fixed gate. |
| [`pr-review`](skills/pr-review/README.md) | Reviews a pull request, or a branch before one exists, the way a careful colleague would: traces each changed flow, checks callers outside the diff, has independent agents try to disprove every serious finding, and drafts a report with proof. It never posts on its own. Measured blind against Claude Code's built-in `/code-review`; how it compares with other reviewers is in its [COMPARISON.md](skills/pr-review/COMPARISON.md). |

### Product

What users see and do, and whether the push to do it is honest.

| Skill | What it does |
| --- | --- |
| [`sniff`](skills/sniff/README.md) | Checks or writes anything a person sees and then acts on (a screen, flow, email, push or button) for whether it gets them to do the right thing, honestly: at most five fixes graded by evidence, and the tactics it rejected and why. |

### Skills for the chat apps

Not Claude Code skills: these are uploaded as ZIPs to the ChatGPT and claude.ai chat apps, and are not installed
with the plugin system.

| Skill | What it does |
| --- | --- |
| [`chat-apps`](skills/chat-apps/README.md) | Save a long ChatGPT or claude.ai chat as a ZIP and continue it in a new one. claude.ai: any plan, with code execution on. ChatGPT: saving needs Business, Enterprise, Healthcare or Edu (re-checked on 2026-12-02); other plans can continue from a ZIP. Mac filing in a private GitHub repo is optional. |

## Guides

Ways of working you read, as opposed to skills an agent runs. The [guides index](guides/README.md) lists them.

| Guide | What it is for |
| --- | --- |
| [Writing your own gates](guides/writing-gates.md) | Turning a mistake you keep fixing by hand into a check that runs by itself, and keeping that check honest. |
| [Documenting projects](guides/documenting-projects.md) | Making the repository the record of decisions, so nothing important lives only in a chat. |
| [Instructing your coding agents](guides/instructing-coding-agents.md) | What a standing instructions file is for, how to write a rule an agent follows, and the rules worth having. |
| [Working with subagents](guides/working-with-subagents.md) | When a subagent is worth its cost, how to brief and verify one, and how to run an adversarial review. |
| [Backing up your Claude Code folder](guides/backing-up-claude-code.md) | Backing up settings, skills, memory and transcripts to a private remote, keeping transcripts private, and rotating a secret that lands in a chat. |

## Templates

Files to copy into your own project and fill in.

| Template | What it is for |
| --- | --- |
| [`AGENTS-starter.md`](templates/AGENTS-starter.md) | A short starter for your agent's instructions file: commands, rules with reason and trap, an optional menu. |

## Prompts

[Operating prompts](prompts/README.md) are short prompts you paste to an agent at a given moment, such as after a
merge that deploys or when a review has returned findings. Five are written out; the rest point to the skill or guide
that covers them.

## Use with Claude Code

Each skill installs as a Claude Code plugin; the two commands are under [Start here](#start-here).

**Without the plugin system**, copy the skill's folder, `skills/<name>/`, to `~/.claude/skills/<name>/` (or to
`$CLAUDE_CONFIG_DIR/skills/<name>/` if you set that variable). The exception is `skills/chat-apps/`: its skills are
for the chat apps and are uploaded there, never copied into Claude Code. `checkpoint`, `away-loop` and `on-loop` need
`todo-sync` copied too. `crossfire` also uses its two agent files, copied from `skills/crossfire/agents/` to
`~/.claude/agents/`: they are recommended, because they make its reviewers read-only. `sniff` uses its checker agent
the same way, copied from `skills/sniff/agents/` to `~/.claude/agents/`. `pr-review` needs its three agent files
copied from `skills/pr-review/agents/` to `~/.claude/agents/`, and one line of its `SKILL.md` changed for a copied
install: its README's [Install](skills/pr-review/README.md#install) says which.

**To update**, open `/plugin`, go to Installed and choose "Update now", or run `claude plugin update <name>@agents`
in a shell. Auto-update is off by default for a third-party marketplace; turn it on from `/plugin` under
Marketplaces.

**To remove a skill**, run `/plugin uninstall <name>@agents`. Uninstalling `checkpoint`, `away-loop` or `on-loop`
leaves `todo-sync` installed, since it came in as their dependency; `claude plugin prune` removes dependencies that
no installed plugin needs any more ([plugin dependencies](https://code.claude.com/docs/en/plugins/dependencies.md)).

## Use with other agents

The skills are written for Claude Code and use its features: scheduled jobs in `away-loop` and `on-loop`, subagents
and agent files in `crossfire`, `sniff` and `pr-review`, hooks in `pr-review`, and the variables that give the session
id and the skill's own folder (`${CLAUDE_SESSION_ID}`, `${CLAUDE_SKILL_DIR}`) in `todo-sync` and `checkpoint`. The
instructions are plain Markdown that another agent can read, but those parts need that agent's own equivalents.

## Layout

```
 skills/
 ├── todo-sync/
 ├── checkpoint/
 ├── away-loop/
 ├── crossfire/          its two reviewer agents are in crossfire/agents/
 ├── on-loop/
 ├── sniff/              its checker agent is in sniff/agents/
 ├── pr-review/          its three agents are in pr-review/agents/, its hooks in pr-review/hooks/
 └── chat-apps/          skills for the ChatGPT and claude.ai apps, uploaded as ZIPs; not a plugin
 guides/
 ├── README.md           the index of guides
 ├── writing-gates.md
 ├── documenting-projects.md
 ├── instructing-coding-agents.md
 ├── working-with-subagents.md
 └── backing-up-claude-code.md
 templates/
 └── AGENTS-starter.md   copy to your project root as AGENTS.md
 prompts/
 └── README.md           the operating prompts
 .claude-plugin/marketplace.json     the only plugin packaging file; Claude Code installs from it
```

## Contributing

This repo is generated from a private source and is never edited by hand. A fix or a change is made at the source,
exported, and arrives here as a pull request.

Issues are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). A pull request is read as a proposal and re-made at the
source, with credit. To report a vulnerability privately, see [SECURITY.md](SECURITY.md). Everyone taking part
follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## License

[Apache-2.0](LICENSE).

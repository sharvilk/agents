# Backing up your Claude Code folder

It also covers keeping your transcripts private, and what to do when a secret lands in a chat.

It is for you if you use Claude Code enough that losing your settings, skills, memory and past sessions would cost
you real work. All of it lives in one folder on one disk, and Claude Code does not back it up for you. You need plain
git, a private remote, your operating system's scheduler and a way to be alerted when a run fails. If you chunk huge
transcripts (rule 2), you also need `zstd`. The commands below are for a macOS or Linux shell.

> The smallest version that works. If you do nothing else: (a) raise `cleanupPeriodDays` so the sweep stops
> deleting old transcripts (the CLI itself suggests `3650`; checked on one version, see rule 1), and (b) make sure a
> whole-disk backup, such as Time Machine on a Mac, covers the folder. The rest of this guide adds a version history
> and an off-site private copy.

## Table of contents

- [1. Know what the folder holds](#1-know-what-the-folder-holds)
- [2. Back it up with git on a schedule](#2-back-it-up-with-git-on-a-schedule)
- [3. Check that the backup actually ran](#3-check-that-the-backup-actually-ran)
- [4. Keep the remote private](#4-keep-the-remote-private)
- [5. When a secret lands in a chat, rotate it](#5-when-a-secret-lands-in-a-chat-rotate-it)
- [6. Getting one thing back](#6-getting-one-thing-back)
- [Checklist](#checklist)

## 1. Know what the folder holds

Claude Code keeps its state under `~/.claude` (or the folder `CLAUDE_CONFIG_DIR` names). Sort it into what is worth
keeping and what is cache.

| Keep | Leave out |
| --- | --- |
| `settings.json`, `CLAUDE.md`, `keybindings.json` | `cache/`, `downloads/`, `telemetry/` |
| `skills/`, `agents/`, `commands/`, `plans/` | `sessions/`, `session-env/`, `shell-snapshots/` |
| Transcripts: `projects/<project>/<session>.jsonl` | `plugins/`, `ide/` |
| Memory: `projects/<project>/memory/` (a per-machine copy, rule 2) | `file-history/`, `backups/` (reasons below) |
| Todo lists, if you keep them in the folder | `.claude.json` and any credential file |
| `history.jsonl`: every prompt you typed (keep a copy) | `debug/`, `paste-cache/`, `image-cache/`, `usage-data/` |
| | `stats-cache.json`, `remote-settings.json`, `policy-limits.json` |
| | `uploads/`, `feedback-bundles/` |

`file-history/` holds the checkpoints behind `/rewind`: copies of files Claude edited, which can include `.env`
contents. `backups/` holds Claude Code's own rolling copies of the state file `.claude.json`, unredacted. Leave all
of these out. `history.jsonl` is not cache: it holds every prompt you typed. Ignore it at its own path and copy it
into a folder named for the machine, as you do with memory (rule 2).

The extra leave-outs are logs and caches that Claude Code's own folder reference describes: `debug/` (debug logs),
`paste-cache/` (large pastes), `image-cache/` (attached images, older versions), `usage-data/` (generated `/insights`
reports), `stats-cache.json` (usage counts), and `remote-settings.json` and `policy-limits.json` (cached copies of your
organization's settings). `uploads/` (files you attached from the web or mobile app) and `feedback-bundles/`
(transcript archives written by `/feedback`) are usually copies of files and transcripts you already have
elsewhere. The folder changes between versions, so check
[the folder reference](https://code.claude.com/docs/en/claude-directory) on your version.

On macOS, Claude Code keeps your login in the Keychain, which is why a leave-out list is safe there. A leave-out
list is safe only when credentials are kept elsewhere. If your login is in the folder (a `.credentials.json`),
leave it out by name, and look for it in the first staged list (rule 2).

Two traps sit in this table. First, Claude Code deletes old transcripts by default. The default of
`cleanupPeriodDays` is 30 days, the sweep runs when a session starts, and it also removes each session's
`subagents/` and `tool-results/`. Set it to a number of years, such as `3650`, so that your backup, not the sweep,
decides what history you keep. This was checked against Claude Code 2.1.228, so confirm it on your version. Second,
the state file `.claude.json` can hold tokens for your MCP servers. By default it sits beside the folder
as `~/.claude.json`; with `CLAUDE_CONFIG_DIR` set it sits inside the folder. Leave it out either way.

> What happened to me: I lost a laptop once and every Claude Code conversation on it, because the transcripts
> lived only on that disk.

## 2. Back it up with git on a schedule

A transcript is a file that only ever grows, so git suits it. Every commit keeps a version, and a file you delete
by mistake is still in history. The repo grows with every chat, so plan for disk, and repack it now and then.

```bash
git -C ~/.claude init -b main
git -C ~/.claude remote add origin git@github.com:YOU/claude-backup.git
```

Create that remote as a **private** repository first (rule 4). Then write a `.gitignore` in the folder with the "leave
out" column above. Anchor named paths to the root, as `/history.jsonl`: an unanchored name matches at every level,
including a copy you keep on purpose in a subfolder. Leave credential patterns (`.env`, `*.pem`, `.credentials.json`)
unanchored, so they match in every subfolder, such as a `.env` inside a skill.

Memory is real work, and the source of a conflict if you use more than one machine: each machine's `MEMORY.md` is
one shared index file. Ignore `projects/*/memory/` in place. Instead, on each backup run copy it into a folder named
for the machine, such as `memory-backup/<machine>/<project>/`. Machines then write different paths, and nothing
conflicts. The machine name must be unique and stable: one job lost the tool that computed it and every machine's
name became "unknown", which put two machines on the same path. Do not leave it out of the backup: in one measurement,
9 of 121 memory files had no other copy.

Before the first commit, stage by hand and read the list, because the first push cannot be taken back:

```bash
git -C ~/.claude add -A
git -C ~/.claude diff --cached --name-only
find ~/.claude -type f -size +100M -not -path '*/.git/*'
```

The second command lists every file the commit would hold; the third lists files too big to push. If either shows
anything shaped like a credential or a `.env`, or a file over 100 MB, add it to `.gitignore`, unstage
with `git -C ~/.claude reset -q`, then stage and read again. Commit only a clean list. Fixing `.gitignore` after
a commit leaves the file tracked, and one over-limit file, once committed, is rejected on every later push.

Git commits two things as pointers, not files. A folder that is its own git repository, such as a cloned skill, is
committed as a pointer to a commit, and a restore test shows it empty. A symlink is committed as the link itself: a
restore on the same machine still opens the original files, so the test looks complete while the backup holds nothing
behind the link. Back such a folder up at its own remote, and a symlink's target where it lives.

Run one job a day from cron or your OS's scheduler. It commits everything and pushes, and it must do four things:

1. Retry a failed push a few times, with growing waits, then exit non-zero and show a notification. A failure that
   says nothing is how a backup dies unseen.
2. Take a lock, so two runs never overlap, for example when a laptop wakes and runs every missed job at once.
3. Refuse to stage a file over GitHub's 100 MB limit. One such file is rejected on every later push, and that
   blocks the backup of everything else. Archive a huge transcript in compressed chunks instead, and record each
   file's size,
   hash and chunk count when you do, since the restore depends on them.
4. Name its own `PATH`. A scheduler hands a job a minimal one, and a tool installed elsewhere (such as `zstd`) is
   "not found" in the job although it works in your shell.

Restore a chunked transcript with care. Join the chunks in name order, decompress to a temporary name, compare the
size and hash with what you recorded when you chunked it, and only then move it into place. Never decompress with a
shell redirect onto the real name: the redirect empties the target before the command runs, so a damaged chunk set
destroys a good transcript. Tested on purpose, that procedure cut a good 60,000-line file to 13,594 lines. Count the
chunks too, since a missing one is otherwise silent.

Why a schedule and not a hook after every turn: a hook pushes a growing repo on every turn and so amplifies any
problem. Concurrent pushes, each allocating gigabytes of memory against a large repo, once crashed a machine, and a
hook that failed did so silently.

## 3. Check that the backup actually ran

A second job, run a few times a day and separate from the first, checks the result. The first job can stop, and a
check inside it stops with it. The check asserts three things:

| Check | Fails when |
| --- | --- |
| The stamp of the last confirmed push is under about a day old | The job stopped running |
| The remote branch equals your local `HEAD`, from `git ls-remote origin main` | Commits succeed but pushes fail |
| The remote is still private, from the host's API | Someone changed its visibility |

Have the job write a stamp (a time and the pushed commit) only after it confirms the push landed (and never on an
incomplete run), and judge the
stamp's age. A commit-age check suits only someone who uses Claude Code every day: a quiet day makes no commit, and
the check then false-alarms. Read the remote before you read the stamp, since a job withholds its stamp on any
incomplete run, even when the push landed. Comparing the remote with `HEAD` is what catches commits
that succeed while pushes fail.

Capture the `ls-remote` exit status apart from its output. Piped into another command, a timeout, a refused login
and a deleted branch all look like empty output. Let the check print a line every run, even when all is well, so
that silence means it stopped. Have it run every test and name every failure in one notification, or one alarm
will hide another.

> What happened to me: my backup failed silently for nine days before it was noticed. A second blind spot turned up
> later: a monitor that checked only the age of the last commit read healthy while a push had failed.

A backup is also unproven until you have restored from the remote copy, not the local one, into a scratch folder.
Do that once, and again after you change the setup or update Claude Code, which can move where it stores data.

## 4. Keep the remote private

A transcript records whatever you paste and whatever a tool prints, as plain text. An API key from a pasted
`.env`, a token a command echoed and a password you typed are all in it. So:

- Make the remote private, and check that on every run (rule 3). A public backup repo publishes every chat.
- Know the limit of a credential guard. Checking staged file names against `.env`, `*.pem` or `.npmrc` is a good
  second wall after the `.gitignore`, but it matches names, not contents. A secret printed into a transcript
  passes it.
- Keep secrets out of transcripts in the first place. Tell your agents, in your instructions file and in every
  brief you hand a subagent, never to print a secret or anything that may hold one: no `env` or `printenv`, no
  config dumps such as `git config --list`, no `cat` of a credential file. Read the one key you need, or test that
  a value is set with `[ -n "$TOKEN" ]`.

## 5. When a secret lands in a chat, rotate it

The transcript is on disk and, after the next push, in the backup's history. You cannot un-push it. From the moment
you pasted the secret, treat it as public. Rotating the secret is the fix. Purging history is optional.

1. Revoke or rotate it at its provider now. Put the new value in your secret store, never in a chat.
2. Update everything that used the old value: CI secrets, your shell's secrets file, deployed services.
3. Look in the provider's logs for any use of the old value between the paste and the revoke.
4. Find where it sits, without printing it into another chat. Use a short unique prefix, since a full secret typed
   into a command lands in your shell history:
   ```bash
   grep -rl --fixed-strings -- "PREFIX" ~/.claude/projects
   ```
5. Purging is optional. It rewrites history of the backup repo and needs a force-push, and a mistake can destroy
   chats. Never rewrite history casually. Do it only on purpose, on a fresh clone with `git filter-repo`, and
   compare before you replace anything. Pause the backup job first, and replace the folder's history with the
   rewritten one before the job runs again, or its next push fails or undoes the purge. Anyone who cloned earlier,
   a second machine included, keeps the old history. Deleting the live session file
   only changes this machine: old commits still hold it.

You know it worked when the provider rejects the old secret with an unauthorized error and its logs show no use of
it after the revoke. If you purged, a search of history in a fresh clone prints no commit. The command prints hashes
only, never the
secret:

```bash
git -C FRESH_CLONE log --all --format=%h -S 'FIRST_CHARACTERS_OF_SECRET'
```

## 6. Getting one thing back

Each backup is a commit, so every earlier version of every backed-up file is still there, unless the file was
created and deleted between two runs. Quit the Claude Code session that uses the file first, because an app still
writing to a file may overwrite what you put back (expected; untested).

Deleted, and no backup has run since:

```bash
git -C ~/.claude restore -- 'PATH'
```

Deleted, and a backup already recorded that. Take the version from just before the deletion:

```bash
c=$(git -C ~/.claude log -1 --diff-filter=D --format=%h -- 'PATH')
git -C ~/.claude restore --source="${c}^" -- 'PATH'
```

Damaged, and you want an older day's version. List the versions, move the bad copy out of the folder so that the
next backup does not commit it, then restore one:

```bash
git -C ~/.claude log --format='%h %cd' --date=short -- 'PATH'
git -C ~/.claude restore --source=HASH -- 'PATH'
```

To list what was deleted lately:

```bash
git -C ~/.claude log --since=30.days --diff-filter=D --name-only -- 'projects/*.jsonl'
```

To find a chat by words in it, search the disk, then the backup as it was on a day the chat still existed
(`COMMIT` is the last backup from that day):

```bash
grep -l -i -F 'words' ~/.claude/projects/*/*.jsonl
git -C ~/.claude grep -l -i -F 'words' COMMIT -- 'projects/*.jsonl'
```

To get a memory file back, copy it from the machine's folder in the backup into
`~/.claude/projects/<project>/memory/`. A mirror follows deletions, so a memory you deleted later is only in its
history: find the last commit that had it with `git log`, and read it with `git show COMMIT:PATH`.

If chats vanished without you deleting them, check `cleanupPeriodDays` in `settings.json` before restoring,
or they will go again.

## Checklist

- [ ] Set `cleanupPeriodDays` to years, not the default 30 days.
- [ ] Make the folder a git repo with a `.gitignore` that anchors named paths to the root and leaves credential
      patterns unanchored.
- [ ] Create the remote as private, and check that on every run.
- [ ] Read the first commit's file list before the first push.
- [ ] Schedule one daily job: lock, retry, a fixed `PATH`, a size guard and a loud failure.
- [ ] Add a second wall at staging that unstages credential-shaped file names, and remember it misses secrets inside
      transcripts.
- [ ] Run a separate check that the remote equals `HEAD`, that prints a line on every run.
- [ ] Restore once from the remote into a scratch folder, and again after changes.
- [ ] Tell your agents never to print a secret, and put that in every subagent brief.
- [ ] If a secret lands in a chat, rotate it first, check the provider's logs, and purge only on purpose.

# CI and workflow files

Load when the diff touches CI: workflow files (`.github/workflows/**`), composite or local actions (`action.yml`), or
scripts that CI runs.

A workflow runs with the repository's secrets and token, often on input an outsider controls. Treat each changed
workflow as a trust boundary and trace what an outsider can put into it: a PR title, branch name, PR body, commit
message, a fork's code, an artifact, a cache entry. Source: GitHub's
[secure use reference](https://docs.github.com/en/actions/reference/security/secure-use).

Read the repository's own settings before judging. GitHub changed Actions defaults in 2026, and the defaults differ
by repository type, so never assume one. The notes behind this pass saw two changes: workflow lockfiles became
generally available on 2026-10-28 (a lockfile records the exact commits a workflow runs, and GitHub says it does not
decide whether a dependency is safe), and `pull_request_target` was announced as blocked by default for public
repositories from 2026-12-02 unless an Actions policy allows it, with private and internal repositories outside that
default. Whether the block took effect was not confirmed. Check for a lockfile (`.github/workflows/actions.lock`)
and read the Actions policy and token settings in the repository if you can; if you cannot read them, say so and say
in the finding what you assumed not to know. Both calls are read-only:

```bash
gh api repos/{owner}/{repo}/actions/permissions
gh api repos/{owner}/{repo}/actions/permissions/workflow
```

The first returns `enabled`, `allowed_actions` and `sha_pinning_required`; the second returns
`default_workflow_permissions` and `can_approve_pull_request_reviews`. They may need admin rights: say what was not
readable.

## Checks

- **Script injection from untrusted context.** An expression such as `${{ github.event.pull_request.title }}`,
  `github.head_ref`, the PR body, a commit message or an issue title used inside a `run:` script (or
  `actions/github-script`) is pasted into the shell before it runs. Fix: assign the value to an environment variable
  and read `$VAR` in the script, or pass it as an argument to a JavaScript action. BLOCKER when the workflow also has
  secrets, a write token or a publish step; CRITICAL otherwise. Example: the 2025 Nx compromise began with a
  `pull_request_target` workflow that echoed the unsanitised PR title
  ([Nx postmortem](https://nx.dev/blog/s1ngularity-postmortem)).
- **`pull_request_target` and `workflow_run` running untrusted code.** These triggers can have write access and
  secrets, and GitHub's guidance is that they must not check out untrusted code. The usual hole is a checkout of the
  PR head (`ref: ${{ github.event.pull_request.head.sha }}` or `head.ref`) followed by a step that runs anything from
  it: a build, tests, a script, `npm install`. A later step that runs the checked-out files completes the hole.
  BLOCKER. Also check `issue_comment`, which zizmor lists with them as a dangerous trigger. Prefer a split: an
  unprivileged `pull_request` workflow that uploads an artifact, and a `workflow_run` workflow that only reads it as
  data.
- **Unpinned third-party actions.** `uses: owner/action@v4` or `@main` can be moved or replaced. Third-party actions
  should be pinned to a full commit SHA that comes from the action's own repository and not a fork, or covered by
  a lockfile if the repository uses one. IMPORTANT for third-party, MINOR for GitHub-owned actions. Example: in March
  2025 the `tj-actions/changed-files` action was compromised and leaked secrets from the workflows that used it
  (CISA alert, CVE-2025-30066:
  <https://www.cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-tj-actionschanged-files-cve-2025-30066-and-reviewdogaction>).
  A pinned SHA is not covered by Dependabot alerts, so note who will update it.
- **Broad `GITHUB_TOKEN` permissions.** A workflow or job with no `permissions:` block inherits the repository
  default, and `permissions: write-all` or a broad `contents: write` is rarely needed. Ask for least privilege:
  `contents: read` at the top, and widen per job only where needed. IMPORTANT; CRITICAL on a workflow that runs
  untrusted input.
- **Persisted checkout credentials.** `actions/checkout` has a `persist-credentials` input that defaults to `true`
  ([README](https://github.com/actions/checkout)), which leaves the token on disk for later git commands (v6 and later
  keep it in a file under `$RUNNER_TEMP` rather than directly in `.git/config`), and zizmor's `artipacked` audit flags a
  checkout whose credentials end up in an uploaded artifact. Ask for `persist-credentials: false` where the job does not
  push. IMPORTANT where later steps run untrusted code, or the credential file or the checkout folder is uploaded; MINOR
  otherwise.
- **Cache poisoning.** Privileged triggers share the main branch's cache. A workflow that restores a cache in a
  release or publish job, or that writes a cache from a privileged trigger on untrusted input, lets a PR plant files
  in it. IMPORTANT; CRITICAL for a release or publish workflow.
- **Long-lived secrets where OIDC fits.** A cloud key or registry token stored as a repository secret for a
  workflow that could use OIDC (`id-token: write`) or the registry's trusted-publisher feature. Raise it at IMPORTANT,
  worded as a suggestion to move to OIDC; it also shrinks what an injection can steal.
- **Secrets reachable by untrusted code.** A job that has secrets (an `env:` with a secret at workflow
  scope, a deploy or publish step) and also runs code from a fork or a PR head. Pass a secret only to the
  step that needs it, never at workflow scope. BLOCKER if the code is untrusted; IMPORTANT otherwise.
- **No code owner for workflows.** GitHub's guidance is to list `.github/workflows` in CODEOWNERS so a workflow
  change needs the right review. Read CODEOWNERS from the base branch. MINOR; IMPORTANT if the PR itself changes
  workflows and the repository has none.
- **Self-hosted runners on public PRs.** GitHub's
  [secure-use page](https://docs.github.com/en/actions/reference/security/secure-use) says self-hosted runners
  "should almost never be used for public repositories", because anyone who can fork and open a PR can run code on
  them. BLOCKER where a workflow that runs on a pull request from a fork targets a self-hosted runner.
- **Scripts that CI runs.** Apply the checks in `security.md` to a changed script under `scripts/` or `ci/` that a
  workflow calls, especially command injection from arguments or environment values that carry untrusted text.

A workflow flaw is only a finding when the trigger really lets an outsider reach it. Name the trigger and the
untrusted value, and trace it to the step. If the workflow runs only on `push` to a protected branch or on
`workflow_dispatch` by a maintainer, say so and lower the severity.

## Tools (optional)

If `zizmor` or `actionlint` is installed, run it on the changed workflow files only. If it is absent, skip it without
stopping the review.
zizmor's audits cover template injection, dangerous triggers, excessive permissions, cache poisoning, `artipacked` and
unpinned actions ([audits](https://docs.zizmor.sh/audits/)); actionlint checks workflow syntax and expressions. Their
output only corroborates what you traced; silence from either is not clearance, and a hit you cannot trace to an
attacker-reachable path is a question, not a finding.

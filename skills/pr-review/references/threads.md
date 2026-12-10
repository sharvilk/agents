# Existing review threads

Load this when the PR already has review comments or reviews, and in every re-review.

## Gather the comments

```bash
gh api repos/{owner}/{repo}/pulls/<number>/comments --paginate
gh api repos/{owner}/{repo}/pulls/<number>/reviews --paginate
```

`gh` fills `{owner}` and `{repo}` from the current directory's repository, or from `GH_REPO`. `gh api` has no `-R`:
for a PR in another repository, write its owner and name into the path (`repos/OWNER/REPO/pulls/...`) or set
`GH_REPO=OWNER/REPO` on the call, or the threads come from the wrong repository. The first call returns the inline
review comments, the second the review-level summaries. Drop bot authors: an account whose type is `Bot`, or whose
login ends in `[bot]`. Keep a bot's finding only if you decide to cite it as evidence, and say so.

## Read the state of each thread (GraphQL)

Always make the two REST reads above first; the PR's `reviewDecision` is not a thread read. If they show no review
comments and no reviews, skip the GraphQL query and say so.

The REST calls do not say whether a thread is resolved or outdated. GraphQL does. Reading needs no go:

```bash
gh api graphql --paginate -F owner=OWNER -F name=REPO -F number=<number> -f query='
  query($owner: String!, $name: String!, $number: Int!, $endCursor: String) {
    repository(owner: $owner, name: $name) {
      pullRequest(number: $number) {
        reviewThreads(first: 100, after: $endCursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            id
            isResolved
            isOutdated
            path
            line
            comments(first: 20) {
              totalCount
              nodes { author { login } body url createdAt }
            }
          }
        }
      }
    }
  }'
```

- `isResolved`: the thread was marked resolved.
- `isOutdated`: newer commits changed the lines the comment sits on. An outdated thread may still be valid; read the
  current code before you decide.
- `comments.totalCount` above 20 means the thread has more replies than the query returned; fetch the rest before you
  judge it.

Reading threads changes nothing. Resolving a thread (the `resolveReviewThread` mutation) is a write: only on the user's
go, and never as part of a review run. A reply to a thread is posted only on a go that names it.

Group by author, file path and state. If a thread's state cannot be read (a permission error, a failed call), say so
rather than guessing.

## Assess each thread

For each human reviewer comment:

1. State the concern in one line.
2. Read the author's reply, if any. Is the reasoning sound?
3. **Verify the reply in the code.** If the author says "this cannot be null because the caller checks", "that row
   is always created first", or "this is covered by the migration", open the code and confirm. A claim about the
   data model or the architecture is checked against the real files, never taken on trust.
4. Mark the thread **Sound**, **Partially correct** or **Incorrect**, with the reason and a file:line. Flag a concern
   that was dismissed without adequate justification, and one that the latest commits no longer apply to (an
   outdated or resolved thread whose point is now moot).
5. Anything open and still valid that your own review did not already find becomes a finding, with credit to the
   reviewer in the comment ("echoing @reviewer's point above").

The result is the first of the report's two core tables (see `report.md`). If there are no human threads, say so in
one line instead of an empty table.

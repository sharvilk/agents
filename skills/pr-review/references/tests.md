# Tests

Load this when the diff adds or changes tests, or adds logic without tests.

A green test that asserts nothing protects nothing. Check quality, not presence.

- **Coverage of what you found.** Do the tests cover the critical paths from your trace and the failure cases, not
  only the happy path? Do fixtures match the current model shape?
- **Assertion strength.** Would the test fail if the logic were wrong? Reject tautologies: `expect(mock)` called
  with no assertion on output, a snapshot used in place of an assertion on logic, an assertion on what a mock
  returned instead of what the code under test produced.
- **Mutation mindset.** For each new branch or boundary, picture flipping `>=` to `>`, deleting a guard or
  returning early. Does any test go red? If every test stays green, the coverage is theater; name the missing case.
- **Boundaries.** For a new numeric or collection input: 0, 1, N, N+1; limit minus one, limit, limit plus one;
  for pagination, empty, one item and an exact page boundary.
- **Test-double misuse.** Mocking the unit under test itself, or mocking so deeply that the test only checks the
  wiring of the mocks.
- **Test the real boundary.** If input is coerced by a validation layer (strings in, numbers out), assert on the
  coerced value with realistic string input, and check the type, not only the value.
- **Time and randomness.** Tests that read the real clock or random source rot as time passes or flake. Expect them
  to be faked or injected.
- **Isolation.** No shared mutable state between cases; order must not matter; no leftover files or rows.
- **Labels match behaviour.** A test file named as a unit test that talks to a real database, or an "integration"
  test that mocks everything, will be run in the wrong place or hang. Check the label against what it does.

## Test tampering (tests changed in the same PR as the code)

A PR that changes behaviour and also changes the tests that check it can make a green run mean nothing. Coding agents
have been seen hardcoding expected test data and editing or deleting test files to get a pass
([EvilGenie](https://arxiv.org/html/2511.21654v1)). Look at the diff of every existing test file, removed lines first,
and for each changed test ask what behaviour it used to pin.

- **Removed or loosened assertions.** A deleted `expect`, an exact match turned into `toBeTruthy`, `toContain` or a
  type check, a tolerance widened, a count assertion dropped.
- **Expected values edited to match new output.** The old value was the contract. Find the production change that
  moved it and ask whether that move was intended. A changed expected value with no matching change in the stated
  behaviour is a finding.
- **Skip, only, xfail and todo.** A new `.skip`, `.only`, `xit`, `it.todo`, `@pytest.mark.skip`, `xfail`, `t.Skip()`,
  `#[ignore]`, or a test commented out. `.only` also silences every other test in the file.
- **Deleted tests or files**, and a test whose body shrank to nothing.
- **Snapshots regenerated** with no stated reason. Read the snapshot diff: a regenerated snapshot that changed
  behaviour hides it.
- **Mocks widened until the test cannot fail.** A mock that now returns whatever the code under test needs, a
  stubbed-out call that used to be exercised, a catch-all matcher.
- **Implementation that hardcodes the test data.** A branch in production code that checks for the exact input or
  fixture a test uses, or special-cases a test value, to return the expected answer.

How to look: read every test file in `pr.diff` (step 2 of `SKILL.md`; or the saved diff), in full, the `-` lines before
the `+` lines. A test diff too big to read in one pass is a layer with its own finder (`agents.md`, "Large PRs"). If a
test change has an honest reason (a renamed API, a corrected wrong expectation), the PR text or a commit message should
say so; if it does not, ask.

A weakened test that hid a behaviour change is at least IMPORTANT. A skipped or deleted test on a critical path
(money, auth, data loss, a migration) is CRITICAL. A skipped or loosened test with a stated reason is MINOR.

## Tests that can pass without testing

A test that cannot fail is a finding even when nothing was tampered with:

- it returns early or skips under some condition (running as root, on CI, on a platform, when a tool is missing)
  without marking itself skipped;
- it asserts nothing on some path;
- it depends on timing (a short deadline, a sleep) and will flake;
- the runtime flags or versions it needs are newer than what the project declares it supports.

MINOR; IMPORTANT when the untested path is the one the PR changes.

## Project conventions

Read the project's own test rules (file suffixes and locations, which tests may touch real services, time-mocking
helpers, whether lint suppressions or `any` are allowed in tests) from `AGENTS.md` or `CLAUDE.md`, and enforce
exactly those. With no written rules, sample 3 to 5 neighbouring tests (see `codebase.md`) and match them. Do not
bring a suffix or layout convention from another project.

## Severity

A missing test for a critical path you identified (money, auth, data loss, a migration) is IMPORTANT. A missing
edge-case test is MINOR. New logic with no tests, as a design observation, belongs to the smells pass and is a
SUGGESTION.

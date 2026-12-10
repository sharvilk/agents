# Dependencies

Load this when the diff changes a manifest or lockfile (`package.json`, `requirements.txt`, `go.mod`,
`Cargo.toml`, `Gemfile`, and so on) or adds binary assets. The details below use the npm ecosystem; apply the same
questions in another.

Never install, update or run a package's scripts to answer a question here without the user's go. Read the registry,
the lockfile and the files already on disk.

For every new entry:

1. **What job does it do?** Name the category: hashing, HTTP client, dates, validation, ids, logging, CSV,
   compression, caching, image work, parsing, crypto.
2. **Is a library already doing that job here?** Search the codebase for current use of that category. A second
   library for a job the project already has is the finding. Read the project's `AGENTS.md` or `CLAUDE.md` first:
   if it names one library per job, or a banned or deprecated one, that outranks anything below. Check the platform
   too: a built-in (Node's `crypto.createHash`, `crypto.randomUUID`, global `fetch`, `Intl`) often replaces a package.
   Do not bring a preference from another project; match what this one uses.
3. **Native bindings** (packages that ship compiled `.node` or `binding.gyp` code, such as image, crypto or
   compiler toolchains) carry extra risk: a binary per platform and libc (image size grows), CI and runtime
   differences on musl or ARM, a slower cold start than built-ins, and one more supply-chain boundary. Require
   a measured benchmark on a named hot path; reject otherwise.
4. **Heavy runtime dependencies on the request path.** Packages that render documents, drive a browser, edit
   media or build spreadsheets and presentations (headless browsers, PDF, office-format and video tools) load at
   boot whether or not a feature flag is on, so they tax every instance's memory, start time and image size. If the
   project runs a separate worker, job queue or function service for heavy work, they belong there, with the web
   service only enqueuing the job. If the project's rules say where such code lives, cite the rule. Otherwise raise it
   as a question about where the job should run. BLOCKER where the project's rules forbid it; IMPORTANT as a
   question where they are silent.
5. **Binary assets in the repository** (images, fonts, PDFs, audio or video used at runtime, not build-time sprites
   or favicons) are IMPORTANT: they bloat clones and cannot be changed without a release. Prefer object storage
   behind the project's CDN, with the URL held as a constant.
6. **Single-use dependencies.** A package called at exactly one site is almost never justified. Show the inline or
   built-in alternative.
7. **Does it exist, and is it the one meant?** Models invent package names, and attackers register names close to
   popular ones. For each new package, check in its registry that it exists and that the owner, the source
   repository and the first-publish date fit what the code does. A package that is days old, has no linked
   repository, or sits one character from a popular name is a finding until the author explains it. See "Registry
   checks" below.
8. **Does the imported symbol exist in the pinned version?** For each symbol, function or option the diff newly imports
   from a package, confirm it exists in the version the lockfile pins, not the latest. Read the installed module's
   exports or the package's published type definitions. A symbol that is absent is a finding on its own: the code
   will fail, or it was written against an API that does not exist. If nothing is installed and the types are not
   readable, say the check was not possible; do not install to find out without the user's go.
9. **Supply chain.** Run the pass below on every manifest or lockfile change.
10. **Frame the finding with the replacement**, using the libraries the project already has, and show the code.

## Registry checks (read-only)

These commands only read registry metadata. Each prints what to compare against the diff.

- npm: `npm view <pkg> time.created repository.url maintainers --json` gives the first-publish date, the linked
  repository and the maintainer list. `npm view <pkg>@<version> dist.integrity` gives the integrity hash of one version.
- Python: `pip index versions <pkg>` (`pip3` where that is the name) lists the published versions, which shows whether
  the package and the pinned version exist. It does not show owner or age; read the project page on the registry for
  those. Note that `pip index` needs network access to the configured index.
- Go: `go list -m -json <module>@<version>` prints the module's publish `Time` and its source `Origin`; `go list -m
  -versions <module>` lists its versions. These fetch module metadata into the local module cache and do not change
  `go.mod`.
- Rust: look the crate up on its registry page for owner, repository and age. No command is given here because the
  local `cargo search` flags could not be checked.

If a registry tool is not installed or the network is not available, say which check was skipped.

## Supply-chain pass

For the manifest and lockfile diff:

- **Lifecycle and install scripts.** A new or changed `preinstall`, `install` or `postinstall` script, a new
  `binding.gyp`, or a new package that has one, runs code on every developer machine and CI run. Read the script.
  A worm that spread through npm in 2025 did so by injecting malicious post-install scripts into packages whose
  maintainer accounts were compromised (GitHub's account of it:
  <https://blog.github.com/security/supply-chain-security/our-plan-for-a-more-secure-npm-supply-chain/>).
- **Maintainer or repository change.** A bumped package whose repository URL or maintainers differ from the previous
  version is worth a question.
- **Lockfile and manifest must agree.** A lockfile entry the manifest does not explain (a new direct dependency
  that no manifest lists, or a transitive package that appeared with no parent change) is a question. So is a
  manifest change with no lockfile change.
- **New registry hosts.** A `resolved` URL that points at a host other than the project's registry, a git URL, or a
  tarball URL is a finding until explained.
- **Integrity hash changed with no version change.** The same version with a different integrity hash means the
  published bytes changed. CRITICAL until explained.
- **Licence.** Read the licence of each new package and compare it with the project's licence and any allow-list in
  its rules. A copyleft or unlicensed package in a project that forbids it is IMPORTANT, BLOCKER where the project's
  rules forbid it. If the licence cannot be read, say so.
- **Provenance.** If the registry shows build provenance for the package, note it. Provenance links a package to its
  source and build, and it does not prove the code is free of malicious code
  ([npm docs](https://docs.npmjs.com/generating-provenance-statements)). Missing provenance is not a finding by
  itself.
- **Reachability of a bumped dependency's advisory.** When a bump fixes or introduces a known vulnerability, grep
  this code for the vulnerable function. Reachable from a request path is IMPORTANT or higher; present but not called
  is a note.

Optional tools, only if installed (an absent one is skipped without stopping the review): `osv-scanner` on the changed
lockfile, or the ecosystem's audit command (`npm audit`). Report only advisories the diff introduces. They corroborate a
finding; their silence is not clearance.

## Severity

Default IMPORTANT. CRITICAL for native bindings with no benchmark, and for a changed integrity hash with no version
change. BLOCKER for a security-sensitive duplicate (auth, crypto, secrets handling), for a package that does not
exist or an imported symbol that does not exist in the pinned version, or where the project's own rules forbid it (a
deprecated or banned package; a heavy dependency the project keeps off the web tier).

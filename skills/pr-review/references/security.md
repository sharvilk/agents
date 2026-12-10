# Security and abuse resistance

Load this when the diff crosses a trust boundary: a public or authenticated route, an outbound call, a file or
database operation built from input, credentials, crypto, or serialization of data to a client.

Trace every request that crosses the boundary. Tag each finding with its OWASP Top 10:2025 category
(<https://top10.owasp.org/2025>) and CWE id so the author can look it up. The 2025 list is: A01 Broken Access
Control (SSRF is part of it), A02 Security Misconfiguration, A03 Software Supply Chain Failures, A04 Cryptographic
Failures, A05 Injection, A06 Insecure Design, A07 Authentication Failures, A08 Software or Data Integrity Failures,
A09 Security Logging and Alerting Failures, A10 Mishandling of Exceptional Conditions. Where no category fits
cleanly, give the CWE id alone. The category shown next to a CWE below follows the category's 2025 name; OWASP's own
page for each category lists the CWEs it maps, and wins over this file.
Default severity is CRITICAL for exploitable-but-scoped; BLOCKER for unauthenticated remote code execution, data
exfiltration or privilege escalation. Examples below use JavaScript and SQL; apply the same idea in the project's
language.

- **Object-level authorization, IDOR** (A01, CWE-639). Every handler that takes an id, UUID or cursor must scope the
  lookup to the caller (`WHERE owner_id = :caller`), not only `WHERE id = :id`. A lookup by a guessable id alone is a
  BLOCKER. Verify the ownership chain against the real data model, not the route's assumption. See "Safe
  precedents" below for UUIDs.
- **Function-level authorization** (A01, CWE-862). Every new or changed route declares the auth and role guard its
  siblings use. A mutating route with no guard, or an admin or internal handler mounted on a public router, is a
  BLOCKER. Confirm the guard runs before the handler.
- **Missing authentication** (A07, CWE-306). A new route, webhook, job trigger or internal endpoint that reaches
  sensitive data or a state change with no identity check at all, where its siblings authenticate. BLOCKER when it
  reads or changes sensitive data; confirm the route is not already covered by a router-level guard first.
- **Mass assignment** (CWE-915). `create(req.body)`, `update(req.body)` or a spread of the body into a write
  needs an explicit allow-list of writable fields. Privilege and ownership columns (role, owner, verified, price,
  credit) must never be client-settable. A schema
  validator checks shape, not which fields may be written. BLOCKER if a privilege field is writable.
- **Injection** (A05, CWE-89, CWE-943). Query text built by string concatenation or template literals with
  input must use bind parameters. Document-store filter and key expressions must use expression values, not
  concatenation. String-built query plus user input is a BLOCKER.
- **OS command injection** (A05, CWE-78, CWE-77). A shell command, `exec`, `system` or `child_process.exec` call built
  from input, including filenames, branch names and URLs. Pass an argument array to a spawn call with no shell, and
  validate the value against an allow-list. BLOCKER when input reaches a shell string.
- **Cross-site scripting** (A05, CWE-79). Untrusted data written into HTML, an attribute, a script block or a URL
  without escaping for that context. Look for the explicit raw-HTML escapes: `dangerouslySetInnerHTML`,
  `innerHTML`, `v-html`, `bypassSecurityTrustHtml`, an unescaped template tag, `document.write`. Stored XSS that
  runs for other users or in an admin view is a BLOCKER; reflected or self-only XSS is CRITICAL. A framework that
  escapes by default is not a finding unless the diff uses one of those escapes (see "Safe precedents").
- **Cross-site request forgery** (CWE-352). A state-changing route whose session rides in a cookie the browser sends
  by itself needs the protection its siblings use (an anti-forgery token, a `SameSite` setting, an origin check). A
  mutating route with none is CRITICAL. Say which mechanism the project uses before asking for one.
- **Unrestricted file upload** (CWE-434). An upload handler must check size, type and extension on the server, store
  the file outside any executable or web-served path, and generate its own file name. CRITICAL; BLOCKER if the file
  can land somewhere the server runs or serves it as active content.
- **SSRF** (A01, CWE-918). An outbound request whose URL or host comes from request data needs a scheme and host
  allow-list and must block private, loopback and link-local ranges, including cloud metadata addresses. Webhook
  registration, fetch-by-URL and link previews are the usual sites. BLOCKER without an allow-list.
- **Sensitive-data exposure** (A01, A09, CWE-200). Serializers must not emit password hashes, secrets, internal ids,
  raw contact details (unless that is the endpoint's purpose) or whole third-party objects. Watch spreads of a
  model's full JSON and a missing exclude list. CRITICAL on a credential leak. Log-side exposure is in
  `production.md`.
- **Client-trusted tokens and cursors** (CWE-565, CWE-330). An opaque value the client echoes back (a pagination
  cursor, signed-URL parameters, an OAuth `state`) must be re-authorized against the caller or signed with an HMAC,
  never decoded and trusted. A cursor that encodes a user id or filter without a re-check is an IDOR through the
  cursor. Security tokens come from a cryptographic random source, not `Math.random` or timestamps.
- **Hardcoded secrets** (A02, A07, CWE-798). Scan added lines for key patterns (`AKIA`, `sk_live_`,
  `-----BEGIN`, a literal bearer token, `password: '...'`). Secrets come from the project's secret store, not
  literals or committed env files. A committed secret is a BLOCKER, and the finding must say it needs rotating,
  because it is in history now. A live key in a Markdown file, a fixture or a doc example counts the same as one in
  code; tell a live key from an obvious placeholder by reading it, not by the file extension.
- **Crypto correctness** (A04, CWE-916, CWE-208). Passwords go through a slow KDF (bcrypt, scrypt, argon2), never
  md5, sha1 or a bare sha256. Compare secrets and MACs in constant time (`crypto.timingSafeEqual`), not `===`.
  Plaintext or fast-hash password storage is a BLOCKER.
- **Dynamic code execution** (A05, CWE-94). `eval`, `new Function`, `vm.*`, or `require(x)` / `import(x)` with a
  user-influenced argument is a BLOCKER. Use a lookup table; "it is validated" is not an exception.
- **Fail-open and swallowed errors** (A10). A `catch` or error branch on an auth, authorization, validation, payment
  or signature check that lets the request continue (`catch { return true }`, an ignored verification result, a
  default of "allowed" when a lookup fails). Also a swallowed error that leaves a half-done write or a lock held, and
  an error response that leaks a stack trace or internal state. CRITICAL on a security decision; BLOCKER when a
  failure of the check grants access to someone unauthenticated; IMPORTANT elsewhere. State what the code does when
  the dependency throws, and trace that path with the proof rule.
- **Prototype pollution** (CWE-1321). Untrusted parsed JSON fed into a recursive merge or `Object.assign`, or
  `obj[userKey] = v` with user-controlled keys. Reject `__proto__`, `constructor` and `prototype`. CRITICAL when
  the merged object drives auth, query filters or flags.
- **Path traversal** (CWE-22). File paths or object-store keys built from request data must reject `..`, a leading
  `/` and null bytes, and be confined to a base directory (resolve, then check the prefix). CRITICAL; BLOCKER if it
  reads arbitrary server files.
- **Rate limiting and abuse** (A06, CWE-307, CWE-770). New public auth, expensive or cost-amplifying endpoints
  (login, signup, password reset, one-time codes, email or SMS sending, search) carry the throttling their siblings
  have. Auth without brute-force protection is CRITICAL. A paid third-party call per request with no cap is a
  cost-abuse vector.
- **Open redirect** (A01, CWE-601). A redirect target built from request data (`returnTo`, `next`,
  `redirect_uri`) must be checked against an allow-list. IMPORTANT; higher inside an auth or OAuth flow.
- **Insecure deserialization and XML** (A08, CWE-502; XML external entities, CWE-611). Unsafe YAML loading, XML
  parsers with external entities enabled, or object-serialization libraries on untrusted input. CRITICAL, since
  remote code execution is possible.
- **Regex from input** (CWE-1333). A regular expression built from request data, or run on unbounded input with
  nested quantifiers, lets one request pin a CPU core. Anchor it and cap the input length.

## Safe precedents (do not raise these)

These cut false positives. They are the additive part of Anthropic's published security-review precedents; the
exclusions that would drop rate limiting, denial of service, open redirect, outdated libraries or findings in
Markdown are not taken, because the checks above keep them on purpose.

- **Framework auto-escaping.** React, Angular and similar frameworks escape template output. A finding needs one of
  the explicit raw-HTML escapes listed under cross-site scripting, with untrusted data reaching it.
- **Client-side-only checks are not authorization findings.** A missing permission or auth check in browser code is
  not a vulnerability by itself; the backend is responsible. Raise it only when the matching server route is also
  unguarded, and then raise it against the route.
- **UUIDs can be assumed unguessable.** Do not raise an IDOR only because an id is a UUID and the handler lacks an
  ownership filter. Raise it when the UUID reaches people who do not own the record (lists, shared links, emails,
  logs) or when the id is sequential or guessable.
- **Environment variables and CLI flags are trusted input.** A shell call or path built from one is not an injection
  finding unless a request can set it.

If the project's `AGENTS.md` or `CLAUDE.md` names its own secret store, auth middleware or throttling helper, use
its names in the finding. If the diff changes only tests or documentation, run only the hardcoded-secrets check:
fixtures and doc examples are a common place for a live key.

# API, routes and serializers

Load this when the diff touches routes, controllers, handlers, request or response schemas, serializers, public
function signatures of a library, or an event or message format other systems read.

## Routes and handlers

- Does every error the logic can raise have a handler that returns the right status? Validation and moderation
  failures are client errors, not server errors.
- Is the middleware chain right, and does each step pass control on when it should?
- Are side effects such as analytics or event emission safe to fail without failing the request?
- Is the authorization check present, and the same one the sibling routes use (sample them: see `codebase.md`)?
- Is the route registered on the correct router or surface (public, admin, internal)?

## Breaking-change check (every modified route, message or public function)

Diff the request schema and the response shape before and after the PR. Each of these is a BLOCKER unless the
surface is internal-only or the change is explicitly versioned (a new `/v2/...` path, a new message version):

- a field renamed;
- a field's type changed (string to number, object to array);
- a field flipped between required and optional;
- a required field removed from a response;
- an enum value removed or renamed;
- a new required field on a request (existing clients break);
- a status code or error body that clients may branch on, changed.

If the project ships an OpenAPI or protobuf spec and `oasdiff` or `buf` is installed, run its breaking-change check
on the base and head specs as evidence for a BLOCKER (`tools.md`). Its silence does not clear a change the spec
does not describe.

A new optional request field is safe. A new response field is usually safe: mention it if the project generates
clients or documentation from the schema, since those need regenerating.

For a library, apply the same check to exported functions, types and options: a removed export, a narrowed
parameter type, a changed default or a changed thrown error is a breaking change for importers. Compare against the
project's own versioning policy if it states one.

## Serializers and responses

- Do field names match the documented contract?
- Are nullable fields handled (a missing author, a null date)?
- Is pagination metadata correct across pages, and a cursor opaque and validated (see `security.md`)?
- Do responses leak fields the caller should not see (see `security.md`, sensitive-data exposure)?
- Do signed or expiring links carry an expiry?

# Maintainability smells sweep

Load this only for a full review. Skip it under `--logic-only`.

After the correctness passes, do a separate sweep for design and maintainability smells. They rarely block a merge
but add up as debt if every PR ships them. **Default severity is SUGGESTION**, unless the smell hides a real
correctness bug. **Correctness rules win:** if a smell is also covered by a correctness rule or by a project rule
(for example a cast chain that hides a missing field, or direct environment access where the project has a config
module), the stricter severity applies. The sweep stays at SUGGESTION only for items no other rule covers.

Isolated cosmetic nits (formatting, import order, a lone naming preference) are out of scope. Naming, magic-value
and documentation smells count only when they create a maintainability trap: the same name with two meanings, a
value duplicated across files, a doc that contradicts the code.

Skip any category that does not apply and do not pad. There is no target number: zero is a valid result, and a
category that yields nothing gets "no findings" and no more. Report at most 10 items from the sweep, the most useful
first; the cap is there because a long list of small items hides the few that matter and costs the author time to
answer each one. Items beyond it are an allowed overflow: counted in the verdict's "Not counted" line, never a serious
candidate, not listed. Only report smells in lines the PR added or changed, and never in generated, vendored or lock
files (`verify.md`). Correctness findings from other passes are not capped.

1. **Duplication.** Identical or near-identical blocks across files (serializers, validation, error handling,
   constants). Extract a helper.
2. **KISS.** A simpler construct gives the same result (nested ternaries, clever one-liners, a class where a
   function works).
3. **YAGNI.** Speculative generality: options bags, extension points, flags or layers for requirements nobody has
   stated.
4. **SOLID.** One unit doing several unrelated jobs; a switch edited for every new case; a subtype that breaks its
   base contract; callers depending on methods they do not use. Cite the specific principle.
5. **Law of Demeter.** `a.getB().getC().doX()` couples a caller to a distant object's insides. Expose a method on the
   nearest object.
6. **Untested branches.** New logic or branches landing without same-PR tests that exercise them. Name the
   branch.
7. **Pattern fit.** A hand-rolled mechanism where an established pattern reads cleaner, or a pattern imposed where a
   plain function suffices (a mutable global singleton, a single-product factory, a needless abstract base).
8. **Magic values.** Inline URLs, version strings, MIME types, percentages, timeouts and thresholds. At least a
   named constant; shared if used in several files.
9. **Same name, different value.** `MAX_RETRIES = 3` in one file and `MAX_RETRIES = 5` in another. Rename or share.
10. **Type safety** (typed languages). `as T` and `as unknown as T` chains, `any`, missing null checks on optional
    fields, unions used without narrowing. A triple cast means the type model is fighting reality.
11. **Misleading names and hidden side effects.** `getX()` that mutates; `computeX()` that calls the network;
    constructors that do real work.
12. **Boolean flags and option bags.** `fn(thing, true)` suggests two functions; an optional parameter that changes
    behaviour sharply.
13. **Construction and coupling.** `new Service()` inside another class where the project injects dependencies;
    direct environment reads where the project has a config layer; reaching into another class's internals; the
    current time read inside business logic.
14. **Error-handling consistency.** Throwing and non-throwing styles mixed on one path; errors swallowed in a catch;
    new ad-hoc error classes where one union would do; hand-rolled status codes beside the project's helpers.
15. **Dead code and test artifacts in production code.** Environment-conditional business logic, hardcoded mock
    data, commented-out code, unused exports, unreachable paths, placeholder "TODO real data".
16. **Time bombs.** Hardcoded years or dates, old API versions, TODOs with no tracking reference.
17. **Inconsistent naming.** camelCase and snake_case for one concept; `id`, `Id` and `ID`; one field name meaning
    different things in different layers.
18. **Documentation drift.** Comments that contradict the code, point at files that do not exist, or call code
    unused when it has callers.
19. **Vendor coupling in generic code.** Messages or logic naming one provider where the surrounding code supports
    several.
20. **Size and shape.** Long methods, large classes, long positional parameter lists (five or more), raw strings
    where a typed value exists, a method that mostly manipulates another object's data, one change forced across
    many files (a missing seam).

For each item give file:line, a short snippet and a one or two sentence fix.

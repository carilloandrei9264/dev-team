# Craft: code a maintainer would have written

Goal: every line traces to a requirement or a real failure mode. Generated-looking code is plausible surplus: handling for cases that cannot happen, abstractions for one use, comments that narrate, and facts nobody checked.

## Contents
1. Never invent
2. The tells (both, backend, frontend)
3. Check your own diff before reporting

## 1. Never invent

The most damaging generated-code failure is confident fiction.

- **Every import, function, flag, config key, and endpoint you use must exist in the version installed.** Open the package's source or docs for that version, or run it. Do not write an API from memory and hope.
- **Never add a dependency you have not confirmed.** Check the exact package name, that it is the one you mean (look-alike names are used in attacks), and that it is maintained. If you cannot check (no network), name the package and ask the user rather than adding it.
- **Do not invent facts in the product.** Statistics, prices, legal text, customer names, and feature claims come from the user or are marked as placeholders.
- **Say so when you are guessing.** A stated assumption costs one line. A silent guess costs a debugging session.

## 2. The tells

### Both backend and frontend

| Tell | Instead |
|------|---------|
| Comments restating the code (`// loop through users`), a docstring on every trivial function, banner comments | Comment only why: a constraint, a trade-off, a link to the ticket. Document the public interface; name everything else clearly. |
| Generic names: `data`, `result`, `item`, `handler`, `manager`, `utils.js`, `processData` | Name it for the domain: `overdueInvoices`, `reserveRoom`. Put a helper next to its only user, or in a module named for the concept. |
| Speculative abstraction: an interface with one implementation, a factory or strategy for one case, a wrapper that only forwards, config for constants nobody changes | Inline it. Abstract at the second real use, and the third makes the shape clear. |
| Defensive noise: try/catch that logs and carries on, null checks for values the types guarantee, defaults that hide missing required config | Validate at the boundaries (input, network, files, environment at startup). Trust internal invariants. Let unexpected errors reach one handler. Fail fast on missing config. |
| Errors flattened: `catch (e) { console.error(e) }` then success, or HTTP 200 with `{ success: false }` | Specific error types, correct status codes, one error shape, logging once with context. |
| Placeholders: TODO stubs, `pass`, mock data left in, commented-out code, unused imports and parameters, debug logging | Finish it or delete it. Version control remembers. |
| Not matching the repo: a second HTTP client, a second date library, `.then` chains beside `async/await`, a new naming style | One way to do each thing. Read the neighbors first and match them. |
| One function that validates, queries, and formats | If you need a comment to separate sections inside a function, it is two functions. Use early returns instead of deep nesting. |
| Magic numbers and repeated literals | Named constants with units: `TOKEN_TTL_SECONDS`. |
| Chatty logs with emoji or "Successfully ..." | Structured logs with levels and ids. No personal data. |
| Silencing the tools (`eslint-disable`, `@ts-ignore`, `# noqa`, `any`) to get green | Fix the cause. If you must silence one, say why on that line. |

### Backend

- **Queries:** no query inside a loop (N+1), no `SELECT *` in application code, every list paginated, an index for each filtered or joined column.
- **Writes:** several related writes happen in one transaction. A check-then-insert is backed by a unique constraint, because the check alone races.
- **Retries and webhooks:** make the operation idempotent before adding a retry.
- **Money and time:** money as integer minor units or decimal, never float. Store timestamps in UTC with the zone handled at the edge.
- **API shape:** one naming style (do not mix camelCase and snake_case), nouns in paths, no `{ data: { data } }` nesting, and never return a database row directly. Serialize explicit fields so new columns do not leak.
- **Outbound calls:** a timeout on every one. Bound request body size. Rate-limit login and other abuse targets.
- **Config:** read and validate environment variables once at startup, not at each use.
- **Layers:** business rules live in one place, not spread across route handlers. A three-table app does not need Controller, Service, Repository, and DTO layers.

### Frontend code

- Real elements: `button` for actions, `a` for navigation, never a clickable `div`. Labels tied to inputs.
- State: derive values instead of copying them into state and syncing with an effect. An effect that fetches needs cleanup, an error path, and a loading state.
- Lists: stable ids as keys, not the array index when order can change.
- Components: when two components differ by a prop or two, they are one component. Do not wrap with `useMemo` and `useCallback` until a measurement says so.
- CSS: tokens from `DESIGN.md`, a spacing scale, a small z-index scale. No `!important` wars, no `transition: all`, no fixed pixel widths that break on a phone.
- Types: type the data crossing a boundary (API responses, form values). Avoid `any`.
- Performance basics: image dimensions set, images sized for use, no re-fetching on every render, route-level code splitting when the bundle is large.

## 3. Check your own diff before reporting

Read the diff as a reviewer who did not write it.

1. **Justify every addition.** Each new file, dependency, and abstraction has a reason tied to the plan. Cannot explain a line? Remove it.
2. **Search for leftovers:**
   `grep -rnE "console\.(log|debug)|debugger|TODO|FIXME|XXX" src`
   `grep -rnE "catch *(\([^)]*\))? *\{ *\}|except[^:]*: *pass" src`
   `grep -rniE "lorem|mock|dummy|john doe" src`
3. **Run the review-code scan** (`scripts/slop_scan.py` in that skill) if it is installed. Fix findings or record why each is fine.
4. **Break it once.** Empty input, huge input, wrong type, missing permission, double submit, the network down.
5. **Read the names aloud.** Do they sound like the domain, or like a tutorial?
6. **Compare with the neighbors.** Same patterns, same style, no second way of doing things.
7. **Report what you did not check.** The scan and a read-through are smell tests, not proof of quality.

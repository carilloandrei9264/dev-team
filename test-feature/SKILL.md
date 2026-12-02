---
name: test-feature
description: Write, run, and interpret tests for a web or software project, and verify that a feature really works before calling it done. Use whenever the user asks for tests, "does this work", "check it", "why is the test failing", "add coverage", or when a feature or bug fix has just been built. Covers the testing/QA stage of the SDLC (unit, integration, end-to-end, manual checks, bug reports). It runs and proves behavior; for reading code for problems use review-code.
---

# test-feature

Goal: turn "I think it works" into evidence. Tests are the proof, and the safety net for later changes.

## Pick the right level

| Level        | Checks                                  | Use for                                   |
|--------------|-----------------------------------------|-------------------------------------------|
| Unit         | One function or component in isolation  | Logic, calculations, validation           |
| Integration  | Several pieces together (API + database)| Routes, queries, auth, permissions        |
| End-to-end   | A real browser clicking the real flow   | The core user flow, checkout, login       |
| Manual       | You look at it                          | Layout, feel, anything hard to automate   |

Most projects want many unit tests, a moderate number of integration tests, and a few end-to-end tests covering the core flow. Use the project's existing test tools; if none exist, suggest a mainstream one (for example Vitest or Jest for JavaScript, pytest for Python, Playwright for browser flows) and say why.

For a small site, keep verification lightweight: turn the requested behavior into a short list of observable acceptance checks, then run the simplest checks that prove them using the project's existing tools. Add browser testing only when browser tools are available and it adds useful coverage; do not make a new browser-testing setup a prerequisite for checking a small change.

## Process

1. **Start from acceptance criteria** in PLAN.md. Each criterion becomes at least one test, so the tests prove the feature rather than the implementation.
2. **Write the test, watch it fail, then make it pass.** A test that never failed has not proven anything. If you are adding tests after the fact, temporarily break the code once to confirm the test catches it.
3. **Cover more than the happy path:** empty input, very long input, wrong types, missing permissions, duplicate submissions, network failure, and boundary values.
4. **Keep tests independent and deterministic.** No reliance on test order, real clocks, or live third-party services (use fakes or mocks at those edges only).
5. **Run the whole suite**, not just the new test. Read the output. Report counts: passed, failed, skipped.
6. **Walk the real flow** once for anything user-facing: use browser tools when available, otherwise use real API calls or the simplest applicable acceptance check. If a browser check is useful but browser tools are unavailable, say it was not run and give the exact steps the user can follow.

## Tests that only look like tests

A suite can be large and prove nothing. Avoid:

- Assertions that cannot fail: `expect(result).toBeDefined()`, `assert True`, checking only that nothing threw.
- Mocking the thing under test, or mocking so much that the test checks the mocks.
- Expected values computed with the same logic as the code, so a bug appears on both sides.
- Giant snapshots nobody reads; they get regenerated, not reviewed.
- Names like `test1` or `works correctly`. Name the behavior: `rejects a booking that overlaps an existing one`.
- Only the happy path, and `sleep` calls standing in for waiting on a condition.

For each test ask: what bug would make this fail? If you cannot name one, rewrite it.

## When a test fails

Treat it as information. Read the full error, decide whether the code or the test is wrong, and fix the cause. Never delete, skip, or loosen a test just to turn it green, unless it was wrong and you explain why.

## Bug reports

When you find a bug and are not fixing it immediately, write it up so anyone can reproduce it:

```
Title: short, specific
Steps: 1. ... 2. ... 3. ...
Expected: ...
Actual: ...
Evidence: error text, screenshot, failing test name
Severity: blocker | major | minor
```

## Reporting

State what was tested and how, the result counts, and what was not tested. Report browser checks and CI separately from local checks; neither is implied by a passing test suite. Never claim "all tests pass" or "fixed" without having run them in this session. Coverage numbers are a hint, not a goal: a high percentage with weak assertions proves little.

## Connections

- **Needs:** `PLAN.md` (from `plan-project`; the acceptance criteria become the tests), the built feature or fix (from `build-feature`)
- **Produces:** tests, a result report (counts and what was not tested), bug reports
- **Next:** `build-feature` (a check fails because the code is wrong), `review-code` (checks pass and the change is substantial), `setup-cicd` (the checks should run automatically and no pipeline exists yet)

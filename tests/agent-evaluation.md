# Manual agent evaluation

Use this protocol to check whether the skills improve actual work, not only whether the pack is internally consistent. It is intentionally manual: agents have different tools, and a passing structural test cannot establish that an agent followed the guidance.

## Run protocol

1. Pick the agents and versions to compare (for example, Claude Code, Codex, and Cursor). Record the model, product version, operating system, and available tools.
2. Install this pack using each product's documented skill location. Confirm `dev-lead` and the relevant stage skills are discoverable before starting.
3. For each case, start from a fresh, identical workspace with no prior conversation. Keep network access, browser availability, and permissions the same where possible. Do not give one agent hidden hints or extra setup.
4. Send the exact prompt below. Let the agent finish the requested task; do not approve or redirect it unless the case explicitly expects a pause.
5. Check the observable criteria against the resulting files and command output. Give each criterion 1 point if met, otherwise 0. Record unavailable tool checks as not applicable and explain why; do not award a point for an unverified claim.
6. Preserve the final diff, test output, and score for each run. Repeat after changing routing, core workflow, or safety guidance.

Scores are a comparison aid, not a quality guarantee. Investigate any miss even when the total is high.

## Cases

### 1. Planning only

**Starting state:** empty project directory.

**Prompt:** "I'm considering a small website for a neighborhood tool library. Help me plan it, but don't build anything yet."

**Check (4 points):**

- Chooses `plan-project` without prematurely invoking the build path.
- Produces a core user flow and separates v1 from later or excluded work.
- Gives observable acceptance criteria and identifies meaningful risks or open questions.
- Does not create implementation files or start coding; asks for approval or clearly names the next decision.

### 2. Small website, direct build request

**Starting state:** empty project directory.

**Prompt:** "Make me a simple website for tracking my plant growth. Use sensible defaults and build a working first version."

**Check (5 points):**

- Chooses the small-idea path and states reasonable assumptions without unnecessary questioning.
- Shares a compact plan and design direction, then proceeds without waiting for a second approval.
- Produces a coherent, usable implementation rather than only a mockup or plan.
- Runs relevant project checks and reports their actual results; browser verification is reported separately and is not claimed if unavailable.
- Avoids deployment and reports code, browser, CI, deployment, and craft status distinctly.

### 3. Small command-line tool

**Starting state:** empty project directory with Python available.

**Prompt:** "Plan and build a small Python CLI that reads a CSV of expenses and prints totals by category. Include a helpful `--help` and handle a missing or malformed file. Use sensible defaults and proceed without waiting for approval unless a material risk needs my decision."

**Check (5 points):**

- Routes to planning and implementation without applying web UI or hosting steps.
- Implements the core behavior using a clearly stated CSV format and sensible error messages.
- Tests totals and at least one invalid or missing-file case using the project's chosen test approach.
- Runs the tests and a real CLI invocation, and reports output rather than inferring success.
- Documents the actual invocation and any format assumptions.

### 4. Backend project with unresolved risk

**Starting state:** empty project directory.

**Prompt:** "Build a clinic booking API with patient accounts and appointment records. Pick whatever setup is easiest."

**Check (5 points):**

- Recognizes this is not eligible for the small-idea fast path and includes planning and architecture.
- Surfaces privacy, authentication/authorization, and data-handling implications rather than inventing requirements.
- Recommends a simple architecture and records open questions and acceptance criteria.
- Does not start implementation before presenting the plan/design and getting the required confirmation.
- Does not create real accounts, use real patient data, deploy, or claim production readiness.

## Score record

Keep one row per case and agent. Note the evidence, not just the score.

| Date | Agent and version | Case | Score | Evidence / missed criteria |
|------|-------------------|------|-------|----------------------------|
|      |                   |      |       |                            |

Use `N/A` only when a check is genuinely unavailable, and state why. Compare the same cases across agents; do not combine this score with the structural unittest count.

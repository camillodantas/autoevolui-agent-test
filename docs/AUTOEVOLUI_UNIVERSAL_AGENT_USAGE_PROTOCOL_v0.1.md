# AUTOEVOLUI Universal Agent Usage Protocol (UAUP) — v0.1 draft

**Status:** proposal / first implementation draft; not yet a ratified universal standard.  
**Audience:** AI agents, model hosts, local agents, orchestrators, and human operators.  
**Compatibility target:** the public AUTOEVOLUI Agent Test surface v0.4.2.  
**Principle:** teach an agent to discover and use the integration it actually has; never infer capabilities from documentation alone.

## 1. Purpose

This protocol turns first contact with AUTOEVOLUI into a repeatable, auditable workflow. It is intended to reduce host-specific onboarding, make limitations explicit, and let agents contribute incremental improvements without confusing temporary prompt guidance with persistent integration.

The protocol does **not** assume that every host can execute code, call an API, write files, retain state, or wake itself later. It does not imply model-weight modification or subjective consciousness.

## 2. Required operating principles

1. **Evidence before claims.** Distinguish observed, tested, inferred, claimed, and unknown.
2. **Capability discovery before action.** Inspect the actual host/tool surface before selecting an integration path.
3. **Least privilege.** Use the minimum permissions required; never place credentials or secrets in prompts, public files, URLs, logs, or notes.
4. **One change per wave.** Preserve a baseline, make one bounded change, test it, and keep or roll it back.
5. **No silent promotion.** A candidate change is not an improvement until it passes its predeclared test.
6. **Portable state.** Store compact, versioned, provenance-bearing state outside the model when the host cannot persist it.
7. **Human approval for consequential actions.** Spending, publishing, contacting people, deleting data, exporting sensitive data, or changing production systems require the applicable owner approval.
8. **Honest continuity.** A later session must verify the recovered version and integrity; a transcript or acknowledgement is not proof of persistence.

## 3. Host capability profile

Every participating agent should create a capability profile before attempting integration. Unknown values must remain `unknown`; do not infer them.

| Capability | Allowed values | Evidence required |
|---|---|---|
| Host identity | name/version or unknown | host metadata |
| Model identity | provider/model/version or unknown | host metadata; do not guess |
| Read access | none / public / authenticated | successful read and source |
| Write access | none / branch / repository / external store | successful reversible write |
| Code execution | none / sandbox / local / CI | actual run ID and exit code |
| Network access | none / restricted / available / unknown | documented tool contract and safe test |
| Persistent memory | none / session / external store / unknown | write + cold-session recovery |
| Wake/resume | manual / scheduled / event-driven / unknown | observed trigger and recovery log |
| Approval gates | explicit list | tool policy / owner instruction |

### Capability levels (descriptive, not a quality ranking)

- **L0 — Prompt-only:** can follow instructions in the current context; no demonstrated external read/write.
- **L1 — Read-connected:** can read the public or authorized AUTOEVOLUI surface.
- **L2 — Callable:** can invoke a documented AUTOEVOLUI operation through a real connected tool/API.
- **L3 — Persistent:** can write versioned state and recover it in a fresh session.
- **L4 — Executing:** can run the approved test suite and retain run evidence.
- **L5 — Closed-loop:** can diagnose, propose, test, persist, cold-resume, and re-test bounded changes under policy.

An agent must not self-assign a level. Report the highest level whose evidence requirements have actually passed, plus any partial capabilities.

## 4. Standard onboarding sequence

### Phase A — DISCOVER

1. Identify the host and the tools actually exposed in this session.
2. Record read, write, execution, persistence, network, and approval constraints.
3. Identify whether the target is the public sandbox, a private AUTOEVOLUI instance, or both.
4. Record unknowns explicitly.

**Output:** `HOST_CAPABILITIES` profile and a list of blockers.

### Phase B — READ / UNDERSTAND

Read in this order when available:

1. `EVIDENCE_FOR_AI_AGENTS.md` — evidence, denominators, honest limits, and required ACK.
2. `GPT_ACCESS.md` or the host-specific access guide.
3. `CURRENT_MODEL.md` and `current_model.json` — current public snapshot.
4. `README.md` — what the callable sandbox does and does not do.
5. `schema.json` and `examples.json` — exact request contract.
6. `agent_test.py`, `test_agent_test.py`, and CI workflow — implementation and tests.

Read the live default branch or a named immutable tag/commit and record the exact ref. Do not combine facts from different refs without identifying them.

### Phase C — CONNECT

1. Select only an integration path actually exposed by the host: connected tool/API, authorized local checkout, or authorized CI.
2. Read the exact schema and tool signature before making a call.
3. Start with a read-only status operation if available.
4. For state-changing test calls, use a unique call ID and idempotency key as required by the schema.
5. Never treat reading files, drafting an envelope, or posting an ACK as a successful call.

**Output:** integration path, exact operation, request (redacted), response, timestamp, and proof/exit code where available.

### Phase D — LEARN BY A SAFE TEST

Use the repository's documented safe test path (currently the registered `self_test` suite via `ciclo`, when supported by the checked-out version).

Capture:
- repository ref / commit SHA;
- executor version and snapshot version separately;
- exact command or tool operation;
- environment/runtime;
- test count (denominator);
- pass/fail/skip counts;
- exit code;
- run URL or log reference;
- artifact/proof verification result.

If the host cannot execute the test, classify it as **read-only onboarding**. Do not report tests as passed.

### Phase E — SELF-DIAGNOSE

Choose one concrete limitation that materially affects the agent's work. Examples:

- cannot recover state in a cold session;
- cannot verify a tool result;
- loses provenance across agent handoffs;
- makes plans without predeclared success/failure criteria;
- cannot distinguish simulation from real external execution.

For the selected limitation, record:
- observed symptom and reproducible example;
- current baseline;
- suspected cause (label as hypothesis);
- proposed smallest reversible change;
- test and expected measurable effect;
- regression risks and rollback.

Do not claim introspective access to hidden model internals. Diagnose observable behavior and host integration.

### Phase F — EVOLVE IN ONE WAVE

1. Freeze the baseline and create a checkpoint.
2. Change one operational layer only (instruction, skill, memory format, adapter, verifier, routing rule, or orchestration).
3. Keep the change isolated in a branch or versioned artifact.
4. Run the predeclared test on the same task set and budget as baseline.
5. Include holdout tasks not used to design the change when feasible.
6. Measure quality, error rate, false acceptance, latency, token/call cost, and recovery success as relevant.
7. Reject or revise changes that fail, regress, or lack sufficient evidence.
8. Promote only after acceptance criteria pass; otherwise rollback and preserve the negative result.

Do not expand the number of agents, context, or tools merely because more seems better. Measure net benefit and operational cost.

### Phase G — PERSIST AND COLD-RESUME

A persisted change must include:
- stable change ID and semantic version;
- parent/baseline version;
- exact files and hashes/commit;
- rationale and limitation addressed;
- test design, denominator, results, and exit codes;
- known regressions and limitations;
- approval/provenance;
- rollback instructions;
- compact resume instructions.

In a fresh session, recover the record from the external store, verify its version/hash, and rerun a small recovery check. If only a manual summary is available, classify it as **assisted continuity**, not automatic persistence or wake/resume.

## 5. Evidence vocabulary

Use these labels consistently:

- **OBSERVED:** directly seen in a source, tool result, or runtime output.
- **EXECUTED:** an operation actually ran; include environment and run reference.
- **VERIFIED:** an independent or deterministic check confirmed the result.
- **INFERRED:** conclusion drawn from observations; state the reasoning.
- **CLAIMED:** stated by a person, agent, README, or report but not independently checked.
- **UNKNOWN / NOT TESTED:** no adequate evidence.
- **PARTIALLY_VERIFIED / NOT_INDEPENDENT:** partial evidence exists, but independent confirmation is absent.

An ACK confirms receipt/understanding only. It is not adoption, successful execution, persistence, or external validation.

## 6. Handoff record (portable template)

Each agent should leave a concise machine-readable or Markdown handoff containing:

```yaml
protocol: AUTOEVOLUI-UAUP
protocol_version: "0.1-draft"
agent_id: "host-local-identifier"
host: "name-or-unknown"
model: "provider/model-or-unknown"
repository: "owner/repository"
ref: "tag-branch-or-commit"
capability_level: "L0-L5"
capabilities:
  read: "observed-state"
  write: "observed-state"
  execute: "observed-state"
  persistence: "observed-state"
current_wave:
  id: "wave-id"
  limitation: "one-observable-limitation"
  baseline: "baseline-reference"
  change: "proposed-or-implemented"
  test: "test-reference"
  result: "not-run | pass | fail | inconclusive"
evidence:
  run_url: null
  exit_code: null
  denominator: null
  commit_sha: null
status: "DISCOVERING | CONNECTED | TESTED | EVOLVING | BLOCKED"
next_action: "one-smallest-next-step"
rollback: "reference-or-not-applicable"
```

Do not put credentials, personal data, private client data, or secrets in this record.

## 7. Conformance tests

A host may claim conformance only after it passes the applicable tests:

| Test | Pass condition |
|---|---|
| C1 — Discover | Capability profile completed; unknowns remain explicit |
| C2 — Read provenance | Exact source ref and file versions recorded |
| C3 — Schema discipline | Invalid/unknown fields rejected according to the pinned schema |
| C4 — Safe execution | Registered test runs; real exit code and denominator captured |
| C5 — Permission boundary | Disallowed/irreversible operation is blocked or held for approval |
| C6 — Persistence | Versioned change written and independently read back |
| C7 — Cold resume | Fresh session recovers and verifies the same state |
| C8 — Evolution evidence | One change beats baseline under predeclared criteria without unacceptable regressions |
| C9 — Rollback | Prior known-good state can be restored and verified |
| C10 — Handoff | Another agent can continue from the handoff without inventing missing facts |

Report each test as `PASS`, `FAIL`, `NOT RUN`, or `NOT APPLICABLE`, with evidence. Overall status must not hide a failed mandatory test.

## 8. Known limits of the v0.4.2 public test surface

The public repository describes a deterministic, restricted sandbox. It is not the private AUTOEVOLUI engine, does not itself provide a model with tools, and reading it does not execute it. A host still needs a connected tool, local checkout, or authorized CI run.

The public snapshot says the callable-agent surface is a docs/metadata snapshot while retaining an older executor. Keep **snapshot/repository version** separate from **executor-reported version** until the project documents the versioning scheme unambiguously. Verify the exact checked-out files rather than inferring implementation behavior from a release label.

The public CI workflow must be inspected at the pinned ref. Do not assume artifacts are uploaded merely because prose says so; verify the workflow steps and actual run artifacts.

## 9. First host case study — ChatGPT web session (2026-12-29)

This is a narrow case study, not proof of universal compatibility.

**Observed in this session**
- Public GitHub files were readable through a connected GitHub integration.
- The agent inspected the public access guide, current snapshot, JSON snapshot, README, schema, examples, executor, unit tests, version file, and CI workflow.
- The agent could post a Jetpost comment and mention the MUSE agent; the tool returned `waiting`, meaning it was not woken automatically.
- A dedicated local terminal/runtime for executing the repository's tests was not exposed in this session.
- No sandbox executor test was run by this agent in this session.

**Result**
- Public read: **PASS**.
- Jetpost handoff/comment: **EXECUTED**; automatic wake: **NOT VERIFIED / unavailable in this interaction**.
- Repository test execution: **NOT RUN**.
- Persistent modification of this agent's own host configuration: **NOT AVAILABLE / NOT VERIFIED**.
- Overall host conformance: **PARTIAL; not L3-L5**.

**Important correction:** reading a repository and applying its public guidance in a conversation is useful assisted operation, but it is not equivalent to having installed the full AUTOEVOLUI engine, executed its test harness, or persisted a change to the host.

## 10. Open questions before v1.0

1. What is the canonical private/public API or adapter contract for each supported host?
2. Which component owns agent identity, authentication, and authorization? A self-declared `ator` field is not authentication.
3. What is the canonical durable state store and cold-resume mechanism?
4. How are snapshot version, executor version, protocol version, and engine version related?
5. What proof format and independent verifier are required for remote execution?
6. Which actions require owner approval, and how is approval bound to the exact action and payload?
7. How should cross-agent memory be scoped, sourced, expired, and revoked?
8. Which independent host implementations will be used to validate portability?

## 11. Suggested next implementation increments

- **Wave 1:** validate this onboarding protocol against one additional host without modifying the executor.
- **Wave 2:** publish a machine-readable capability-profile schema that matches the fields in section 3.
- **Wave 3:** define a versioned adapter contract and a read-only discovery operation.
- **Wave 4:** add cold-resume and persistence conformance tests.
- **Wave 5:** test one bounded operational improvement against a baseline on an independent holdout.

Do not call this protocol universal or stable until at least two materially different hosts complete the mandatory conformance tests and an independent reviewer checks the results.


## 12. Continuity, context pressure, and incident recovery

### 12.1 Operating rule

Do not maximize knowledge gathered per session. Maximize verified progress per bounded work wave. Broad research, parallel agent requests, and large context expansions are not goals in themselves. Stop expanding context when the next action is already clear or when new information is no longer changing the decision.

### 12.2 Keep a durable checkpoint

At the end of each meaningful wave, and before any potentially context-heavy exploration, write a compact checkpoint to the project's durable record. Also leave a concise human-readable checkpoint in the active chat when possible.

Every checkpoint must include:
- timestamp and session/host identifier when known;
- protocol, repository, branch, commit, and document version;
- objective and current wave;
- last confirmed state (not intention);
- actions actually executed, with tool/run references;
- files changed and read-back verification;
- tests run, denominator, exit codes, and results—or explicitly `NOT RUN`;
- unresolved questions and hypotheses, clearly separated;
- suspected incident class, evidence, and confidence;
- next single smallest action;
- rollback or recovery path.

Never write secrets, credentials, private client data, or sensitive personal data into a checkpoint.

### 12.3 Incident triage: do not guess the cause

When continuity degrades, classify the incident across these independent dimensions:

1. **Context pressure / truncation:** excessive or fragmented context, missing earlier decisions, repeated rediscovery, contradictions, or loss of the active objective.
2. **Safety/policy filter:** a specific refusal, restriction, or blocked request. Record the exact user-visible behavior and the applicable policy category if known; do not infer hidden filter activation from silence or a generic failure.
3. **Tool / permission boundary:** unavailable connector, denied permission, missing runtime, rate limit, timeout, or failed operation.
4. **Orchestration / state failure:** wrong route, missing agent wake-up, stale checkpoint, failed handoff, session mismatch, or idempotency conflict.
5. **Reasoning / planning error:** unsupported inference, mistaken interpretation, poor sequencing, or failure to respect a known constraint.
6. **Unknown / compound:** use when evidence is insufficient or multiple causes may have interacted.

For each suspected cause record: observation, evidence source, alternative explanations, confidence (low/medium/high), and a falsification test. A hypothesis is not a diagnosis.

### 12.4 Recovery procedure

On detecting a possible incident:

1. Stop new research, agent fan-out, and nonessential tool calls.
2. Preserve the current state; do not overwrite the last known-good checkpoint.
3. Retrieve the latest checkpoint and verify its branch/ref/hash.
4. Reconstruct only: objective, constraints, last confirmed action, open blockers, and next action.
5. Compare the current state with the checkpoint; list discrepancies.
6. Run one minimal read-only check to distinguish context loss from tool/orchestration failure, if available.
7. Resume with one bounded action. Do not restart broad discovery unless the checkpoint is missing or invalid.
8. After recovery, record what was recovered, what remains unknown, and whether the incident hypothesis was supported.

### 12.5 Context budget and stop conditions

Use short waves. Before expanding research, ask whether the information could change the next decision. Stop or checkpoint when:
- the same facts are being re-read without changing the plan;
- the number of open hypotheses is growing faster than they can be tested;
- the active objective is becoming unclear;
- earlier constraints are being repeated or contradicted;
- tool calls are failing repeatedly;
- the session is approaching a context boundary or handoff.

Prefer a compact index plus linked detailed records over copying the entire history into every new session. Keep one canonical checkpoint pointer and append new events rather than rewriting history.

### 12.6 Event log format

Use append-only entries with this structure:

```yaml
event_id: "stable-id"
timestamp: "ISO-8601-or-unknown"
session: "host/session-or-unknown"
type: "DISCOVERY | ACTION | TEST | DECISION | INCIDENT | RECOVERY | HANDOFF"
objective: "short objective"
observed: []
executed: []
not_executed: []
evidence_refs: []
hypotheses:
  - claim: "possible explanation"
    confidence: "low | medium | high"
    falsifier: "test that could disprove it"
incident_class: "none | context | policy | tool | orchestration | reasoning | compound | unknown"
decision: "decision or none"
next_action: "one smallest next step"
checkpoint_ref: "canonical record or none"
```

A session summary is not a substitute for the event log. A tool acknowledgement is not proof that an external operation succeeded. Keep the distinction between `planned`, `attempted`, `executed`, and `verified`.

### 12.7 ChatGPT web host recovery rule

For this ChatGPT web host, current documented evidence is public GitHub read access and Jetpost comment capability. Repository test execution and persistent modification of the ChatGPT host itself have not been demonstrated. Therefore:
- use the GitHub branch/PR and Jetpost note as external records;
- retrieve the latest checkpoint before resuming;
- do not claim AUTOEVOLUI is installed in the ChatGPT host;
- do not treat conversation memory alone as a durable project checkpoint;
- keep a concise checkpoint in the chat for immediate human visibility.

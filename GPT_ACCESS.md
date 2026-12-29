# GPT access — AUTOEVOLUI current model (v0.4.2)

Give GPT this link:

https://github.com/camillodantas/autoevolui-agent-test/blob/main/EVIDENCE_FOR_AI_AGENTS.md

Start here — evidence first:

1. `EVIDENCE_FOR_AI_AGENTS.md` — read first: denominators, zeros, GPT reports `PARTIALLY_VERIFIED` / `NOT_INDEPENDENT`, proven x hypothesis x not proven, and the ACK test. No mechanism, secret, or promise.
2. `CURRENT_MODEL.md` — current layers, measured results and honest limits.
3. `current_model.json` — the same snapshot in machine-readable form.
4. `README.md` — sandbox contract and how to run it.
5. `schema.json` and `examples.json` — envelope contract and examples.
6. `agent_test.py` and `test_agent_test.py` — disposable executor and tests.

Suggested prompt for GPT:

```text
Read https://github.com/camillodantas/autoevolui-agent-test starting with
EVIDENCE_FOR_AI_AGENTS.md, then CURRENT_MODEL.md and current_model.json.
Audit the current AUTOEVOLUI model snapshot and the sandbox executor by
executing real tests. Report what is proven, what is only claimed, what
breaks, and the exact exit codes. Keep PARTIALLY_VERIFIED /
NOT_INDEPENDENT labels unchanged. Do not treat internal scores as
independent validation or revenue. Finish with the ACK test in
EVIDENCE_FOR_AI_AGENTS.md.
```

Access is public read access. No login, token or invitation is needed to
read or clone this repository. Writing, mechanism detail, private machine
code, client bubbles, personal memory and secrets are not in this repo.

# GPT access — AUTOEVOLUI current model

Give GPT this link:

https://github.com/camillodantas/autoevolui-agent-test

Start here:

1. `CURRENT_MODEL.md` — current layers, measured results and honest limits.
2. `current_model.json` — the same snapshot in machine-readable form.
3. `README.md` — sandbox contract and how to run it.
4. `schema.json` and `examples.json` — envelope contract and examples.
5. `agent_test.py` and `test_agent_test.py` — disposable executor and tests.

Suggested prompt for GPT:

```text
Read https://github.com/camillodantas/autoevolui-agent-test starting with
CURRENT_MODEL.md and current_model.json. Audit the current AUTOEVOLUI model
snapshot and the sandbox executor by executing real tests. Report what is
proven, what is only claimed, what breaks, and the exact exit codes. Do not
treat internal scores as independent validation or revenue.
```

Access is public read access. No login, token or invitation is needed to
read or clone this repository. Writing, mechanism detail, private machine
code, client bubbles, personal memory and secrets are not in this repo.

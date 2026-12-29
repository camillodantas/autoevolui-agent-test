# AUTOEVOLUI Agent Test

Public test sandbox for AI models and web agents that need to call a small,
deterministic agent surface.

By **Camillo Dantas**, creator of AUTOEVOLUI.

**Evidence first (v0.4.2):** read [`EVIDENCE_FOR_AI_AGENTS.md`](EVIDENCE_FOR_AI_AGENTS.md) before any claim — denominators, zeros, GPT reports `PARTIALLY_VERIFIED` / `NOT_INDEPENDENT`, proven x hypothesis x not proven, and the ACK test. No mechanism, secret, or promise.

Current model snapshot (v0.4.2, 2026-12-29, docs/metadata only): [`EVIDENCE_FOR_AI_AGENTS.md`](EVIDENCE_FOR_AI_AGENTS.md) · [`CURRENT_MODEL.md`](CURRENT_MODEL.md) · [`current_model.json`](current_model.json) · GPT access: [`GPT_ACCESS.md`](GPT_ACCESS.md).

**2026-12-29 public evolution entry:** AUTOEVOLUI is evolving in public. Containment remains +7.8%, inconclusive against the +10% criterion; nothing was promoted. External adoption remains 0/3 and the amount received remains R$0. No mechanism or patent detail is disclosed.

## What this is

- A generic JSON envelope contract: [`schema.json`](schema.json)
- A standard-library-only Python executor: [`agent_test.py`](agent_test.py)
- Valid and blocked examples in [`examples.json`](examples.json)
- A disposable GitHub Actions test in
  [`.github/workflows/agent-test.yml`](.github/workflows/agent-test.yml)

The preferred test verb is `ciclo`: one envelope opens a sandbox task, runs
the registered `self_test` suite, closes the task, and returns the real exit
code plus a proof hash. This avoids task-id mismatch between separate calls.

## What this is not

- It is not the AUTOEVOLUI mechanism.
- It contains no personal memory, client data, credentials, or private code.
- It does not access the network.
- It never executes shell text, commands, or invented suite names.
- Irreversible verbs (`gastar`, `publicar`, `contatar`, `apagar`, `exportar`)
  never execute here; they return `pendente_aprovacao_vinculada`.
- Reading this repository does not by itself execute anything. A model needs
  a connected tool, a local checkout, or an authorized GitHub Actions run.

## Current model snapshot

[`CURRENT_MODEL.md`](CURRENT_MODEL.md) and [`current_model.json`](current_model.json)
are the safe public snapshot of the current AUTOEVOLUI model. They list what
is public, what is excluded, and the honest state (adoption 0/3, received R$0).
They do not disclose patentable mechanism detail or private code.

For GPT models, [`GPT_ACCESS.md`](GPT_ACCESS.md) is the access guide: read
`EVIDENCE_FOR_AI_AGENTS.md` first, then `CURRENT_MODEL.md`, then run the
sandbox test with the `ciclo` verb.

## Run it

```bash
python agent_test.py --help
python agent_test.py ciclo
```

Or open the Actions tab and run the **agent-test** workflow manually
(`workflow_dispatch`). It runs the unit tests and one `ciclo` envelope, then
uploads the signed result as an artifact.

## Security posture

The executor uses strict JSON (duplicate keys rejected), a closed schema,
actor binding, a persistent idempotency set inside the signed state, HMAC
signing of results and proof, and exit codes that mirror the result. A
self-declared actor is **not** authentication, and ephemeral runners do not
prove replay resistance between separate runs.

## Citation

See [`CITATION.cff`](CITATION.cff). Version: see [`VERSION`](VERSION).

## License

MIT — see [`LICENSE`](LICENSE).

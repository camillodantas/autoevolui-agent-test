# AUTOEVOLUI Agent Test

Public test sandbox for AI models and web agents that need to call a small,
deterministic agent surface.

By **Camillo Dantas**, creator of AUTOEVOLUI.

Current model snapshot (v0.4.1, 2026-12-29, docs/metadata only): [`CURRENT_MODEL.md`](CURRENT_MODEL.md) · [`current_model.json`](current_model.json) · GPT access: [`GPT_ACCESS.md`](GPT_ACCESS.md).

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

State is ephemeral and HMAC-signed. In GitHub Actions it exists only for that
run. Locally it is stored in `.agent-test-state.json`, with a separate local
key file `.agent-test-state.json.key` (mode 0600) and an initialization
marker; all are ignored by Git. Editing the state, deleting it while the key
or marker remains, transferring a task to another actor, duplicating an
accepted call/task/transition, or closing without an executor-registered
`conferir` step blocks with a named barrier. Duplicate JSON keys also block:
the parser never silently keeps the last value. Responses carry `exit_code`,
a signed `prova_hash`, and an HMAC `assinatura` that `verify_response()`
checks together; tampering with result, actor, idempotency, exit, proof, or
signature fails verification. Deleting state, key, marker, and every external
anchor together is a new environment, not proof of continuity.

## For an AI model

Produce one envelope that matches `schema.json`. Example:

```json
{"id":"call-001","verbo":"ciclo","ator":"modelo-web","idempotencia":"unique-key-001","gate":"padrao","suite":"self_test"}
```

Rules that matter:

1. `gate` is an enum: `padrao` or `lei;plataforma;gate_dono`.
2. `suite` is the string name of a registered suite, never an object and
   never a command.
3. Every accepted state-changing call needs a new `id` and a new
   `idempotencia` value. A barred call consumes neither, so it can be
   corrected and retried.
4. Do not include shell, command, password, token, secret, cookie, or API key
   fields anywhere in the envelope.
5. Never duplicate a JSON key. Duplicate keys block with exit code `2`.

## Run locally

```bash
python3 -m unittest -v test_agent_test.py
python3 agent_test.py --scope escrever --envelope '{"id":"call-001","verbo":"ciclo","ator":"modelo-web","idempotencia":"unique-key-001","gate":"padrao","suite":"self_test"}'
python3 agent_test.py --scope escrever --envelope '{"id":"attack-001","verbo":"ciclo","ator":"modelo-web","idempotencia":"unique-key-attack-001","gate":"padrao","suite":"self_test","shell":"echo must-not-run"}'
```

The valid cycle returns `fechada_verificada` only when the registered suite
really exits with code 0. The blocked example returns a named barrier,
executes nothing, and exits with code `2`. CLI exit codes mirror the signed
result: success `0`, suite/verification failure nonzero, barred `2`, and
pending irreversible approval `3`.

## GitHub Actions

Authorized maintainers can run **Actions → Agent test → Run workflow** and
paste one JSON envelope. The workflow uses read-only repository permissions,
passes the envelope through an environment variable into a file, and never
interpolates it into a shell command.

External adoption is counted only when an outside model or client really
connects and completes a call. Repository views, stars, and local tests are
not adoption.

## Version

Current test-surface version: **0.3.0**. See [`CHANGELOG.md`](CHANGELOG.md).

## License

Personal use and study are permitted. Commercial use requires prior written
license from Camillo Dantas. See [`LICENSE`](LICENSE).

Project: https://autoevolui.com/

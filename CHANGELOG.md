# Changelog

All notable changes to this public test surface are recorded here.

## [0.3.0] - 2026-12-27

### Added

- Public current-model snapshot (`CURRENT_MODEL.md` and
  `current_model.json`): SUPREMACIA, DOMINANCE, TRANSCENDENCE, BEYOND
  LIMITS v1+v2, Phase 2-7 results, master-state summary and gates in
  self-analysis, with honest limits.
- `GPT_ACCESS.md` with the public link, reading order and audit prompt.

### Boundary

- No patentable mechanism detail, private machine code, commercial bubble,
  client data, personal memory, credential or secret was added. Patent
  filing still comes before mechanism disclosure.
- External adoption remains 0 and received remains R$ 0 until verified
  outside use and cash say otherwise.

## [0.2.2] - 2026-12-27

- Forbidden-field variants block by canonical name at any depth:
  `api-key`, `api_key`, `APIKey`, `" token "`, `accessToken`,
  `bearer-token`, zero-width and homoglyph spellings.
- Schema is closed: `additionalProperties: false` in
  `schema.json` and in the executor; unknown fields, fields on
  the wrong verb (`suite`/`tarefa_id`), unregistered suites and
  whitespace/control characters in id fields block by name.
- Proof is complete: `prova_hash`, `assinatura` and `hash` are
  full 64-hex, bound to `tarefa_id`/`suite`; unsigned responses
  are explicitly `assinado: false` with empty proof and never
  verify. Extra/truncated/tampered proof fields fail.

## [0.2.1] - 2026-12-27

### Fixed

- Duplicate JSON keys now block as `chave_duplicada_<key>` instead of silently
  keeping the last value. Previously one envelope could declare
  `verbo: estado` and then `verbo: publicar`.
- Duplicate accepted call ids (`chamada_duplicada`), duplicate tasks
  (`tarefa_ja_existe`), and duplicate transitions on closed tasks
  (`tarefa_ja_fechada`) block without overwriting state.
- Semantic barriers no longer consume idempotency. Only accepted executed or
  pending calls consume their call id and idempotency key, so correcting a
  barred call and retrying with the same key remains legitimate.
- CLI exit now mirrors the result: success `0`, suite/verification failure
  nonzero, barred `2`, and pending irreversible approval `3`. Previously
  barred and tampered-state calls exited `0`.
- Signed state is parsed strictly and structurally validated, including
  duplicate idempotency/call lists and invalid task status/exit combinations.
  Deleting state while an environment HMAC key remains also blocks replay
  through a local initialization marker.
- Proof verification recomputes the signed proof hash and checks actor,
  idempotency, result, exit code, version, and HMAC signature. State-error
  responses are signed when the key is available.
- Load-modify-save is serialized with a state lock so concurrent duplicate
  calls cannot both win on POSIX systems.

### Proof

- Regression tests cover duplicate JSON keys, duplicate call/task/transition,
  barred-call retry, CLI exit codes, duplicate/invalid signed state,
  environment-key state deletion, and proof tampering.
- External adoption remains 0 until an outside model or client completes a
  real call. Deleting state, key, marker, and every external anchor together
  is a new environment, not continuity proof.

## [0.2.0] - 2026-12-27

### Added

- HMAC-signed state with a separate local key file (0600, ignored by Git) or
  `AUTOEVOLUI_AGENT_TEST_HMAC_KEY`. Edited state blocks as
  `estado_adulterado`; deleting state while the key remains blocks as
  `estado_ausente_com_chave`.
- Actor-to-task binding: another actor cannot `conferir` or `fechar` the task
  (`ator_diferente_do_vinculo`).
- Closing requires a `conferir` step registered by the executor; a manually
  supplied `exit_code: 0` blocks as
  `conferir_nao_registrado_pelo_executor`.
- Signed responses (`assinatura`) with `verify_response()`; tampering or a
  wrong key fails verification.
- Persistent idempotency now lives inside the signed state.

### Proof

- Regression tests cover actor transfer, manual exit, tampered state,
  deleted state with key present, signed proof, and wrong-key failure.
- External adoption remains 0 until an outside model or client completes a
  real call. Deleting state, key, and every external anchor together is a new
  environment, not continuity proof.

## [0.1.1] - 2026-12-27

### Fixed

- Prohibited fields now block by key presence at any depth and in any case,
  including `null`, `""`, `false`, `0`, `[]`, and `{}` values. Previously a
  falsy value could pass validation.
- An irreversible verb returning `pendente_aprovacao_vinculada` now consumes
  its idempotency key, so replaying the same key blocks with
  `idempotencia_repetida`. A barred call still does not consume its key.

### Proof

- Regression tests cover both sides of both barriers: falsy/nested/case
  variants block; pending irreversible consumes; barred does not consume.
- External adoption remains 0 until an outside model or client completes a
  real call.

## [0.1.0] - 2026-12-26

### Added

- Generic JSON envelope schema for callable-agent tests.
- Standard-library-only sandbox executor with ephemeral state.
- Single-envelope `ciclo` verb: open, run registered suite, close, return
  real exit code and proof hash.
- Separate `estado`, `abrir`, `conferir`, and `fechar` verbs for clients that
  need to test multi-call state handling.
- GitHub Actions workflow with read-only permissions and disposable state.

### Security

- Error corrected: free-text `gate` values could be misunderstood by models
  and synonym blacklists could leak. Barrier: canonical gate allowlist with
  accepted values returned on failure.
- Error corrected: separate calls could mix task ids, and `suite` could be
  sent as an object. Barrier: preferred single-envelope `ciclo`, strict type
  validation, and registered suite names only.
- Shell, command, password, token, secret, cookie, and API-key fields are
  blocked recursively.
- Irreversible verbs never execute in this sandbox.

### Proof

- Local unit tests and a valid-cycle smoke test are required before release.
- External adoption remains 0 until an outside model or client completes a
  real call.

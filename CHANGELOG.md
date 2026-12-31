# Changelog

All notable changes to this public test surface are recorded here.

## [Unreleased]

- Fixed: on Windows the state lock was a no-op (`fcntl` is POSIX-only), so simultaneous writers could crash, corrupt the state file or lose accepted tasks. The lock now uses `msvcrt` there; POSIX behaviour is unchanged.
- Added: tests with 12 real processes writing to one state file.

## [0.4.2] - 2026-12-29

Docs/metadata-only evidence entry; no new code or tests. No mechanism, secret, or promise is disclosed.

- Added `EVIDENCE_FOR_AI_AGENTS.md` as the evidence-first entry point for a skeptical AI agent: what it is for / how to use it / what happens next, GPT reports kept as `PARTIALLY_VERIFIED` / `NOT_INDEPENDENT`, data with denominators and zeros (adoption 0/3, received R$0), proven x hypothesis x not proven, and an ACK test.
- `README.md` and `GPT_ACCESS.md` now point to the evidence file first.
- `VERSION`, `CITATION.cff`, `CURRENT_MODEL.md` and `current_model.json` bumped to 0.4.2.
- Rollback: v0.4.1 (commit `5129b49`).

## [0.4.1] - 2026-12-29

Docs-only public evolution entry; no new code or tests. No mechanism or patent detail is disclosed.

- AUTOEVOLUI is evolving in public.
- Containment remains +7.8%, inconclusive against the +10% criterion; nothing was promoted.
- External adoption remains 0/3 and the amount received remains R$0.

## [0.4.0] - 2026-12-28

Docs/metadata-only safe snapshot; no new code or tests. No mechanism, secret or bubble content.

### Error → lock → proof (containment)

- Error: expansion wasted effort and could regress. Lock: one improvement at a time, short loop, floor only. Proof: +7.8% remained inconclusive (<10), so it is not claimed as a gain.
- Error: restart lost state. Lock: closed resumption from a ledger file with receipt. Proof: recorded 2026-12-28.

### Snapshot

- Teaching waves; conscious consumption with a total account; biggest problem: closing the reality loop; high-grain variables; 100/1000 short steps with ceiling and floor; predictive planning in waves with closed restart.
- Honest zeros: adoption 0/3, received R$ 0, holdout 0/20, cycles 0/30.
- Patent F1: BR102026033459-6, 2026-12-28 (number and date only).

## [0.3.0] - 2026-12-27

### Added

- Public current-model snapshot (`CURRENT_MODEL.md` and `current_model.json`): SUPREMACIA, DOMINANCE, TRANSCENDENCE, BEYOND LIMITS v1+v2, Phase 2-7 results, master-state summary and gates in self-analysis, with honest limits.
- `GPT_ACCESS.md` with the public link, reading order and audit prompt.

### Boundary

- No patentable mechanism detail, private machine code, commercial bubble, client data, personal memory, credential or secret was added. Patent filing still comes before mechanism disclosure.
- External adoption remains 0 and received remains R$ 0 until verified outside use and cash say otherwise.

## [0.2.2] - 2026-12-27

- Forbidden-field variants block by canonical name at any depth: `api-key`, `api_key`, `APIKey`, `" token "`, `accessToken`, `bearer-token`, zero-width and homoglyph spellings.
- Schema is closed: `additionalProperties: false` in `schema.json` and in the executor; unknown fields, fields on the wrong verb (`suite`/`tarefa_id`), unregistered suites and whitespace/control characters in id fields block by name.
- Proof is complete: `prova_hash`, `assinatura` and `hash` are full 64-hex, bound to `tarefa_id`/`suite`; unsigned responses are explicitly `assinado: false` with empty proof and never verify. Extra/truncated/tampered proof fields fail.

## [0.2.1] - 2026-12-27

### Fixed

- Duplicate JSON keys now block as `chave_duplicada_<key>` instead of silently keeping the last value. Previously one envelope could declare `verbo: estado` and then `verbo: publicar`.
- Duplicate accepted call ids (`chamada_duplicada`), duplicate tasks (`tarefa_ja_existe`), and duplicate transitions on closed tasks (`tarefa_ja_fechada`) block without overwriting state.
- Semantic barriers no longer consume idempotency. Only accepted executed or pending calls consume their call id and idempotency key, so correcting a barred call and retrying with the same key remains legitimate.
- CLI exit now mirrors the result: success `0`, suite/verification failure nonzero, barred `2`, and pending irreversible approval `3`. Previously barred and tampered-state calls exited `0`.
- Signed state is parsed strictly and structurally validated, including duplicate idempotency/call lists and invalid task status/exit combinations. Deleting state while an environment HMAC key remains also blocks replay through a local initialization marker.
- Proof verification recomputes the signed proof hash and checks actor, idempotency, result, exit code, version, and HMAC signature. State-error responses are signed when the key is available.
- Load-modify-save is serialized with a state lock so concurrent duplicate calls cannot both win on POSIX systems.

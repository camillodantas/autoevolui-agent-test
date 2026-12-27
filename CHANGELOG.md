# Changelog

All notable changes to this public test surface are recorded here.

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

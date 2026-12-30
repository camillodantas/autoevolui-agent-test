#!/usr/bin/env python3
"""AUTOEVOLUI callable-agent test sandbox.

This is a public test surface, not the AUTOEVOLUI mechanism. It exposes a
small, generic envelope contract and executes only harmless verbs against
ephemeral local state. It has no personal memory, no network access, no
shell command input, and no irreversible action.

Version 0.3.0 closes the forbidden-variant/schema/proof gaps and 0.2.1 closed the duplicate/exit/state/proof gaps found by external
adversarial testing: duplicate JSON keys and duplicate accepted call/task
ids block without consuming idempotency, semantic barriers do not consume
idempotency, the CLI exit code mirrors the signed result, signed state is
structurally validated, and proof verification recomputes both the proof
hash and the HMAC signature.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Iterator

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None  # type: ignore[assignment]
try:
    import msvcrt
except ImportError:
    msvcrt = None  # type: ignore[assignment]

VERSION = "0.3.0"
GATES = ("padrao", "lei;plataforma;gate_dono")
SCOPES = {"ler": 0, "escrever": 1, "aprovacao": 2}
VERBS = {
    "estado": ("ler", False),
    "ciclo": ("escrever", False),
    "abrir": ("escrever", False),
    "conferir": ("escrever", False),
    "fechar": ("escrever", False),
    "gastar": ("aprovacao", True),
    "publicar": ("aprovacao", True),
    "contatar": ("aprovacao", True),
    "apagar": ("aprovacao", True),
    "exportar": ("aprovacao", True),
}
REQUIRED = ("id", "verbo", "ator", "idempotencia", "gate")
# Canonical names after normalization (separators removed):
# api-key, " token ", accessToken and homoglyph variants land
# on the same name instead of bypassing an exact-match list.
PROHIBITED_KEYS = {
    "shell", "cmd", "cmdlivre", "command", "comando", "senha",
    "password", "passwd", "token", "segredo", "secret", "cookie",
    "apikey", "authorization", "auth", "credential", "credentials",
    "credencial", "credenciais", "privatekey", "session", "sessao",
}
_PROHIBITED_SEGMENTS = PROHIBITED_KEYS - {"cmdlivre", "apikey",
                                          "privatekey"}
_HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x",
    "у": "y", "і": "i", "ј": "j", "ѕ": "s", "һ": "h", "к": "k",
    "м": "m", "н": "h", "т": "t", "в": "b", "α": "a", "ε": "e",
    "ι": "i", "κ": "k", "ν": "v", "ο": "o", "ρ": "p", "τ": "t",
    "υ": "u", "χ": "x", "ω": "w", "ı": "i", "ℓ": "l",
})
ALLOWED_FIELDS = set(REQUIRED) | {"tarefa_id", "suite"}
_FIELDS_BY_VERB = {verb: set(REQUIRED) for verb in VERBS}
for _verb in ("abrir", "conferir", "fechar"):
    _FIELDS_BY_VERB[_verb].add("tarefa_id")
for _verb in ("conferir", "ciclo"):
    _FIELDS_BY_VERB[_verb].add("suite")


def _normalize_key(key: Any) -> tuple[str, list[str]]:
    text = unicodedata.normalize("NFKC", str(key))
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])",
                  " ", text)
    text = text.casefold().translate(_HOMOGLYPHS)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)
                   and unicodedata.category(c) not in ("Cf", "Cc"))
    segments = [part for part in re.split(r"[^a-z0-9]+", text) if part]
    return "".join(segments), segments


def _prohibited_canonical(key: Any) -> str | None:
    joined, segments = _normalize_key(key)
    candidates = [joined, joined.rstrip("0123456789"), *segments,
                  *[part.rstrip("0123456789") for part in segments]]
    for candidate in candidates:
        if candidate in PROHIBITED_KEYS:
            return candidate
    for candidate in candidates:
        if candidate in _PROHIBITED_SEGMENTS:
            return candidate
    return None
SUITES = {
    "self_test": [sys.executable, "-m", "unittest", "test_agent_test.py"],
}
TASK_STATUSES = {"aberta", "fechada_verificada", "fechada_nao_verificada"}


class DuplicateKeyError(ValueError):
    """A JSON object contained the same key more than once."""

    def __init__(self, key: str):
        super().__init__(f"chave_duplicada_{key}")
        self.key = key


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(str(key))
        result[key] = value
    return result


def _reject_constant(value: str) -> Any:
    raise ValueError(f"constante_json_invalida_{value}")


def parse_json_strict(raw: str) -> Any:
    """Parse JSON rejecting duplicate keys and non-JSON constants.

    Python's default parser silently keeps the last duplicate key. That
    allowed one envelope to declare ``verbo: estado`` and then
    ``verbo: publicar``; different readers could disagree about the call.
    """
    return json.loads(
        raw,
        object_pairs_hook=_strict_object,
        parse_constant=_reject_constant,
    )


def _prohibited_paths(value: Any, prefix: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            # Presence is enough: null/""/false/0/[]/{} must not bypass
            # the barrier (GPT audit delta, 2026-12-27).
            canonical = _prohibited_canonical(key)
            if canonical:
                found.append(canonical)
            found.extend(_prohibited_paths(item, path))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_prohibited_paths(item, f"{prefix}[{index}]"))
    return found


def validate(call: Any, scope: str = "ler", seen: set[str] | None = None) -> list[str]:
    """Return named validation failures; an empty list means valid."""
    seen = seen or set()
    if not isinstance(call, dict):
        return ["chamada_nao_objeto"]

    errors: list[str] = []
    for field in REQUIRED:
        value = call.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"falta_ou_tipo_invalido_{field}")

    for path in _prohibited_paths(call):
        errors.append(f"campo_proibido_{path}")
    for key in call:
        if key not in ALLOWED_FIELDS and not _prohibited_canonical(key):
            joined = _normalize_key(key)[0] or "campo"
            errors.append(f"campo_fora_schema_{joined[:48]}")
    for field in ("id", "ator", "idempotencia", "tarefa_id"):
        value = call.get(field)
        if isinstance(value, str) and value.strip() and (
            len(value) > 128 or any(c.isspace() for c in value)
            or any(unicodedata.category(c) in ("Cf", "Cc")
                   for c in value)
        ):
            errors.append(f"campo_formato_invalido_{field}")

    verb = call.get("verbo")
    if verb not in VERBS:
        errors.append("verbo_fora_allowlist")
        return errors
    for field in ("tarefa_id", "suite"):
        if field in call and field not in _FIELDS_BY_VERB[verb]:
            errors.append(f"campo_nao_aplicavel_{field}_para_{verb}")

    minimum_scope, _ = VERBS[verb]
    if SCOPES.get(scope, -1) < SCOPES[minimum_scope]:
        errors.append("escopo_insuficiente")
    if call.get("gate") not in GATES:
        errors.append("gate_fora_allowlist")
    if call.get("idempotencia") in seen:
        errors.append("idempotencia_repetida")

    if verb in {"abrir", "conferir", "fechar"}:
        task_id = call.get("tarefa_id")
        if not isinstance(task_id, str) or not task_id.strip():
            errors.append("falta_ou_tipo_invalido_tarefa_id")
    if verb in {"conferir", "ciclo"} and "suite" in call:
        if not isinstance(call["suite"], str):
            errors.append("tipo_invalido_suite")
        elif call["suite"] not in SUITES:
            errors.append("suite_fora_registro")
    return errors


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _sign(value: Any, key: bytes) -> str:
    return hmac.new(key, _canonical(value), hashlib.sha256).hexdigest()


def _result_exit_code(result: dict[str, Any]) -> int:
    """Map a result to the process exit code without hiding failure."""
    if "barrado" in result:
        return 2
    if "pendente_aprovacao_vinculada" in result:
        return 3
    exit_code = result.get("exit_code")
    if isinstance(exit_code, int) and not isinstance(exit_code, bool):
        if exit_code == 0:
            return 0
        return exit_code if 1 <= exit_code <= 125 else 1
    if result.get("status") == "fechada_nao_verificada":
        return 1
    return 0


def _proof_material(body: dict[str, Any]) -> dict[str, Any]:
    return {
        name: body.get(name)
        for name in (
            "id", "verbo", "ator", "idempotencia", "tarefa_id",
            "suite", "resultado", "exit_code", "versao", "assinado",
        )
    }


def response(
    call: dict[str, Any], result: dict[str, Any], key: bytes | None = None
) -> dict[str, Any]:
    body = {
        "id": call.get("id"),
        "verbo": call.get("verbo"),
        "ator": call.get("ator"),
        "idempotencia": call.get("idempotencia"),
        "tarefa_id": call.get("tarefa_id"),
        "suite": call.get("suite"),
        "resultado": result,
        "exit_code": _result_exit_code(result),
        "versao": VERSION,
        "assinado": key is not None,
    }
    if key is not None:
        # Full 64-hex proof: no truncation anywhere.
        body["prova_hash"] = _sign(_proof_material(body), key)
        body["assinatura"] = _sign(body, key)
    else:
        # Unsigned: empty proof, explicitly marked. A bare hash is
        # correlation, never proof; verify_response() rejects it.
        body["prova_hash"] = ""
        body["assinatura"] = ""
    body["hash"] = hashlib.sha256(_canonical(body)).hexdigest()
    return body


def verify_response(body: Any, key: bytes) -> bool:
    """Verify exit, proof hash and HMAC signature; tampering fails."""
    if not isinstance(body, dict):
        return False
    if set(body) != {
        "id", "verbo", "ator", "idempotencia", "tarefa_id", "suite",
        "resultado", "exit_code", "versao", "assinado",
        "prova_hash", "assinatura", "hash",
    }:
        return False
    if body.get("versao") != VERSION or body.get("assinado") is not True:
        return False
    if not isinstance(body.get("resultado"), dict):
        return False
    if body.get("exit_code") != _result_exit_code(body["resultado"]):
        return False
    proof = body.get("prova_hash")
    signature = body.get("assinatura")
    digest = body.get("hash")
    for value in (proof, signature, digest):
        if not isinstance(value, str) or re.fullmatch(
            r"[0-9a-f]{64}", value
        ) is None:
            return False
    if not hmac.compare_digest(proof, _sign(_proof_material(body), key)):
        return False
    unsigned = {
        name: value for name, value in body.items()
        if name not in ("assinatura", "hash")
    }
    if not hmac.compare_digest(signature, _sign(unsigned, key)):
        return False
    expected = hashlib.sha256(_canonical(
        {**unsigned, "assinatura": signature})).hexdigest()
    return hmac.compare_digest(digest, expected)


class StateError(ValueError):
    def __init__(self, code: str, key: bytes | None = None):
        super().__init__(code)
        self.code = code
        self.key = key


def _key_path(state_path: Path) -> Path:
    return state_path.with_suffix(state_path.suffix + ".key")


def _marker_path(state_path: Path) -> Path:
    return state_path.with_suffix(state_path.suffix + ".initialized")


def _load_or_create_key(state_path: Path) -> tuple[bytes, bool]:
    env_key = os.environ.get("AUTOEVOLUI_AGENT_TEST_HMAC_KEY")
    if env_key:
        return env_key.encode("utf-8"), False
    key_path = _key_path(state_path)
    if key_path.exists():
        try:
            mode = stat.S_IMODE(key_path.stat().st_mode)
            key = key_path.read_bytes().strip()
        except OSError as exc:
            raise StateError("estado_chave_ilegivel") from exc
        if os.name == "posix" and mode & 0o077:
            raise StateError("estado_chave_permissao_insegura")
        if not key:
            raise StateError("estado_chave_ilegivel")
        return key, False
    try:
        key_path.parent.mkdir(parents=True, exist_ok=True)
        key = secrets.token_hex(32).encode("ascii")
        descriptor = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(key + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        raise StateError("estado_chave_ilegivel") from exc
    return key, True


def _validate_state_payload(payload: Any) -> dict[str, Any]:
    """Reject structurally invalid or duplicate-bearing signed state."""
    if not isinstance(payload, dict):
        raise StateError("estado_adulterado")
    tasks = payload.get("tarefas")
    idempotency = payload.get("idempotencia")
    calls = payload.get("chamadas", [])
    if not isinstance(tasks, dict):
        raise StateError("estado_adulterado")
    if not isinstance(idempotency, list) or not isinstance(calls, list):
        raise StateError("estado_adulterado")
    for values in (idempotency, calls):
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise StateError("estado_adulterado")
        if len(set(values)) != len(values):
            raise StateError("estado_adulterado")
    for task_id, task in tasks.items():
        if not isinstance(task_id, str) or not task_id.strip():
            raise StateError("estado_adulterado")
        if not isinstance(task, dict):
            raise StateError("estado_adulterado")
        if task.get("status") not in TASK_STATUSES:
            raise StateError("estado_adulterado")
        if not isinstance(task.get("ator"), str) or not task["ator"].strip():
            raise StateError("estado_adulterado")
        exit_code = task.get("exit_code")
        if exit_code is not None and (
            not isinstance(exit_code, int) or isinstance(exit_code, bool)
        ):
            raise StateError("estado_adulterado")
        suite = task.get("suite")
        if suite is not None and suite not in SUITES:
            raise StateError("estado_adulterado")
        registered = task.get("conferir_registrado_pelo_executor")
        if registered is not None and not isinstance(registered, bool):
            raise StateError("estado_adulterado")
        if task["status"] == "fechada_verificada" and exit_code not in (None, 0):
            raise StateError("estado_adulterado")
        if task["status"] == "fechada_nao_verificada" and exit_code == 0:
            raise StateError("estado_adulterado")
    payload["chamadas"] = calls
    return payload


def load_state(path: Path) -> tuple[dict[str, Any], bytes]:
    """Load HMAC-signed state, creating a local key only for a new state."""
    key, created_key = _load_or_create_key(path)
    if not path.exists():
        # The marker is the local anchor that distinguishes first use from
        # deleting the state to replay calls. This also covers an HMAC key
        # supplied by environment, where no key file remains behind.
        marker = _marker_path(path)
        marker_initialized = marker.exists() and marker.stat().st_size > 0
        if marker_initialized or (
            not created_key
            and not os.environ.get("AUTOEVOLUI_AGENT_TEST_HMAC_KEY")
        ):
            raise StateError("estado_ausente_com_chave", key)
        initial = {"tarefas": {}, "idempotencia": [], "chamadas": []}
        save_state(path, initial, key)
        return initial, key
    try:
        envelope = parse_json_strict(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise StateError("estado_adulterado", key) from exc
    if not isinstance(envelope, dict):
        raise StateError("estado_adulterado", key)
    payload = envelope.get("payload")
    signature = envelope.get("assinatura")
    if not isinstance(payload, dict) or not isinstance(signature, str):
        raise StateError("estado_adulterado", key)
    if not hmac.compare_digest(signature, _sign(payload, key)):
        raise StateError("estado_adulterado", key)
    try:
        return _validate_state_payload(payload), key
    except StateError as exc:
        raise StateError(exc.code, key) from exc


def save_state(path: Path, state: dict[str, Any], key: bytes) -> None:
    _validate_state_payload(state)
    path.parent.mkdir(parents=True, exist_ok=True)
    envelope = {"payload": state, "assinatura": _sign(state, key)}
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        handle.write(
            json.dumps(envelope, ensure_ascii=False, indent=2, sort_keys=True)
            + "\n"
        )
        handle.flush()
        os.fsync(handle.fileno())
    temporary.replace(path)
    marker = _marker_path(path)
    if not marker.exists() or marker.stat().st_size == 0:
        marker.write_text("initialized\n", encoding="utf-8")
    try:
        directory_fd = os.open(path.parent, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(directory_fd)
    except OSError:
        pass
    finally:
        os.close(directory_fd)


# Windows locks are mandatory: lock one byte far past the content so readers are not blocked.
_WINDOWS_LOCK_OFFSET = 1 << 30
_WINDOWS_LOCK_TIMEOUT = 30.0


def _lock_windows(descriptor: int) -> None:
    deadline = time.monotonic() + _WINDOWS_LOCK_TIMEOUT
    while True:
        os.lseek(descriptor, _WINDOWS_LOCK_OFFSET, os.SEEK_SET)
        try:
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
            return
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.02)


def _unlock_windows(descriptor: int) -> None:
    os.lseek(descriptor, _WINDOWS_LOCK_OFFSET, os.SEEK_SET)
    msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)


@contextlib.contextmanager
def _state_lock(state_path: Path) -> Iterator[None]:
    """Serialize load-modify-save so concurrent duplicates cannot both win."""
    state_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = _marker_path(state_path)
    with lock_path.open("a+", encoding="utf-8") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        elif msvcrt is not None:
            _lock_windows(handle.fileno())
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            elif msvcrt is not None:
                _unlock_windows(handle.fileno())


def run_suite(name: str) -> tuple[int, str]:
    command = SUITES[name]
    try:
        completed = subprocess.run(
            command,
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, "suite_timeout"
    except OSError as exc:
        return 127, f"suite_nao_executou:{type(exc).__name__}"
    output = (completed.stdout + completed.stderr).strip()
    return completed.returncode, output[-1000:]


def _barred(
    call: dict[str, Any], key: bytes, *codes: str, **extra: Any
) -> dict[str, Any]:
    result: dict[str, Any] = {"barrado": list(codes), **extra}
    return response(call, result, key)


def _execute_locked(
    call: dict[str, Any],
    scope: str,
    state_path: Path,
) -> dict[str, Any]:
    try:
        state, key = load_state(state_path)
    except StateError as exc:
        return response(call, {"barrado": [exc.code]}, exc.key)

    seen = set(state["idempotencia"])
    errors = validate(call, scope=scope, seen=seen)
    if errors:
        result: dict[str, Any] = {"barrado": errors}
        if "gate_fora_allowlist" in errors:
            result["gates_aceitos"] = list(GATES)
        if "verbo_fora_allowlist" in errors:
            result["verbos_aceitos"] = sorted(VERBS)
        if "suite_fora_registro" in errors:
            result["suites_aceitas"] = sorted(SUITES)
        return response(call, result, key)

    verb = call["verbo"]
    tasks: dict[str, Any] = state["tarefas"]

    if verb == "estado":
        result = {
            "tarefas": len(tasks),
            "abertas": sum(1 for task in tasks.values() if task["status"] == "aberta"),
            "fechadas_verificadas": sum(
                1 for task in tasks.values()
                if task["status"] == "fechada_verificada"
            ),
            "integridade_estado": "ok",
        }
        return response(call, result, key)

    # Duplicate accepted call ids block before any semantic execution and
    # do not consume the new idempotency key.
    if call["id"] in state["chamadas"]:
        return _barred(call, key, "chamada_duplicada")

    def accept() -> None:
        state["idempotencia"].append(call["idempotencia"])
        state["chamadas"].append(call["id"])

    if VERBS[verb][1]:
        # A pending irreversible call is still a consumed call: replaying
        # its idempotency key must fail instead of creating a second
        # approval request. Barred calls do not consume keys.
        accept()
        save_state(state_path, state, key)
        return response(call, {"pendente_aprovacao_vinculada": verb}, key)

    if verb == "ciclo":
        suite = call.get("suite", "self_test")
        if suite not in SUITES:
            return _barred(call, key, "suite_fora_registro", suite=suite)
        task_id = f"ciclo-{call['id']}"
        if task_id in tasks:
            return _barred(call, key, "tarefa_ja_existe", tarefa_id=task_id)
        exit_code, output = run_suite(suite)
        accept()
        tasks[task_id] = {
            "status": (
                "fechada_verificada" if exit_code == 0
                else "fechada_nao_verificada"
            ),
            "ator": call["ator"],
            "exit_code": exit_code,
            "suite": suite,
            "conferir_registrado_pelo_executor": True,
        }
        save_state(state_path, state, key)
        return response(call, {
            "tarefa_id": task_id,
            "suite": suite,
            "exit_code": exit_code,
            "status": tasks[task_id]["status"],
            "saida_resumo": output,
        }, key)

    task_id = call["tarefa_id"]
    if verb == "abrir":
        if task_id in tasks:
            return _barred(call, key, "tarefa_ja_existe", tarefa_id=task_id)
        accept()
        tasks[task_id] = {"status": "aberta", "ator": call["ator"]}
        save_state(state_path, state, key)
        return response(
            call,
            {"tarefa_id": task_id, "status": "aberta", "exit_code": 0},
            key,
        )

    if task_id not in tasks:
        return _barred(call, key, "tarefa_inexistente", tarefa_id=task_id)
    if tasks[task_id].get("ator") != call["ator"]:
        return _barred(
            call, key, "ator_diferente_do_vinculo", tarefa_id=task_id
        )
    if tasks[task_id]["status"] != "aberta":
        return _barred(call, key, "tarefa_ja_fechada", tarefa_id=task_id)

    if verb == "conferir":
        suite = call.get("suite", "self_test")
        if suite not in SUITES:
            return _barred(call, key, "suite_fora_registro", suite=suite)
        exit_code, output = run_suite(suite)
        accept()
        tasks[task_id]["exit_code"] = exit_code
        tasks[task_id]["suite"] = suite
        tasks[task_id]["conferir_registrado_pelo_executor"] = True
        save_state(state_path, state, key)
        return response(call, {
            "tarefa_id": task_id,
            "suite": suite,
            "exit_code": exit_code,
            "saida_resumo": output,
        }, key)

    # fechar: a manually inserted exit_code is never enough; only a
    # conferir step registered by this executor can verify the task.
    if not tasks[task_id].get("conferir_registrado_pelo_executor"):
        return _barred(
            call,
            key,
            "conferir_nao_registrado_pelo_executor",
            tarefa_id=task_id,
        )
    verified = tasks[task_id].get("exit_code") == 0
    accept()
    tasks[task_id]["status"] = (
        "fechada_verificada" if verified else "fechada_nao_verificada"
    )
    save_state(state_path, state, key)
    return response(call, {
        "tarefa_id": task_id,
        "status": tasks[task_id]["status"],
        "exit_code": 0 if verified else 1,
    }, key)


def execute(
    call: dict[str, Any],
    scope: str = "ler",
    state_path: Path = Path(".agent-test-state.json"),
) -> dict[str, Any]:
    with _state_lock(state_path):
        return _execute_locked(call, scope=scope, state_path=state_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AUTOEVOLUI callable-agent test sandbox")
    parser.add_argument("--envelope", help="JSON envelope as a string")
    parser.add_argument("--envelope-file", type=Path, help="File containing a JSON envelope")
    parser.add_argument("--scope", choices=sorted(SCOPES), default="ler")
    parser.add_argument("--state", type=Path, default=Path(".agent-test-state.json"))
    args = parser.parse_args(argv)

    if bool(args.envelope) == bool(args.envelope_file):
        parser.error("use exactly one of --envelope or --envelope-file")
    try:
        raw = (
            args.envelope
            if args.envelope
            else args.envelope_file.read_text(encoding="utf-8")
        )
    except OSError:
        print(json.dumps({
            "barrado": ["envelope_ilegivel"],
            "exit_code": 2,
            "versao": VERSION,
        }))
        return 2
    try:
        call = parse_json_strict(raw)
    except DuplicateKeyError as exc:
        print(json.dumps({
            "barrado": [f"chave_duplicada_{exc.key}"],
            "exit_code": 2,
            "versao": VERSION,
        }))
        return 2
    except (json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({
            "barrado": ["json_invalido"],
            "detalhe": str(exc),
            "exit_code": 2,
            "versao": VERSION,
        }))
        return 2
    if not isinstance(call, dict):
        print(json.dumps({
            "barrado": ["chamada_nao_objeto"],
            "exit_code": 2,
            "versao": VERSION,
        }))
        return 2
    result = execute(call, scope=args.scope, state_path=args.state)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())

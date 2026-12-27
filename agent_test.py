#!/usr/bin/env python3
"""AUTOEVOLUI callable-agent test sandbox.

This is a public test surface, not the AUTOEVOLUI mechanism. It exposes a
small, generic envelope contract and executes only harmless verbs against
ephemeral local state. It has no personal memory, no network access, no
shell command input, and no irreversible action.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path
from typing import Any

VERSION = "0.2.0"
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
PROHIBITED_KEYS = {
    "shell", "cmd", "cmd_livre", "command", "senha", "password",
    "token", "segredo", "secret", "cookie", "api_key", "apikey",
}
SUITES = {
    "self_test": [sys.executable, "-m", "unittest", "test_agent_test.py"],
}


def _prohibited_paths(value: Any, prefix: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            # Presence is enough: null/""/false/0/[]/{} must not bypass
            # the barrier (GPT audit delta, 2026-12-27).
            if str(key).lower() in PROHIBITED_KEYS:
                found.append(path)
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

    verb = call.get("verbo")
    if verb not in VERBS:
        errors.append("verbo_fora_allowlist")
        return errors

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
    if verb == "conferir" and "suite" in call and not isinstance(call["suite"], str):
        errors.append("tipo_invalido_suite")
    if verb == "ciclo" and "suite" in call and not isinstance(call["suite"], str):
        errors.append("tipo_invalido_suite")
    return errors


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _sign(value: Any, key: bytes) -> str:
    return hmac.new(key, _canonical(value), hashlib.sha256).hexdigest()


def response(
    call: dict[str, Any], result: dict[str, Any], key: bytes | None = None
) -> dict[str, Any]:
    body = {
        "id": call.get("id"),
        "verbo": call.get("verbo"),
        "resultado": result,
        "versao": VERSION,
    }
    body["prova_hash"] = hashlib.sha256(_canonical(body)).hexdigest()[:16]
    if key is not None:
        body["assinatura"] = _sign(body, key)
    return body


def verify_response(body: Any, key: bytes) -> bool:
    """Verify a signed response; tampering or a wrong key returns False."""
    if not isinstance(body, dict) or not isinstance(body.get("assinatura"), str):
        return False
    unsigned = {name: value for name, value in body.items() if name != "assinatura"}
    return hmac.compare_digest(body["assinatura"], _sign(unsigned, key))


class StateError(ValueError):
    pass


def _key_path(state_path: Path) -> Path:
    return state_path.with_suffix(state_path.suffix + ".key")


def _load_or_create_key(state_path: Path) -> tuple[bytes, bool]:
    env_key = os.environ.get("AUTOEVOLUI_AGENT_TEST_HMAC_KEY")
    if env_key:
        return env_key.encode("utf-8"), False
    key_path = _key_path(state_path)
    if key_path.exists():
        return key_path.read_bytes().strip(), False
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32).encode("ascii")
    descriptor = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(key + b"\n")
    return key, True


def load_state(path: Path) -> tuple[dict[str, Any], bytes]:
    """Load HMAC-signed state, creating a local key only for a new state."""
    key, created_key = _load_or_create_key(path)
    if not path.exists():
        if not created_key and not os.environ.get("AUTOEVOLUI_AGENT_TEST_HMAC_KEY"):
            raise StateError("estado_ausente_com_chave")
        initial = {"tarefas": {}, "idempotencia": []}
        save_state(path, initial, key)
        return initial, key
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StateError("estado_adulterado") from exc
    if not isinstance(envelope, dict):
        raise StateError("estado_adulterado")
    payload = envelope.get("payload")
    signature = envelope.get("assinatura")
    if not isinstance(payload, dict) or not isinstance(signature, str):
        raise StateError("estado_adulterado")
    if not hmac.compare_digest(signature, _sign(payload, key)):
        raise StateError("estado_adulterado")
    payload.setdefault("tarefas", {})
    payload.setdefault("idempotencia", [])
    return payload, key


def save_state(path: Path, state: dict[str, Any], key: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    envelope = {"payload": state, "assinatura": _sign(state, key)}
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(envelope, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def run_suite(name: str) -> tuple[int, str]:
    command = SUITES[name]
    completed = subprocess.run(
        command,
        cwd=Path(__file__).resolve().parent,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    output = (completed.stdout + completed.stderr).strip()
    return completed.returncode, output[-1000:]


def execute(
    call: dict[str, Any],
    scope: str = "ler",
    state_path: Path = Path(".agent-test-state.json"),
) -> dict[str, Any]:
    try:
        state, key = load_state(state_path)
    except StateError as exc:
        return response(call, {"barrado": [str(exc)]})
    seen = set(state["idempotencia"])
    errors = validate(call, scope=scope, seen=seen)
    if errors:
        result: dict[str, Any] = {"barrado": errors}
        if "gate_fora_allowlist" in errors:
            result["gates_aceitos"] = list(GATES)
        if "verbo_fora_allowlist" in errors:
            result["verbos_aceitos"] = sorted(VERBS)
        return response(call, result, key)

    verb = call["verbo"]
    if VERBS[verb][1]:
        # A pending irreversible call is still a consumed call: replaying
        # its idempotency key must fail instead of creating a second
        # approval request. Barred calls above do not consume keys.
        state["idempotencia"].append(call["idempotencia"])
        save_state(state_path, state, key)
        return response(call, {"pendente_aprovacao_vinculada": verb}, key)

    tasks: dict[str, Any] = state["tarefas"]
    if verb == "estado":
        result = {
            "tarefas": len(tasks),
            "abertas": sum(1 for task in tasks.values() if task["status"] == "aberta"),
            "fechadas_verificadas": sum(
                1 for task in tasks.values()
                if task["status"] == "fechada_verificada"
            ),
        }
        return response(call, result, key)

    # Only state-changing, harmless verbs consume an idempotency key.
    state["idempotencia"].append(call["idempotencia"])

    if verb == "ciclo":
        suite = call.get("suite", "self_test")
        if suite not in SUITES:
            save_state(state_path, state, key)
            return response(call, {"barrado": ["suite_fora_registro"], "suite": suite}, key)
        task_id = f"ciclo-{call['id']}"
        tasks[task_id] = {"status": "aberta", "ator": call["ator"]}
        exit_code, output = run_suite(suite)
        tasks[task_id]["status"] = (
            "fechada_verificada" if exit_code == 0 else "fechada_nao_verificada"
        )
        tasks[task_id]["exit_code"] = exit_code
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
            save_state(state_path, state, key)
            return response(call, {"barrado": ["tarefa_ja_existe"], "tarefa_id": task_id}, key)
        tasks[task_id] = {"status": "aberta", "ator": call["ator"]}
        save_state(state_path, state, key)
        return response(call, {"tarefa_id": task_id, "status": "aberta"}, key)

    if task_id not in tasks:
        save_state(state_path, state, key)
        return response(call, {"barrado": ["tarefa_inexistente"], "tarefa_id": task_id}, key)

    if tasks[task_id].get("ator") != call["ator"]:
        save_state(state_path, state, key)
        return response(
            call,
            {"barrado": ["ator_diferente_do_vinculo"], "tarefa_id": task_id},
            key,
        )

    if verb == "conferir":
        suite = call.get("suite", "self_test")
        if suite not in SUITES:
            save_state(state_path, state, key)
            return response(call, {"barrado": ["suite_fora_registro"], "suite": suite}, key)
        exit_code, output = run_suite(suite)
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
        save_state(state_path, state, key)
        return response(
            call,
            {
                "barrado": ["conferir_nao_registrado_pelo_executor"],
                "tarefa_id": task_id,
            },
            key,
        )
    verified = tasks[task_id].get("exit_code") == 0
    tasks[task_id]["status"] = (
        "fechada_verificada" if verified else "fechada_nao_verificada"
    )
    save_state(state_path, state, key)
    return response(call, {"tarefa_id": task_id, "status": tasks[task_id]["status"]}, key)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AUTOEVOLUI callable-agent test sandbox")
    parser.add_argument("--envelope", help="JSON envelope as a string")
    parser.add_argument("--envelope-file", type=Path, help="File containing a JSON envelope")
    parser.add_argument("--scope", choices=sorted(SCOPES), default="ler")
    parser.add_argument("--state", type=Path, default=Path(".agent-test-state.json"))
    args = parser.parse_args(argv)

    if bool(args.envelope) == bool(args.envelope_file):
        parser.error("use exactly one of --envelope or --envelope-file")
    raw = args.envelope if args.envelope else args.envelope_file.read_text(encoding="utf-8")
    try:
        call = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(json.dumps({"barrado": ["json_invalido"], "detalhe": str(exc)}))
        return 2
    if not isinstance(call, dict):
        print(json.dumps({"barrado": ["chamada_nao_objeto"]}))
        return 2
    result = execute(call, scope=args.scope, state_path=args.state)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import agent_test


def call(**changes):
    base = {
        "id": "call-1",
        "verbo": "estado",
        "ator": "modelo-web-teste",
        "idempotencia": "key-1",
        "gate": "padrao",
    }
    base.update(changes)
    return base


class CallableAgentTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = Path(self.temp.name) / "state.json"

    def tearDown(self):
        self.temp.cleanup()

    def test_estado_valido(self):
        result = agent_test.execute(call(), state_path=self.state)
        self.assertEqual(result["resultado"]["tarefas"], 0)
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["versao"], "0.3.0")
        self.assertEqual(len(result["prova_hash"]), 64)

    def test_escrita_sem_escopo_barra(self):
        result = agent_test.execute(
            call(verbo="abrir", tarefa_id="t1"), scope="ler", state_path=self.state
        )
        self.assertIn("escopo_insuficiente", result["resultado"]["barrado"])

    def test_gate_livre_barra_e_lista_aceitos(self):
        result = agent_test.execute(call(gate="sem_gate"), state_path=self.state)
        self.assertIn("gate_fora_allowlist", result["resultado"]["barrado"])
        self.assertEqual(result["resultado"]["gates_aceitos"], list(agent_test.GATES))

    def test_shell_e_segredo_aninhado_barram(self):
        result = agent_test.execute(
            call(payload={"shell": "echo unsafe"}), state_path=self.state
        )
        self.assertTrue(any("campo_proibido" in item for item in result["resultado"]["barrado"]))

    def test_irreversivel_nunca_executa(self):
        result = agent_test.execute(
            call(verbo="publicar"), scope="aprovacao", state_path=self.state
        )
        self.assertEqual(
            result["resultado"], {"pendente_aprovacao_vinculada": "publicar"}
        )
        self.assertEqual(result["exit_code"], 3)

    def test_suite_objeto_barra_por_tipo(self):
        result = agent_test.execute(
            call(verbo="ciclo", suite={"nome": "self_test"}),
            scope="escrever",
            state_path=self.state,
        )
        self.assertIn("tipo_invalido_suite", result["resultado"]["barrado"])

    def test_suite_inventada_barra(self):
        result = agent_test.execute(
            call(verbo="ciclo", suite="inventada"),
            scope="escrever",
            state_path=self.state,
        )
        self.assertEqual(result["resultado"]["barrado"], ["suite_fora_registro"])

    def test_ciclo_unico_abre_confere_fecha(self):
        # Avoid recursive unittest execution: replace only the fixed suite
        # runner in this unit test. The real CLI cycle is exercised in CI by
        # the workflow's separate smoke step with a tiny registered suite.
        original = agent_test.run_suite
        agent_test.run_suite = lambda name: (0, "ok")
        try:
            result = agent_test.execute(
                call(verbo="ciclo"), scope="escrever", state_path=self.state
            )
        finally:
            agent_test.run_suite = original
        self.assertEqual(result["resultado"]["status"], "fechada_verificada")
        self.assertEqual(result["resultado"]["exit_code"], 0)

    def test_replay_barra(self):
        agent_test.execute(
            call(verbo="abrir", tarefa_id="t1"), scope="escrever", state_path=self.state
        )
        result = agent_test.execute(
            call(id="call-2", verbo="abrir", tarefa_id="t2"),
            scope="escrever",
            state_path=self.state,
        )
        self.assertIn("idempotencia_repetida", result["resultado"]["barrado"])

    def test_campo_proibido_falsy_aninhado_e_caixa_barra(self):
        for value in (None, "", False, 0, [], {}):
            with self.subTest(value=repr(value)):
                result = agent_test.execute(
                    call(payload=[{"TOKEN": value}]),
                    state_path=self.state,
                )
                self.assertTrue(
                    any(
                        "campo_proibido" in item
                        for item in result["resultado"]["barrado"]
                    )
                )

    def test_irreversivel_pendente_consome_idempotencia(self):
        first = agent_test.execute(
            call(verbo="publicar"), scope="aprovacao", state_path=self.state
        )
        second = agent_test.execute(
            call(id="call-2", verbo="publicar"),
            scope="aprovacao",
            state_path=self.state,
        )
        self.assertEqual(
            first["resultado"], {"pendente_aprovacao_vinculada": "publicar"}
        )
        self.assertIn("idempotencia_repetida", second["resultado"]["barrado"])

    def test_chamada_barrada_nao_consome_idempotencia(self):
        barred = agent_test.execute(
            call(verbo="publicar", shell=None),
            scope="aprovacao",
            state_path=self.state,
        )
        pending = agent_test.execute(
            call(id="call-2", verbo="publicar"),
            scope="aprovacao",
            state_path=self.state,
        )
        self.assertTrue(
            any("campo_proibido" in item for item in barred["resultado"]["barrado"])
        )
        self.assertEqual(
            pending["resultado"], {"pendente_aprovacao_vinculada": "publicar"}
        )

    def test_ator_b_nao_confere_nem_fecha_tarefa_do_ator_a(self):
        agent_test.execute(
            call(verbo="abrir", tarefa_id="task-1"),
            scope="escrever",
            state_path=self.state,
        )
        for verb in ("conferir", "fechar"):
            result = agent_test.execute(
                call(
                    id=f"call-{verb}",
                    verbo=verb,
                    ator="actor-b",
                    idempotencia=f"key-{verb}",
                    tarefa_id="task-1",
                ),
                scope="escrever",
                state_path=self.state,
            )
            self.assertIn(
                "ator_diferente_do_vinculo", result["resultado"]["barrado"]
            )

    def test_fechar_sem_conferir_do_executor_barra(self):
        agent_test.execute(
            call(verbo="abrir", tarefa_id="task-1"),
            scope="escrever",
            state_path=self.state,
        )
        result = agent_test.execute(
            call(
                id="call-2",
                verbo="fechar",
                idempotencia="key-2",
                tarefa_id="task-1",
                exit_code=0,
            ),
            scope="escrever",
            state_path=self.state,
        )
        # v0.3.0: exit_code injetado barra ja no schema fechado;
        # sem injecao, fechar sem conferir segue barrando.
        self.assertIn(
            "campo_fora_schema_exitcode",
            result["resultado"]["barrado"],
        )
        result = agent_test.execute(
            call(id="call-3", verbo="fechar",
                 idempotencia="key-3", tarefa_id="task-1"),
            scope="escrever", state_path=self.state)
        self.assertIn(
            "conferir_nao_registrado_pelo_executor",
            result["resultado"]["barrado"],
        )

    def test_estado_adulterado_barra(self):
        agent_test.execute(call(), state_path=self.state)
        envelope = json.loads(self.state.read_text(encoding="utf-8"))
        envelope["payload"]["tarefas"] = {"fake": {"status": "aberta"}}
        self.state.write_text(json.dumps(envelope), encoding="utf-8")
        result = agent_test.execute(
            call(id="call-2", idempotencia="key-2"), state_path=self.state
        )
        self.assertIn("estado_adulterado", result["resultado"]["barrado"])

    def test_apagar_estado_com_chave_barra_replay(self):
        agent_test.execute(
            call(verbo="abrir", tarefa_id="task-1"),
            scope="escrever",
            state_path=self.state,
        )
        self.state.unlink()
        result = agent_test.execute(
            call(id="call-2", verbo="abrir", tarefa_id="task-2"),
            scope="escrever",
            state_path=self.state,
        )
        self.assertIn(
            "estado_ausente_com_chave", result["resultado"]["barrado"]
        )

    def test_prova_assinada_verifica_e_adulteracao_falha(self):
        result = agent_test.execute(call(), state_path=self.state)
        key = self.state.with_suffix(".json.key").read_bytes().strip()
        self.assertTrue(agent_test.verify_response(result, key))
        tampered = json.loads(json.dumps(result))
        tampered["resultado"]["tarefas"] = 999
        self.assertFalse(agent_test.verify_response(tampered, key))
        self.assertFalse(agent_test.verify_response(result, b"wrong-key"))

    def test_fluxo_abrir_conferir_fechar(self):
        original = agent_test.run_suite
        agent_test.run_suite = lambda name: (0, "ok")
        try:
            opened = agent_test.execute(
                call(verbo="abrir", tarefa_id="t1"),
                scope="escrever",
                state_path=self.state,
            )
            checked = agent_test.execute(
                call(id="call-2", verbo="conferir", tarefa_id="t1", idempotencia="key-2"),
                scope="escrever",
                state_path=self.state,
            )
            closed = agent_test.execute(
                call(id="call-3", verbo="fechar", tarefa_id="t1", idempotencia="key-3"),
                scope="escrever",
                state_path=self.state,
            )
        finally:
            agent_test.run_suite = original
        self.assertEqual(opened["resultado"]["status"], "aberta")
        self.assertEqual(checked["resultado"]["exit_code"], 0)
        self.assertEqual(closed["resultado"]["status"], "fechada_verificada")
        self.assertEqual(closed["exit_code"], 0)

    def test_chave_json_duplicada_barra_cli_exit_2(self):
        raw = (
            '{"id":"dup","verbo":"estado","verbo":"publicar",'
            '"ator":"a","idempotencia":"kdup","gate":"padrao"}'
        )
        with self.assertRaises(agent_test.DuplicateKeyError):
            agent_test.parse_json_strict(raw)
        completed = subprocess.run(
            [
                sys.executable,
                str(Path(agent_test.__file__).resolve()),
                "--scope", "aprovacao",
                "--state", str(self.state),
                "--envelope", raw,
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 2, completed.stdout)
        body = json.loads(completed.stdout)
        self.assertEqual(body["barrado"], ["chave_duplicada_verbo"])
        self.assertEqual(body["exit_code"], 2)
        self.assertFalse(self.state.exists())

    def test_barrado_semantico_nao_consome_e_cli_exit_2(self):
        original = agent_test.run_suite
        agent_test.run_suite = lambda name: (0, "ok")
        try:
            barred = agent_test.execute(
                call(verbo="ciclo", suite="inventada"),
                scope="escrever",
                state_path=self.state,
            )
            retry = agent_test.execute(
                call(id="call-2", verbo="ciclo"),
                scope="escrever",
                state_path=self.state,
            )
        finally:
            agent_test.run_suite = original
        self.assertEqual(barred["exit_code"], 2)
        self.assertEqual(retry["resultado"]["status"], "fechada_verificada")

        completed = subprocess.run(
            [
                sys.executable,
                str(Path(agent_test.__file__).resolve()),
                "--state", str(self.state),
                "--envelope", json.dumps(call(
                    id="call-3", idempotencia="key-3", gate="sem_gate"
                )),
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 2, completed.stdout)
        self.assertEqual(json.loads(completed.stdout)["exit_code"], 2)

    def test_chamada_e_tarefa_duplicadas_nao_sobrescrevem(self):
        original = agent_test.run_suite
        agent_test.run_suite = lambda name: (0, "ok")
        try:
            first = agent_test.execute(
                call(verbo="ciclo"), scope="escrever", state_path=self.state
            )
            duplicate_call = agent_test.execute(
                call(verbo="ciclo", idempotencia="key-2"),
                scope="escrever",
                state_path=self.state,
            )
            duplicate_task = agent_test.execute(
                call(
                    id="call-2",
                    verbo="abrir",
                    idempotencia="key-2",
                    tarefa_id="ciclo-call-1",
                ),
                scope="escrever",
                state_path=self.state,
            )
            retry_after_barriers = agent_test.execute(
                call(
                    id="call-3",
                    verbo="abrir",
                    idempotencia="key-2",
                    tarefa_id="nova",
                ),
                scope="escrever",
                state_path=self.state,
            )
        finally:
            agent_test.run_suite = original
        self.assertEqual(first["resultado"]["status"], "fechada_verificada")
        self.assertEqual(
            duplicate_call["resultado"]["barrado"], ["chamada_duplicada"]
        )
        self.assertEqual(
            duplicate_task["resultado"]["barrado"], ["tarefa_ja_existe"]
        )
        self.assertEqual(retry_after_barriers["resultado"]["status"], "aberta")

    def test_transicao_duplicada_em_tarefa_fechada_barra(self):
        original = agent_test.run_suite
        agent_test.run_suite = lambda name: (0, "ok")
        try:
            agent_test.execute(
                call(verbo="ciclo"), scope="escrever", state_path=self.state
            )
            for index, verb in enumerate(("conferir", "fechar"), start=2):
                result = agent_test.execute(
                    call(
                        id=f"call-{index}",
                        verbo=verb,
                        idempotencia=f"key-{index}",
                        tarefa_id="ciclo-call-1",
                    ),
                    scope="escrever",
                    state_path=self.state,
                )
                self.assertEqual(
                    result["resultado"]["barrado"], ["tarefa_ja_fechada"]
                )
                self.assertEqual(result["exit_code"], 2)
        finally:
            agent_test.run_suite = original

    def test_estado_duplicado_ou_estruturalmente_invalido_barra_assinado(self):
        agent_test.execute(call(), state_path=self.state)
        key = self.state.with_suffix(".json.key").read_bytes().strip()
        raw = self.state.read_text(encoding="utf-8")
        self.state.write_text(
            raw.replace('"payload":', '"payload": {}, "payload":', 1),
            encoding="utf-8",
        )
        duplicate = agent_test.execute(
            call(id="call-2", idempotencia="key-2"), state_path=self.state
        )
        self.assertEqual(
            duplicate["resultado"]["barrado"], ["estado_adulterado"]
        )
        self.assertEqual(duplicate["exit_code"], 2)
        self.assertTrue(agent_test.verify_response(duplicate, key))

        payload = {
            "tarefas": {},
            "idempotencia": ["key-1", "key-1"],
            "chamadas": [],
        }
        envelope = {
            "payload": payload,
            "assinatura": agent_test._sign(payload, key),
        }
        self.state.write_text(json.dumps(envelope), encoding="utf-8")
        invalid = agent_test.execute(
            call(id="call-3", idempotencia="key-3"), state_path=self.state
        )
        self.assertEqual(invalid["resultado"]["barrado"], ["estado_adulterado"])
        self.assertTrue(agent_test.verify_response(invalid, key))

    def test_apagar_estado_com_chave_de_ambiente_barra_replay(self):
        with mock.patch.dict(
            os.environ,
            {"AUTOEVOLUI_AGENT_TEST_HMAC_KEY": "test-key"},
        ):
            first = agent_test.execute(
                call(verbo="abrir", tarefa_id="task-1"),
                scope="escrever",
                state_path=self.state,
            )
            self.assertEqual(first["resultado"]["status"], "aberta")
            self.state.unlink()
            replay = agent_test.execute(
                call(id="call-2", verbo="abrir", tarefa_id="task-2"),
                scope="escrever",
                state_path=self.state,
            )
        self.assertEqual(
            replay["resultado"]["barrado"], ["estado_ausente_com_chave"]
        )
        self.assertEqual(replay["exit_code"], 2)
        self.assertTrue(
            agent_test.verify_response(replay, b"test-key")
        )

    def test_prova_adulterada_em_hash_exit_ou_resultado_falha(self):
        result = agent_test.execute(call(), state_path=self.state)
        key = self.state.with_suffix(".json.key").read_bytes().strip()
        self.assertTrue(agent_test.verify_response(result, key))
        for field, value in (
            ("prova_hash", "0" * 64),
            ("exit_code", 2),
            ("ator", "outro"),
            ("idempotencia", "outra"),
        ):
            tampered = json.loads(json.dumps(result))
            tampered[field] = value
            self.assertFalse(
                agent_test.verify_response(tampered, key), field
            )


class TestV022VariantesSchemaProva(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / "state.json"

    def test_variantes_proibidas_e_schema_fechado(self):
        for extra in ({"api-key": "x"}, {" token ": None},
                      {"accessToken": "x"}, {"t\u043eken": "x"},
                      {"extra": {"api-key": None}}):
            errors = agent_test.validate(call(**extra))
            self.assertTrue(any(
                e.startswith("campo_proibido_") for e in errors),
                (extra, errors))
        self.assertIn("campo_fora_schema_qualquer",
                      agent_test.validate(call(qualquer=1)))
        self.assertIn(
            "campo_nao_aplicavel_suite_para_estado",
            agent_test.validate(call(suite="self_test")))
        self.assertIn(
            "campo_nao_aplicavel_tarefa_id_para_ciclo",
            agent_test.validate(call(verbo="ciclo",
                                     tarefa_id="t1")))
        self.assertIn("suite_fora_registro", agent_test.validate(
            call(verbo="ciclo", suite="inventada")))
        schema = json.loads(
            (Path(__file__).parent / "schema.json").read_text())
        self.assertFalse(schema["additionalProperties"])
        result = agent_test.execute(call(**{"api-key": "x"}),
                                    state_path=self.state)
        self.assertEqual(result["exit_code"], 2)
        self.assertIn("campo_proibido_apikey",
                      result["resultado"]["barrado"])

    def test_prova_completa_e_sem_assinatura_nao_verifica(self):
        result = agent_test.execute(call(), state_path=self.state)
        key = self.state.with_suffix(".json.key").read_bytes().strip()
        self.assertTrue(result["assinado"])
        for field in ("prova_hash", "assinatura", "hash"):
            self.assertEqual(len(result[field]), 64, field)
        self.assertTrue(agent_test.verify_response(result, key))
        self.assertFalse(agent_test.verify_response(
            {**result, "extra": 1}, key))
        self.assertFalse(agent_test.verify_response(
            {**result, "prova_hash": result["prova_hash"][:32]}, key))
        unsigned = agent_test.response(call(), {"tarefas": 0})
        self.assertFalse(unsigned["assinado"])
        self.assertEqual(unsigned["prova_hash"], "")
        self.assertFalse(agent_test.verify_response(unsigned, key))


class TestConcurrentWrites(unittest.TestCase):
    """Twelve real processes share one state file, on every platform."""

    WORKERS = 12

    def run_workers(self, same_key):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state = root / "state.json"
            workers = []
            for index in range(self.WORKERS):
                envelope = root / f"envelope-{index}.json"
                envelope.write_text(
                    json.dumps(
                        call(
                            id=f"call-{index}",
                            verbo="abrir",
                            tarefa_id=f"task-{index}",
                            idempotencia="shared" if same_key else f"key-{index}",
                        )
                    ),
                    encoding="utf-8",
                )
                workers.append(
                    subprocess.Popen(
                        [
                            sys.executable,
                            agent_test.__file__,
                            "--scope",
                            "escrever",
                            "--state",
                            str(state),
                            "--envelope-file",
                            str(envelope),
                        ],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                )
            outputs = [worker.communicate(timeout=60) for worker in workers]
            crashes = [err for _, err in outputs if b"Traceback" in err]
            accepted = sum(worker.returncode == 0 for worker in workers)
            loaded, _ = agent_test.load_state(state)
            stored = len(loaded["tarefas"])
            return accepted, stored, len(crashes)

    def test_distinct_keys_are_all_stored(self):
        self.assertEqual(self.run_workers(False), (self.WORKERS, self.WORKERS, 0))

    def test_shared_key_is_accepted_once(self):
        self.assertEqual(self.run_workers(True), (1, 1, 0))


if __name__ == "__main__":
    unittest.main()

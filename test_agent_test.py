import json
import tempfile
import unittest
from pathlib import Path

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
        self.assertEqual(len(result["prova_hash"]), 16)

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


if __name__ == "__main__":
    unittest.main()

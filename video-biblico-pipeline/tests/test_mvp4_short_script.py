"""Synthetic tests only; no real R4 content, network, rendering or credentials."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labs.mvp4.short_script import build_short_prompt, main, plan_short_storyboard, review_short_script
from vbp.config import Config
from vbp.script import full_text, word_count


def config(seconds=30, **overrides):
    values = {"roteiro": {"tipo_conteudo": "ficcao", "secoes_min": 1, "secoes_max": 1},
              "video": {"duracao_alvo_min": seconds / 60, "palavras_por_minuto": 140,
                        "palavras_por_cena": 55},
              "imagens": {"estilo": "ilustracao original"},
              "personagens": {"nilo": {"nomes": ["Nilo"], "descricao": "jardineiro de chapéu azul", "seed": 42}}}
    values.update(overrides)
    return Config(values)


def fixture():
    return {"titulo": "A semente viajante", "texto_thumbnail": "SEMENTE VIAJANTE", "tom": "terno",
            "gancho": "Nilo encontra uma semente rara junto ao portão do jardim. Um vento leve move as folhas, enquanto ele protege a pequena descoberta com os dedos e procura um vaso vazio.",
            "secoes": [{"titulo": "Busca", "texto": "No caminho, encontra um recipiente de barro e coloca terra macia. Com cuidado, cobre a semente e leva o vaso para perto da janela. A chuva começa lá fora.", "referencias": []}],
            "conclusao": "Na manhã seguinte, surge uma folha verde. Nilo sorri e abre a janela.",
            "descricao_youtube": "Uma história de ficção original.", "momento_pov": "", "cta_compartilhamento": ""}


class ShortScriptTests(unittest.TestCase):
    def test_prompt_reuses_existing_and_distributes_budget(self):
        ep = {"id": "SYNTH", "titulo": "A semente", "tema": "Um jardim imaginário",
              "referencias": "", "personagens": "Nilo"}
        p = build_short_prompt(ep, config())
        self.assertIn("cerca de 14 palavras", p)
        self.assertIn("cerca de 42 palavras", p)
        self.assertIn("aproximadamente 70 palavras", p)
        self.assertNotIn("abertura, 2 a 3 frases", p)
        self.assertNotIn("desfecho, 2 a 4 frases", p)
        self.assertIn("não copie o gancho na seção", p)
        self.assertIn("Não copie histórias", p)

    def test_prompt_drift_blocks(self):
        with patch("labs.mvp4.short_script.build_prompt", return_value="new schema"):
            with self.assertRaises(ValueError):
                build_short_prompt({}, config())

    def test_scope_and_tolerance(self):
        for cfg in (config(120), config(5), config(30, roteiro={"tipo_conteudo": "biblico",
                    "secoes_min": 1, "secoes_max": 1}), config(30, roteiro={"tipo_conteudo": "ficcao",
                    "secoes_min": 1, "secoes_max": 1, "tolerancia_palavras": 0.9})):
            with self.subTest(cfg=cfg), self.assertRaises(ValueError):
                review_short_script(fixture(), cfg)

    def test_valid_original_passes_without_edit(self):
        script = fixture()
        report, candidate = review_short_script(script, config())
        self.assertEqual(report["status"], "PASS", report)
        self.assertEqual(report["budget"]["allocation"], {"gancho": 14, "secoes": 42, "conclusao": 14})
        self.assertEqual(report["budget"]["min_words"], 45)
        self.assertEqual(report["budget"]["max_words"], 94)
        self.assertEqual(candidate, script)
        self.assertIsNot(candidate, script)
        self.assertEqual(report["editorial_approval"], "PENDING")

    def test_duplicate_prefix_repair_explicit_and_preserves_source(self):
        script = fixture()
        script["secoes"][0]["texto"] = script["gancho"] + " " + script["secoes"][0]["texto"]
        before = copy.deepcopy(script)
        report, _ = review_short_script(script, config())
        self.assertEqual(report["status"], "BLOCKED")
        self.assertTrue(report["exact_hook_prefix"])
        report, candidate = review_short_script(script, config(), repair_exact=True)
        self.assertEqual(report["status"], "PASS", report)
        self.assertEqual(report["source_validation"], "FAIL")
        self.assertEqual(report["candidate_validation"], "PASS")
        self.assertEqual(report["repair"], "APPLIED_TO_COPY")
        self.assertEqual(report["removed_words"], word_count(script["gancho"]))
        self.assertEqual(candidate, fixture())
        self.assertEqual(script, before)

    def test_r4_shaped_overlength_stays_blocked_after_exact_overlap(self):
        script = fixture()
        script["secoes"][0]["texto"] += (
            " Ele verifica a posição do vaso a cada passo. O cheiro da terra permanece no ar."
            " Perto do muro, outras plantas balançam levemente com a brisa da tarde."
            " Um pássaro pousa e descansa.")
        script["secoes"][0]["texto"] = script["gancho"] + " " + script["secoes"][0]["texto"]
        report, candidate = review_short_script(script, config(), repair_exact=True)
        self.assertGreater(report["source_words"], 120)
        self.assertGreater(report["candidate_words"], 94)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["candidate_failed_checks"], ["duracao_estimada"])
        self.assertEqual(report["repair"], "APPLIED_TO_COPY")
        self.assertEqual(report["removed_words"], word_count(script["gancho"]))
        self.assertEqual(word_count(full_text(candidate)), report["candidate_words"])

    def test_whole_section_copy_not_removed(self):
        script = fixture()
        script["secoes"][0]["texto"] = script["gancho"]
        report, candidate = review_short_script(script, config(), repair_exact=True)
        self.assertEqual(report["repair"], "BLOCKED_EMPTY_SECTION")
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(script, candidate)

    def test_unrelated_failure_is_not_repaired(self):
        script = fixture()
        script["descricao_youtube"] = "História sem declaração"
        script["secoes"][0]["texto"] = script["gancho"] + " " + script["secoes"][0]["texto"]
        report, candidate = review_short_script(script, config(), repair_exact=True)
        self.assertEqual(report["repair"], "BLOCKED_OTHER_VALIDATION")
        self.assertIn("ficcao_declarada", report["source_failed_checks"])
        self.assertEqual(script, candidate)
        self.assertEqual(report["status"], "BLOCKED")

    def test_other_exact_repeated_sentence_requires_review(self):
        script = fixture()
        script["conclusao"] = "A chuva começa lá fora. Nilo sorri e abre a janela."
        report, candidate = review_short_script(script, config(), repair_exact=True)
        self.assertEqual(report["candidate_validation"], "PASS", report)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["reason"], "exact_repetition_requires_review")
        self.assertEqual(candidate, script)

    def test_nonverbatim_overlap_not_deleted(self):
        script = fixture()
        script["secoes"][0]["texto"] = script["gancho"].replace("uma semente rara", "uma semente dourada") + " " + script["secoes"][0]["texto"]
        report, candidate = review_short_script(script, config(), repair_exact=True)
        self.assertFalse(report["exact_hook_prefix"])
        self.assertEqual(candidate, script)

    def test_malformed_input_blocks(self):
        for script in (None, [], {}, {"gancho": "A.", "secoes": [], "conclusao": "B."}):
            report, c = review_short_script(script, config())
            self.assertEqual(report["status"], "BLOCKED")
            self.assertIsNone(c)

    def test_storyboard_only_on_pass_and_no_network(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")):
            report, board, explanation = plan_short_storyboard(fixture(), config())
        self.assertEqual(report["storyboard"], "PLANNED_OFFLINE")
        self.assertEqual(report["editorial_approval"], "PENDING")
        self.assertGreater(len(board["cenas"]), 0)
        self.assertEqual(explanation["total_cenas"], len(board["cenas"]))
        with patch("labs.mvp4.short_script.build_storyboard", side_effect=AssertionError("gate bypass")):
            report, board, explanation = plan_short_storyboard({}, config())
        self.assertEqual(report["storyboard"], "NOT_RUN")
        self.assertIsNone(board)
        self.assertIsNone(explanation)

    def test_cli_read_only_sanitized(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "private-file.json"
            raw = json.dumps(fixture(), ensure_ascii=False).encode("utf-8")
            p.write_bytes(raw)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")):
                rc = main(["--script", str(p), "--repair-exact"])
            self.assertEqual(rc, 0)
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["storyboard"], "NOT_RUN")
            self.assertNotIn("Nilo", stdout.getvalue())
            self.assertNotIn(str(p), stdout.getvalue())
            self.assertEqual(p.read_bytes(), raw)
            self.assertEqual(list(Path(temp).iterdir()), [p])

    def test_cli_malformed_report_is_sanitized(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "private-file.json"
            p.write_text("SECRET_EXAMPLE", encoding="utf-8")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = main(["--script", str(p)])
            self.assertEqual(rc, 2)
            self.assertEqual(json.loads(stdout.getvalue())["status"], "BLOCKED")
            self.assertNotIn("SECRET_EXAMPLE", stdout.getvalue())
            self.assertNotIn(str(p), stdout.getvalue())


if __name__ == "__main__":
    unittest.main()

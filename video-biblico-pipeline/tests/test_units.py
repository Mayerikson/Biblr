import json
import sqlite3

import pytest

from vbp.bible_refs import find_refs, parse_ref
from vbp.budget import Budget, BudgetExceeded
from vbp.demo import responder
from vbp.llm import FakeProvider, LLMClient, LLMError, MAX_LLM_RESPONSE_BYTES, _post_json, extract_json
from vbp.media import build_srt
from vbp.obs import Observer, StageResult, redact
from vbp.script import spoken_text, validate_script, failed
from vbp.state import State
from vbp.storyboard import apply_llm_descriptions, build_storyboard, choose_shot


# ---------------------------------------------------------------- referências (TU-01)
@pytest.mark.parametrize("text,expected", [
    ("1 Samuel 17:45", "1 Samuel 17:45"), ("1Sm 17.4-7", "1 Samuel 17:4-7"), ("Sl 23", "Salmos 23"),
    ("Jó 1:1", "Jó 1:1"), ("Jo 3:16", "João 3:16"), ("Cântico dos Cânticos 2:1", "Cantares 2:1"),
])
def test_refs_validas(text, expected):
    ref, why = parse_ref(text)
    assert ref is not None, why
    assert str(ref) == expected


@pytest.mark.parametrize("text", ["Golias 3:1", "Judas 2", "Salmos 151", "Ex 3:14-12"])
def test_refs_invalidas(text):
    ref, why = parse_ref(text)
    assert ref is None and why


def test_find_refs_so_entre_parenteses():
    assert find_refs("Davi (1 Samuel 17:45) e (veja nota) e (Sl 23)") == ["1 Samuel 17:45", "Sl 23"]


# ---------------------------------------------------------------- roteiro (TU-02)
def _demo_script(cfg):
    from vbp.script import build_prompt
    ep = {"id": "EP1", "titulo": "Teste", "tema": "t", "referencias": "1 Samuel 17:45", "personagens": ""}
    return json.loads(responder(build_prompt(ep, cfg)))


def test_roteiro_demo_passa(cfg):
    assert failed(validate_script(_demo_script(cfg), cfg)) == []


def test_roteiro_reprova_isca(cfg):
    s = _demo_script(cfg)
    s["gancho"] = "Não pule este vídeo! " + s["gancho"]
    assert "sem_isca_ou_direcao_de_cena" in [c["check"] for c in failed(validate_script(s, cfg))]


def test_roteiro_reprova_secao_sem_referencia_e_ref_invalida(cfg):
    s = _demo_script(cfg)
    s["secoes"][0]["texto"] = "Texto sem referência alguma."
    s["secoes"][1]["texto"] += " (Golias 3:1)"
    bad = {c["check"] for c in failed(validate_script(s, cfg))}
    assert {"referencia_por_secao", "referencias_validas"} <= bad


def test_roteiro_reprova_quantidade_de_secoes(cfg):
    s = _demo_script(cfg)
    s["secoes"] = s["secoes"][:2]
    assert "quantidade_secoes" in [c["check"] for c in failed(validate_script(s, cfg))]


def test_spoken_text_remove_referencias():
    clean, refs = spoken_text("Davi falou (1 Samuel 17:45). Depois venceu (1 Samuel 17:50).")
    assert clean == "Davi falou. Depois venceu."
    assert refs == ["1 Samuel 17:45", "1 Samuel 17:50"]


# ---------------------------------------------------------------- storyboard (TU-03)
def test_regra_de_plano_e_explicacao():
    c = choose_shot("O gigante gritou contra Israel", [], False)
    assert c["shot"] == "low_angle" and c["matched"] == "gigante"


def test_restricao_de_variedade():
    c = choose_shot("O rei e o exército", ["low_angle", "low_angle"], False)
    assert c["shot"] != "low_angle"


def test_personagem_e_seed_fixos(cfg):
    script = {"titulo": "t", "texto_thumbnail": "X", "gancho": "Davi chegou ao vale (1 Samuel 17:1).",
              "secoes": [], "conclusao": ""}
    board, explain = build_storyboard(script, cfg)
    sc = board["cenas"][0]
    assert sc["personagens"][0]["id"] == "davi" and sc["seed"] == 1017
    assert "jovem pastor" in sc["prompt_imagem"]
    assert "(1 Samuel" not in sc["texto"] and sc["referencias"] == ["1 Samuel 17:1"]
    assert explain["decisoes"][0]["regra"]


def test_llm_nao_muda_plano(cfg):
    script = {"titulo": "t", "texto_thumbnail": "X", "gancho": "O gigante avançou (1 Samuel 17:4).",
              "secoes": [], "conclusao": ""}
    board, _ = build_storyboard(script, cfg)
    antes = board["cenas"][0]["plano"]
    apply_llm_descriptions(board, {"cenas": [{"id": 1, "descricao": "O gigante ocupa o primeiro plano diante do vale árido." , "plano": "wide"}]}, "estilo")
    assert board["cenas"][0]["plano"] == antes and board["cenas"][0]["descricao"] == "O gigante ocupa o primeiro plano diante do vale árido."


# ---------------------------------------------------------------- LLM (TU-04)
def test_extract_json_variantes():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('blá blá {"a": {"b": "}"}} fim') == {"a": {"b": "}"}}
    with pytest.raises(LLMError):
        extract_json("sem json")


def _client(tmp_path, providers, budget=None):
    obs = Observer(tmp_path / "runs", echo=False)
    return LLMClient(providers, State(tmp_path / "s.db"), obs, budget or Budget()), obs


def test_fallback_circuit_breaker_e_cache(tmp_path):
    calls = {"ruim": 0, "bom": 0}

    def ruim(p):
        calls["ruim"] += 1
        raise LLMError("fora do ar")

    def bom(p):
        calls["bom"] += 1
        return '{"ok": true}'

    client, obs = _client(tmp_path, [FakeProvider(ruim, "ruim"), FakeProvider(bom, "bom")])
    assert client.json("p1", temperature=0, stage="T")[0] == {"ok": True}
    assert client.json("p2", temperature=0, stage="T")[0] == {"ok": True}
    assert calls == {"ruim": 1, "bom": 2}  # provedor quebrado não é chamado de novo
    data, prov = client.json("p1", temperature=0, stage="T")
    assert prov["cache"] is True and calls["bom"] == 2
    assert obs.metrics["fallbacks"] == 1 and obs.metrics["llm_cache_hits"] == 1


def test_orcamento_bloqueia_antes_da_chamada(tmp_path):
    chamado = []
    client, _ = _client(tmp_path, [FakeProvider(lambda p: chamado.append(p) or "{}")], Budget(max_llm_calls=0))
    with pytest.raises(BudgetExceeded):
        client.json("x", temperature=0, stage="T")
    assert chamado == []


# ---------------------------------------------------------------- estado e observabilidade (TU-05)
def test_eventos_append_only_e_idempotencia(tmp_path):
    st = State(tmp_path / "s.db")
    assert st.add_episode("E1", "t", "t", "Sl 23") is True
    assert st.add_episode("E1", "outro", "t", "Sl 23") is False
    st.append_event({"ts": "x", "event": "e"})
    with st.conn() as c, pytest.raises(sqlite3.IntegrityError):
        c.execute("UPDATE events SET event='hack'")
    with st.conn() as c, pytest.raises(sqlite3.IntegrityError):
        c.execute("DELETE FROM events")


def test_redact_remove_segredos():
    out = redact({"api_key": "abc", "msg": "chave AIzaSyD4f8s7d6f5g4h3j2k1l0qwertyui no texto", "ok": "x"})
    assert out["api_key"] == "***" and "AIza" not in out["msg"] and out["ok"] == "x"


def test_span_registra_status_e_resumo(tmp_path):
    obs = Observer(tmp_path, echo=False)
    with obs.span("A", "E1"):
        pass
    with obs.span("B", "E1"):
        raise StageResult("BLOCKED", "gate")
    with obs.span("C", "E1"):
        raise ValueError("token sk-abcdefghijklmnopqrstuvwxyz123456 vazou")
    s = obs.summary()
    assert [x["status"] for x in s["stages"]] == ["PASS", "BLOCKED", "FAIL"]
    assert s["status"] == "FAIL" and "sk-abc" not in json.dumps(s)
    lines = (obs.dir / "events.jsonl").read_text().splitlines()
    assert all(json.loads(line)["run_id"] == obs.run_id for line in lines)


def test_span_registra_cancelamento_por_ctrl_c_e_resumo(tmp_path):
    obs = Observer(tmp_path, echo=False)
    with obs.span("LLM", "E1"):
        raise KeyboardInterrupt()
    summary = obs.summary()
    assert summary["stages"][0]["status"] == "CANCELLED"
    assert summary["status"] == "CANCELLED"
    events = [json.loads(line) for line in (obs.dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert events[-1]["event"] == "stage_end"
    assert events[-1]["status"] == "CANCELLED"


def test_srt_formato():
    srt = build_srt([("um dois tres", 1.5), ("quatro", 0.5)], max_words=2)
    assert srt.startswith("1\n00:00:00,000 --> 00:00:01,000\num dois")
    assert "00:00:01,500 --> 00:00:02,000\nquatro" in srt


def test_budget_rejects_invalid_limits_and_costs():
    with pytest.raises(ValueError, match="max_seconds"):
        Budget(max_seconds=0)
    with pytest.raises(ValueError, match="max_scenes"):
        Budget(max_scenes=0)
    with pytest.raises(ValueError, match="max_cost_brl"):
        Budget(max_cost_brl=float("nan"))
    budget = Budget()
    with pytest.raises(ValueError, match="custo"):
        budget.add_cost(float("inf"))
    with pytest.raises(ValueError, match="tokens_est"):
        budget.reserve_llm(-1)


def test_budget_accepts_zero_cost_and_zero_llm_calls():
    budget = Budget(max_llm_calls=0, max_tokens_est=0, max_cost_brl=0)
    with pytest.raises(BudgetExceeded):
        budget.reserve_llm(1)
    assert budget.report()["used"]["llm_calls"] == 0


def test_llm_provider_response_size_is_bounded(monkeypatch):
    class OversizedResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, size=-1):
            return b"x" * size

    monkeypatch.setattr("vbp.llm.urllib.request.urlopen", lambda *args, **kwargs: OversizedResponse())
    with pytest.raises(LLMError, match="excedeu"):
        _post_json("https://provider.invalid", {}, {})


def test_budget_reserva_custo_antes_da_chamada():
    budget = Budget(max_llm_calls=3, max_tokens_est=10000, max_cost_brl=0.01)
    budget.reserve_llm(100, 0.006)
    with pytest.raises(BudgetExceeded, match="custo estimado"):
        budget.reserve_llm(100, 0.005)
    report = budget.report()["used"]
    assert report["llm_calls"] == 1
    assert report["cost_brl"] == pytest.approx(0.006)


def test_budget_add_cost_nao_mutaciona_ao_ultrapassar():
    budget = Budget(max_cost_brl=0.01)
    budget.add_cost(0.006)
    with pytest.raises(BudgetExceeded):
        budget.add_cost(0.005)
    assert budget.report()["used"]["cost_brl"] == pytest.approx(0.006)


def test_openai_compat_timeout_configuravel():
    from vbp.llm import OpenAICompat
    provider = OpenAICompat("local", "http://localhost:11434/v1", "qwen", timeout=37)
    assert provider.timeout == 37
    with pytest.raises(ValueError, match="timeout"):
        OpenAICompat("local", "http://localhost:11434/v1", "qwen", timeout=0)


def test_llm_bloqueia_custo_estimado_antes_do_provedor(tmp_path):
    calls = []
    provider = FakeProvider(lambda prompt: calls.append(prompt) or '{"ok":true}')
    provider.cost_per_1k = 100.0
    budget = Budget(max_llm_calls=5, max_tokens_est=10000, max_cost_brl=0.001)
    client, _ = _client(tmp_path, [provider], budget)
    with pytest.raises(BudgetExceeded, match="custo estimado"):
        client.json("prompt curto", temperature=0, stage="TEST_COST")
    assert calls == []
    assert budget.report()["used"]["llm_calls"] == 0


def test_json_invalido_faz_retry_no_mesmo_provedor_sem_abrir_circuit_breaker(tmp_path):
    respostas = iter(["isto não é JSON", '{"ok": true}'])
    chamadas = []

    def responder(prompt):
        chamadas.append(prompt)
        return next(respostas)

    client, obs = _client(
        tmp_path, [FakeProvider(responder, "ollama")],
        Budget(max_llm_calls=5, max_retries_per_stage=1),
    )
    data, provenance = client.json("retorne JSON", temperature=0, stage="TEST_RETRY")
    assert data == {"ok": True}
    assert provenance["attempts"] == 2
    assert len(chamadas) == 2
    assert "CORREÇÃO DE FORMATO" in chamadas[1]
    assert "ollama" not in client.broken
    assert client.budget.report()["used"]["llm_calls"] == 2
    assert obs.metrics["llm_invalid_json"] == 1


def test_json_invalido_esgota_retry_e_faz_fallback_sem_quebrar_provedor(tmp_path):
    chamadas = {"ruim": 0, "bom": 0}

    def ruim(prompt):
        chamadas["ruim"] += 1
        return "resposta sem estrutura"

    def bom(prompt):
        chamadas["bom"] += 1
        return '{"fallback": true}'

    client, obs = _client(
        tmp_path, [FakeProvider(ruim, "ruim"), FakeProvider(bom, "bom")],
        Budget(max_llm_calls=8, max_retries_per_stage=1),
    )
    data, provenance = client.json("retorne JSON", temperature=0, stage="TEST_FALLBACK")
    assert data == {"fallback": True}
    assert provenance["provider"] == "bom"
    assert chamadas == {"ruim": 2, "bom": 1}
    assert "ruim" not in client.broken
    assert obs.metrics["fallbacks"] == 1

def test_retries_isolados_por_episodio(tmp_path):
    calls = []
    provider = FakeProvider(
        lambda p: calls.append(p) or "JSON invalido",
        "provider"
    )
    client, _ = _client(
        tmp_path, [provider],
        Budget(max_llm_calls=10, max_retries_per_stage=1)
    )

    for episode in ("EP1", "EP2"):
        with pytest.raises(LLMError):
            client.json(
                "prompt", temperature=0,
                stage="ROTEIRO", episode=episode,
                use_cache=False
            )

    assert len(calls) == 4


def test_retries_isolados_por_etapa(tmp_path):
    calls = []
    provider = FakeProvider(
        lambda p: calls.append(p) or "JSON invalido",
        "provider"
    )
    client, _ = _client(
        tmp_path, [provider],
        Budget(max_llm_calls=10, max_retries_per_stage=1)
    )

    for stage in ("ROTEIRO", "STORYBOARD"):
        with pytest.raises(LLMError):
            client.json(
                "prompt", temperature=0,
                stage=stage, episode="EP1",
                use_cache=False
            )

    assert len(calls) == 4


def test_retries_isolados_por_execucao(tmp_path):
    calls = []
    provider = FakeProvider(
        lambda p: calls.append(p) or "JSON invalido",
        "provider"
    )
    client, _ = _client(
        tmp_path, [provider],
        Budget(max_llm_calls=10, max_retries_per_stage=1)
    )

    for run_id in ("run-1", "run-2"):
        client.obs.run_id = run_id
        with pytest.raises(LLMError):
            client.json(
                "prompt", temperature=0,
                stage="ROTEIRO", episode="EP1",
                use_cache=False
            )

    assert len(calls) == 4

def test_llm_reset_run_limpa_contadores_de_retry(tmp_path):
    client, _ = _client(
        tmp_path,
        [FakeProvider(lambda prompt: '{"ok": true}', 'fake')],
    )
    client._stage_retries[("run-1", "EP001", "ROTEIRO")] = 1
    client.reset_run()
    assert client._stage_retries == {}

def test_retry_segmentado_compartilha_limite_do_roteiro(tmp_path):
    respostas = iter([
        "JSON inválido",
        '{"ok": true}',
        "JSON inválido",
    ])
    chamadas = []

    def responder(prompt):
        chamadas.append(prompt)
        return next(respostas)

    client, obs = _client(
        tmp_path,
        [FakeProvider(responder, "fake")],
        Budget(max_llm_calls=8, max_retries_per_stage=1),
    )

    data, _ = client.json(
        "plano", temperature=0, stage="ROTEIRO_PLANO",
        episode="EP001"
    )
    assert data == {"ok": True}

    with pytest.raises(LLMError):
        client.json(
            "seção 1", temperature=0, stage="ROTEIRO_SECAO_1",
            episode="EP001"
        )

    assert len(chamadas) == 3
    assert "CORREÇÃO DE FORMATO" in chamadas[1]
    assert "CORREÇÃO DE FORMATO" not in chamadas[2]
    assert obs.metrics["retries"] == 1

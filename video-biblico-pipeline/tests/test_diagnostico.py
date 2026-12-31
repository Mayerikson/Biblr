"""MVP13, tarefa 3: diagnóstico contra a mediana do canal. Todos os números e vídeos são inventados."""
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from vbp import ficha, resultados
from vbp.resultados import Recusa

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("publicar_diagnostico", ROOT / "scripts/publicar.py")
publicar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publicar)
NORMAL = {"views": 1000, "engajadas": 600, "impressoes": 5000, "ctr_pct": 5.0, "retencao_pct": 50.0, "ficaram_pct": 70.0}


def video(canal, number, janela="7d", ficha_=None, fonte=resultados.FONTE, **values):
    """Uma pasta já lida, com números inventados."""
    folder, values, code = canal / f"video-{number}", NORMAL | values, f"INVENTADO{number:02d}"
    folder.mkdir(parents=True)
    record = {"schema": ficha.SCHEMA, "titulo": f"Inventado {number}", "canal": "Canal Inventado", "endereco": f"https://youtu.be/{code}",
              "formato": "horizontal", "duracao_s": 60, "video_sha256": code,
              "resultados": {w: dict.fromkeys(ficha.MEDIDAS) for w in ficha.LEITURAS}} | (ficha_ or {})
    record["resultados"][janela] |= {k: v for k, v in values.items() if k in ficha.MEDIDAS}
    reading = {k: values[k] for k in ("views", "engajadas", "impressoes")} | {
        "periodo": {"de": "2026-12-08", "ate": "2026-12-14", "publicado_em": "2026-12-08"}, "origem": {"fonte": fonte}}
    ficha.salvar(folder / ficha.NOME, record)
    ficha.salvar(folder / resultados.NOME, {"schema": resultados.SCHEMA, "video_id": code, "video_sha256": code,
                                            "formato": resultados.formato(record), "leituras": dict.fromkeys(ficha.LEITURAS) | {janela: reading}, "anteriores": []})
    return folder


def canal(tmp_path, others=4, ficha_=None, **values):
    """O vídeo em teste, com `others` vídeos normais ao lado."""
    for n in range(2, others + 2):
        video(tmp_path, n, ficha_=ficha_)
    return video(tmp_path, 1, ficha_=ficha_, **values)


SHORT = {"formato": "vertical", "duracao_s": 40}


@pytest.mark.parametrize("others", [0, 1, 3])
def test_menos_de_cinco_videos_e_cedo_mesmo_com_numero_pessimo(tmp_path, others):
    out = resultados.diagnosticar(canal(tmp_path, others, ctr_pct=0.1, retencao_pct=1), tmp_path, "7d")
    assert out["situacao"] == "CEDO" and out["videos"] == others + 1 and out["problema"] is None and out["medidas"] == []


@pytest.mark.parametrize("values, problem", [
    ({"impressoes": 1000}, "tema"), ({"ctr_pct": 2}, "capa"), ({"retencao_pct": 20}, "abertura ou ritmo"),
    ({"impressoes": 500, "ctr_pct": 3}, "capa"),                    # alcance baixo pode ser consequência da capa
    ({"ctr_pct": 3.5, "retencao_pct": 10}, "abertura ou ritmo"),    # a maior queda vence
])
def test_problema_do_video_longo(tmp_path, values, problem):
    out = resultados.diagnosticar(canal(tmp_path, **values), tmp_path, "7d")
    assert (out["situacao"], out["problema"], out["proximo"]) == ("PROBLEMA", problem, resultados.TESTES[problem])


@pytest.mark.parametrize("values, problem", [
    ({"engajadas": 100}, "tema"), ({"ficaram_pct": 40}, "abertura"), ({"retencao_pct": 20}, "ritmo"), ({"impressoes": 1, "ctr_pct": 0.1}, None)])
def test_short_nao_usa_impressoes_nem_ctr(tmp_path, values, problem):
    out = resultados.diagnosticar(canal(tmp_path, ficha_=SHORT, **values), tmp_path, "7d")
    assert out["problema"] == problem and {m["medida"] for m in out["medidas"]} == {"engajadas", "ficaram_pct", "retencao_pct"}


def test_normal_e_acima(tmp_path):
    assert resultados.diagnosticar(canal(tmp_path / "a", ctr_pct=4.1, retencao_pct=59), tmp_path / "a", "7d")["situacao"] == "NORMAL"
    out = resultados.diagnosticar(canal(tmp_path / "b", ctr_pct=9, retencao_pct=80, impressoes=9000), tmp_path / "b", "7d")
    assert out["situacao"] == "ACIMA" and "continuação" in out["proximo"]


def test_ctr_menor_com_alcance_maior_nao_culpa_a_capa(tmp_path):
    out = resultados.diagnosticar(canal(tmp_path, impressoes=20000, ctr_pct=2), tmp_path, "7d")
    assert out["problema"] is None and any("bem mais gente" in a for a in out["avisos"])


def test_pouca_gente_nao_julga_ctr_nem_retencao(tmp_path):
    out = resultados.diagnosticar(canal(tmp_path, views=20, impressoes=90, ctr_pct=0.5, retencao_pct=5), tmp_path, "7d")
    assert out["problema"] == "tema" and [m["situacao"] for m in out["medidas"]] == ["ABAIXO", "POUCO_PUBLICO", "POUCO_PUBLICO"]


def test_numero_ausente_nunca_vira_zero_nem_problema(tmp_path):
    out = resultados.diagnosticar(canal(tmp_path, impressoes=None, ctr_pct=None, retencao_pct=None), tmp_path, "7d")
    assert out["situacao"] == "SEM_DADO" and out["problema"] is None and all(m["valor"] is None for m in out["medidas"])


def test_mediana_exige_quatro_outros_com_o_numero(tmp_path):
    folder = canal(tmp_path, 3, ctr_pct=1)
    video(tmp_path, 9, ctr_pct=None)
    out = resultados.diagnosticar(folder, tmp_path, "7d")
    ctr = next(m for m in out["medidas"] if m["medida"] == "ctr_pct")
    assert out["videos"] == 5 and ctr["mediana"] is None and ctr["situacao"] == "SEM_DADO" and out["problema"] is None


def test_so_conta_mesmo_canal_formato_janela_e_fonte(tmp_path):
    folder = canal(tmp_path, 3)
    video(tmp_path, 5, ficha_={"canal": "Outro"})
    video(tmp_path, 6, ficha_=SHORT)
    video(tmp_path, 7, janela="28d")
    video(tmp_path, 8, fonte="YouTube Analytics API")
    video(tmp_path / "copia", 2)
    (tmp_path / "ruim").mkdir()
    (tmp_path / "ruim" / ficha.NOME).write_text("{", encoding="utf-8")
    out = resultados.diagnosticar(folder, tmp_path, "7d")
    assert out["videos"] == 4 and out["situacao"] == "CEDO"
    assert any(a.startswith("2 vídeo(s)") for a in out["avisos"]) and any(a.startswith("1 pasta(s)") for a in out["avisos"])


def test_mediana_nao_e_puxada_por_um_sucesso(tmp_path):
    folder = canal(tmp_path, 4)
    video(tmp_path, 9, impressoes=9_000_000)
    assert resultados.diagnosticar(folder, tmp_path, "7d")["situacao"] == "NORMAL"


def test_duracao_muito_diferente_avisa(tmp_path):
    folder = canal(tmp_path)
    record = json.loads((folder / ficha.NOME).read_text(encoding="utf-8"))
    ficha.salvar(folder / ficha.NOME, record | {"duracao_s": 600})
    assert any("duração" in a for a in resultados.diagnosticar(folder, tmp_path, "7d")["avisos"])


@pytest.mark.parametrize("change, window, expected", [
    ({}, "28d", "leitura de 28 dias"), ({}, "24h", "7d e 28d"), ({"canal": None}, "7d", "não diz o canal"), ({"formato": None}, "7d", "Short ou longo")])
def test_falta_o_basico_recusa(tmp_path, change, window, expected):
    with pytest.raises(Recusa, match=expected):
        resultados.diagnosticar(canal(tmp_path, ficha_=change), tmp_path, window)


def test_nenhum_teste_sugere_ab_do_studio():
    """O teste A/B do YouTube não existe para vídeo infantil nem para Short."""
    assert not any("A/B" in t or "Testar e comparar" in t for t in resultados.TESTES.values())
    assert {c for s in resultados.SINAIS.values() for c in s.values()} == set(resultados.TESTES) == set(publicar.CAUSA)


def test_pagina_e_tela(tmp_path, capsys):
    folder = canal(tmp_path, ctr_pct=2, ficha_={"titulo": "<script>x</script>"})
    assert publicar.main(["diagnostico", str(folder), str(tmp_path), "--janela", "7d"]) == 0
    page, printed = (folder / resultados.DIAGNOSTICO).read_text(encoding="utf-8"), capsys.readouterr().out
    assert "Provável problema: capa ou título" in page and '<td class="abaixo">abaixo</td>' in page and "<script" not in page
    assert "PRONTO" in printed and "capa" not in printed and "5.000" in page and "5000" not in printed


def test_pagina_de_cedo_nao_mostra_comparacao(tmp_path, capsys):
    folder = canal(tmp_path, 1)
    publicar.main(["diagnostico", str(folder), str(tmp_path), "--janela", "7d"])
    page = (folder / resultados.DIAGNOSTICO).read_text(encoding="utf-8")
    assert "Ainda é cedo" in page and "2 de 5 vídeos" in page and "<table" not in page and "CEDO, 2 de 5" in capsys.readouterr().out


def test_pasta_publica_recusa(tmp_path, capsys):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    folder = canal(tmp_path)
    assert publicar.main(["diagnostico", str(folder), str(tmp_path), "--janela", "7d"]) == 1
    assert "público" in capsys.readouterr().out and not (folder / resultados.DIAGNOSTICO).exists()

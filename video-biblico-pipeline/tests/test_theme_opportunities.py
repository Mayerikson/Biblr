import importlib.util
import json
import shutil
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("theme_opportunities", ROOT / "scripts" / "theme_opportunities.py")
op = importlib.util.module_from_spec(spec)
spec.loader.exec_module(op)
BASE = ["--mercado", "br-youtube-horizontal", "--data", "2026-12-25"]


@pytest.fixture
def results():
    return op.evaluate(*op.load("br-youtube-horizontal", "2026-12-25"))


def yt(tmp_path, until="2999-01-01"):
    """Dados sintéticos: nenhum dado real do YouTube entra no repositório."""
    path = tmp_path / "youtube.json"
    path.write_text(json.dumps({
        "fonte": "YouTube Data API v3", "coletado_em": "2026-12-25T00:00:00+00:00", "apagar_ou_renovar_ate": until,
        "listas": [{"tema": "paulo", "lista": "relevancia", "videos": ["b", "a"]}],
        "videos": {k: {"snippet": {"title": f"Vídeo | {k}", "channelTitle": "Canal", "publishedAt": "2026-01-02T00:00:00Z"},
                       "statistics": {"viewCount": n}} for k, n in (("a", "987654"), ("b", "3"))}}), encoding="utf-8")
    return path


def test_mesma_decisao_nos_dois_modos(results, capsys):
    for text, expected in (("Paulo", "testar"), ("paciência de jó", "não produzir"), ("Neemias", "não sei"), ("Apocalipse", "não sei")):
        assert op.find(results, text)["decisao"] == expected
        assert op.main(["avaliar", *BASE, "--tema", text]) == 0
        assert f"**Decisão: {expected}**" in capsys.readouterr().out


def test_sem_demanda_nao_ha_nota_nem_produzir(results):
    assert all(r["nota"]["opportunity_score"] is None and r["decisao"] != "produzir" for r in results)
    assert all("demand" in r["nota"]["required_dimensions_missing"] for r in results)
    assert set().union(*(r["nota"]["dimensions"] for r in results)) == {"attention"}


def test_alta_de_um_mes_nao_conta_e_falta_nao_vira_zero():
    theme = {"wikipedia": {"mediana_diaria_por_mes": {"2026-10": 20, "2026-11": 500}}}
    assert op.steady_views(theme, ["2026-10", "2026-11"]) == 20
    assert op.steady_views({"wikipedia": None}, ["2026-10"]) is None
    assert op.steady_views(theme, ["2026-09", "2026-10"]) is None
    base = {"sazonal": "", "atlas": "boa"}
    assert op.decide(base, None, 10)[1] == "não sei"
    assert op.decide({**base, "sazonal": "Natal"}, 999, 10)[1] == "não produzir agora"


def test_tema_desconhecido_nao_e_adivinhado(capsys):
    assert op.main(["avaliar", *BASE, "--tema", "Tema inexistente"]) == 0
    assert "Falta de dado não é falta de interesse" in capsys.readouterr().out
    assert op.main(["avaliar", *BASE]) == 2 and op.main(["recomendar", *BASE, "--tema", "Jó"]) == 2


def test_youtube_fica_separado_na_ordem_original_e_vence(tmp_path, capsys):
    path = yt(tmp_path)
    op.main(["avaliar", *BASE, "--tema", "Paulo"])
    plain = capsys.readouterr().out
    assert op.main(["avaliar", *BASE, "--tema", "Paulo", "--youtube", str(path)]) == 0
    shown = capsys.readouterr().out
    assert shown.startswith(plain.rstrip("\n")) and "987654" in shown.split("Quadro separado")[1]
    assert shown.index("watch?v=b") < shown.index("watch?v=a")
    assert [p.name for p in tmp_path.iterdir()] == ["youtube.json"]
    assert op.main(["avaliar", *BASE, "--tema", "Paulo", "--youtube", str(path), "--json"]) == 2
    with pytest.raises(ValueError, match="vencidos"):
        op.youtube_table(yt(tmp_path, "2027-01-19"), "paulo", date(2027, 1, 20))


def test_outro_mercado_usa_so_outros_dados(tmp_path):
    folder = tmp_path / "mx-teste" / "2026-12-25"
    shutil.copytree(op.DATA / "br-youtube-horizontal" / "2026-12-25", folder)
    for name in ("sinais.json", "leitura.toml"):
        (folder / name).write_text((folder / name).read_text(encoding="utf-8").replace("br-youtube-horizontal", "mx-teste"), encoding="utf-8")
    assert op.evaluate(*op.load("mx-teste", "2026-12-25", tmp_path))
    with pytest.raises(ValueError):
        op.load("../x", "2026-12-25", tmp_path)

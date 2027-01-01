"""O motor usa as filmagens já escolhidas a olho e avisa quando uma busca falha pela metade."""
import copy
import json
import shutil
import urllib.error

import pytest

from scripts import mvp7_motor as cli
from test_mvp7_motor import camera
from vbp.motor import cenas, lista, previa, provas, troca

PLANO = json.loads((cli.ROOT / "docs/mvp7/provas/coruja.json").read_text(encoding="utf-8"))
LISTA = {f["pagina"]: f for f in json.loads((cli.ROOT / PLANO["lista"]).read_text(encoding="utf-8"))["filmagens"]}


def resposta(tmp_path, **change):
    """O que reabrir() devolve, com um vídeo local no lugar do endereço."""
    source = tmp_path / "origem.mp4"
    if not source.is_file():
        camera(source, 0, 240)
    rows = [{"id": f"pixabay:{n}" if "pixabay" in p["filmagem"] else f"commons:{n}", "titulo": "owl", "descricao": "", "autor": LISTA[p["filmagem"]]["autor"], "licenca": LISTA[p["filmagem"]]["licenca"],
             "pagina": p["filmagem"], "arquivo": str(source)} for n, p in enumerate(PLANO["trechos"])]
    rows[0] |= change
    return lambda pages: (rows, {"pixabay": {"faltou": {}, "fora": {}}})


def test_plano_da_coruja_passa_e_cada_regra_reprova():
    assert lista.conferir(PLANO, LISTA) == []
    def errado(change):
        plan = copy.deepcopy(PLANO)
        change(plan)
        return " ".join(lista.conferir(plan, LISTA))
    assert "sem repetir" in errado(lambda p: p["trechos"][1].update(filmagem=p["trechos"][0]["filmagem"]))
    assert "fora da lista" in errado(lambda p: p["trechos"][1].update(filmagem="https://x"))
    assert "trecho bom acaba" in errado(lambda p: p["trechos"][1].update(inicio=99))
    assert "fato sem fonte lida" in errado(lambda p: p["fatos"][0].update(lido_em=""))
    assert "não existe" in errado(lambda p: p["trechos"][0].update(fatos=[99]))


def test_licenca_trocada_autor_vazio_ou_fonte_fora_do_ar_param_tudo(tmp_path):
    assert [r["situacao"] for r in lista.abrir(PLANO, LISTA, resposta(tmp_path))].count("LICENSED") > 5
    with pytest.raises(ValueError, match="licença mudou"):
        lista.abrir(PLANO, LISTA, resposta(tmp_path, licenca="CC BY-SA 4.0"))
    with pytest.raises(ValueError, match="sem autor"):
        lista.abrir(PLANO, LISTA, resposta(tmp_path, autor=""))
    with pytest.raises(ValueError, match="não abriram: https://p: HTTP 503"):
        lista.abrir(PLANO, LISTA, lambda pages: ([], {"pixabay": {"faltou": {"https://p": "HTTP 503"}, "fora": {}}}))


@pytest.mark.parametrize("name,expected", [("Pixabay Content License", "LICENSED"), ("CC BY 2.0", "CC_BY"), ("CC0", "CC0"), ("Public domain", "PUBLIC_DOMAIN"),
                                           ("Domínio público 1.0", "PUBLIC_DOMAIN"), ("CC BY-NC 2.0", None), ("CC BY-SA 4.0", None), ("Coverr License", None), ("", None)])
def test_licencas_da_lista(name, expected):
    assert cenas.direitos(name) == expected


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="precisa do FFmpeg")
def test_folha_da_lista_sem_ia_para_e_aceita_aprovacao(tmp_path, monkeypatch):
    monkeypatch.setattr(cenas, "ask", lambda *a, **k: pytest.fail("a lista não pergunta nada à IA"))
    monkeypatch.setattr(cenas, "W", 640)   # tela pequena: são 15 arquivos, e em tamanho cheio o teste levava 4 minutos
    monkeypatch.setattr(cenas, "H", 360)
    plan = copy.deepcopy(PLANO)
    for part in plan["trechos"]:
        part["inicio"] = 1.0
    review = lista.fazer(plan, tmp_path, resposta(tmp_path))
    assert review["faltam"] == [] and review["parado"] == 0 and review["aprovado"]
    scene = provas.ler(tmp_path / "cenas/trecho-00.json")
    assert scene["usado"][0] == 1.0 and "Claude" in scene["olhadas"][0]["por"] and (tmp_path / "storyboard.png").stat().st_size > 5_000
    assert "via Pixabay" in cli.credits([scene])[0]
    previa.aprovar(tmp_path, "Mayerikson", provas.exigir(tmp_path))
    previa.exigir(tmp_path)


def video(derivatives):
    return {"title": "File:Owl.webm", "videoinfo": [{"width": 1280, "height": 720, "duration": 9, "url": "https://x/original.webm", "descriptionurl": "https://c",
            "extmetadata": {"LicenseShortName": {"value": "CC0"}}, "derivatives": derivatives}]}


def test_original_de_1280x720_entra():
    row = cenas.commons_rows([video([{"height": 480, "type": "video/webm", "src": "https://x/480.webm"}])], "video")[0]
    assert row["arquivo"] == "https://x/original.webm" and row["leve"] == "https://x/480.webm"


def test_falha_pela_metade_e_avisada_e_a_troca_nao_apaga_o_aviso(tmp_path, monkeypatch):
    monkeypatch.setattr(cenas, "falhas", [])
    def pages(search, prop, limit):
        if "attribution" in search:
            raise cenas.Busy("cirrussearch-too-busy-error")
        return [video([])]
    monkeypatch.setattr(cenas, "commons_pages", pages)
    assert len(cenas.commons("owl", "video")) == 1 and "attribution" in cenas.falhas[0]
    def fora(query, kind):
        raise urllib.error.HTTPError("https://x?key=segredo", 429, "", {}, None)
    fora.__name__ = "nasa"
    for name in ("inaturalist", "openverse"):
        monkeypatch.setattr(cenas, name, type(fora)(fora.__code__, fora.__globals__, name))
    monkeypatch.setattr(cenas, "nasa", fora)
    monkeypatch.setattr(cenas, "frame", lambda *a: False)
    assert cenas.gather({"trechos": [{"buscas": ["owl"]}]}, tmp_path, kinds=("video",)) == []
    told = " | ".join(cenas.falhas)
    assert "HTTP 429" in told and "1 de 1 candidatas sem miniatura" in told and "segredo" not in told
    assert 'startswith(("O gancho mudou", "BUSCA INCOMPLETA"))' in (cli.ROOT / "vbp/motor/troca.py").read_text(encoding="utf-8") and troca


def test_clipe_solto_nunca_vira_anexo_publico_e_a_chave_fica_num_passo_so():
    flow = (cli.ROOT.parent / ".github/workflows/motor-mvp7.yml").read_text(encoding="utf-8")
    job = flow[flow.index("  lista:\n"):flow.index("  trocar:\n")]
    assert job.index("pasta/cenas/*.mp4") < job.index("upload-artifact") and flow.count("secrets.PIXABAY_API_KEY") == 1
    assert not any(f"mvp7_motor.py {x}" in job for x in ("voz", "montar", "aprovar"))
    gate = flow[flow.index("  aprovacao:\n"):flow.index("  voz:\n")]
    assert gate.index("rm -f pasta/cenas/*.mp4") < gate.index("upload-artifact")

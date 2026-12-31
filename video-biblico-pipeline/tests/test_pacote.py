"""MVP12, tarefa 1: três capas diferentes, com prova na narração e licença da cena."""

import json
import subprocess
import zipfile

import pytest
from PIL import Image, ImageDraw

from vbp import pacote, thumbnail

SRT = "1\n00:00:00,250 --> 00:00:01,000\nO gato cai\n\n2\n00:00:01,300 --> 00:00:02,000\ne gira no ar\n"
FALA = "O gato cai e gira no ar"
IDEIAS = [
    {"tipo": "acao", "texto": "Cai de cara?", "prova": "O gato cai", "quadro": 1.1, "trecho": 0},
    {"tipo": "foco", "texto": "Olha aqui", "prova": "gira no ar", "quadro": 1.1, "trecho": 0, "alvo": [.3, .2]},
    {"tipo": "explicacao", "texto": "Gira no ar", "prova": "gira no ar", "quadro": 1.1, "trecho": 0},
]


def recorte(image):
    cut = Image.new("RGBA", (400, 240))
    ImageDraw.Draw(cut).ellipse((0, 0, 399, 239), fill=(220, 140, 60, 255))
    return cut


@pytest.fixture
def pasta(tmp_path):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=3",
                    str(tmp_path / "video.mp4")], check=True)
    (tmp_path / "legendas.srt").write_text(SRT, encoding="utf-8")
    dossier = {"roteiro": {"trechos": [{"fala": FALA}]},
               "cenas": [{"trecho": 0, "arquivo": "trecho-00.png", "origem": "gerada", "licenca": "Apache-2.0"}]}
    (tmp_path / "dossie.json").write_text(json.dumps(dossier), encoding="utf-8")
    return tmp_path


def test_clean_frames_follow_the_engine_caption_rule():
    clean = pacote.instantes_limpos(SRT, 30, 3)
    assert 1.0 in clean and 1.233 in clean and 0.2 in clean      # vãos, já com os 0,04 s do motor
    assert not any(.21 <= t < .96 or 1.26 <= t < 1.96 for t in clean)
    assert max(clean) < 2.45                                     # o fim escurece


def test_three_covers_both_formats_and_measured(pasta, tmp_path):
    out = tmp_path / "saida"
    data = pacote.capas(pasta, IDEIAS, out, recorte)
    assert [c["tipo"] for c in data["capas"]] == list(pacote.TIPOS)
    marks = []
    for n in (1, 2, 3):
        flat, tall = Image.open(out / f"capa-{n}.jpg"), Image.open(out / f"capa-{n}-vertical.jpg")
        assert flat.size == (1280, 720) and tall.size == (1080, 1920)
        assert (out / f"capa-{n}.jpg").stat().st_size < 2_000_000
        marks.append(thumbnail.fingerprint(flat))
    assert not any(thumbnail.similar(a, b) for i, a in enumerate(marks) for b in marks[i + 1:])
    assert all(c["credito"]["licenca"] == "Apache-2.0" for c in data["capas"])
    assert data["capa_escolhida"] is None and data["ctr"] == "NOT_ASSESSED"
    assert (out / "folha-celular.png").is_file()


@pytest.mark.parametrize("change, message", [
    ({"prova": "ele voa até a lua"}, "não é um trecho da narração"),
    ({"prova": ""}, "não é um trecho da narração"),
    ({"texto": "um texto longo demais para a capa"}, "palavras"),
    ({"texto": "Olha aqui"}, "mesmo texto"),
    ({"tipo": "foco"}, "uma de cada tipo"),
    ({"quadro": .5}, "legenda gravada"),
])
def test_bad_idea_is_blocked_with_the_reason(pasta, tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        pacote.capas(pasta, [{**IDEIAS[0], **change}, *IDEIAS[1:]], tmp_path / "saida", recorte)


def test_scene_without_license_is_blocked(pasta, tmp_path):
    data = json.loads((pasta / "dossie.json").read_text(encoding="utf-8"))
    data["cenas"][0]["licenca"] = ""
    (pasta / "dossie.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="sem licença"):
        pacote.capas(pasta, IDEIAS, tmp_path / "saida", recorte)


def test_reads_the_studio_folder(tmp_path):
    Image.new("RGB", (64, 36), (10, 90, 30)).save(tmp_path / "cena_007.png")
    with zipfile.ZipFile(tmp_path / "quadros.zip", "w") as pack:
        pack.write(tmp_path / "cena_007.png", "cena_007.png")
    (tmp_path / "roteiro.md").write_text(FALA, encoding="utf-8")
    (tmp_path / "relatorio.json").write_text(json.dumps({"procedencia": {"arquivos": [
        {"arquivo": "imagens/cena_007.png", "licenca": "Apache-2.0"}]}}), encoding="utf-8")
    image, credit = pacote.Pasta(tmp_path).cena({"quadro": 7})
    assert image.size == (64, 36) and credit["licenca"] == "Apache-2.0"


def test_text_never_goes_under_the_duration_badge_or_out_of_the_cover():
    cut = recorte(None)
    scene = Image.new("RGB", (1920, 1080), (120, 140, 90))
    for text in ("Já", "Extraordinário", "Não pode cair de cara"):
        for size in (thumbnail.HORIZONTAL, thumbnail.VERTICAL):
            for _, facts in (thumbnail.cover_action(scene, cut, text, size),
                             thumbnail.cover_focus(scene, (.3, .8), text, size), thumbnail.cover_steps(cut, text, size)):
                left, top, right, bottom = facts["caixa"]
                assert 0 <= left and 0 <= top and right <= size[0] and bottom <= size[1]
                assert size[1] > size[0] or right <= thumbnail.SELO[0] or bottom <= thumbnail.SELO[1]


def test_word_too_long_is_refused_instead_of_shrinking():
    with pytest.raises(ValueError, match="não cabe"):
        thumbnail.cover_action(Image.new("RGB", (1920, 1080)), recorte(None), "Inconstitucionalissimamente", (1280, 720))


def test_commercial_model_is_pinned():
    # o padrão do rembg (BRIA) não permite uso comercial
    assert pacote.MODELO_RECORTE.startswith("birefnet")

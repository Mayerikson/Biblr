"""Todo vídeo sai com ficha: nos fluxos, na entrega e antes de publicar."""
import json
import subprocess
from pathlib import Path

import pytest

from vbp import ficha

FLUXOS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
BASE = {"projeto": "MVP4", "metodo": "Kaggle", "idioma": "pt-BR", "estilo_visual": "pessoas"}


@pytest.fixture
def video(tmp_path, monkeypatch):
    monkeypatch.setattr(ficha, "medir", lambda _: {"duracao_s": 31.5, "formato": "vertical"})
    (tmp_path / "video.mp4").write_bytes(b"video")
    (tmp_path / "dossie.json").write_text(json.dumps({"tema": "Gatos", "voz": {"nome": "Thiago"}, "roteiro": {
        "titulo": "O gato", "jeito": "mito", "trechos": [{"fala": "Ele sempre cai em pé?"}]}}), encoding="utf-8")
    return tmp_path / "video.mp4"


def test_todos_os_fluxos_de_video_criam_e_entregam_a_ficha():
    assert ficha.fluxos_sem_ficha(FLUXOS) == []


@pytest.mark.parametrize("texto,erros", [
    ("run: gh release create x video.mp4", 2),
    ("run: |\n  python scripts/ficha_video.py criar video.mp4\n  gh release create x \\\n    video.mp4", 1),
    ("run: |\n  python scripts/ficha_video.py criar video.mp4\n  gh release create x video.mp4 ficha.json", 0),
    ("# python scripts/ficha_video.py criar\nrun: faz video.mp4", 1),
    ("# ficha-video: dispensada, só recortes de teste\nrun: faz clipe.mp4", 0),
    ("# ficha-video: dispensada,\nrun: faz clipe.mp4", 1),
    ("run: echo texto", 0),
])
def test_fluxo_novo_sem_ficha_reprova(tmp_path, texto, erros):
    (tmp_path / "novo.yml").write_text(texto, encoding="utf-8")
    assert len(ficha.fluxos_sem_ficha(tmp_path)) == erros


def test_aproveita_o_que_o_motor_gravou_e_libera_a_entrega(video):
    record = ficha.criar(video, **BASE)
    assert (record["tema"], record["voz"], record["gancho"], record["tipo_de_gancho"]) == ("Gatos", "Thiago", "Ele sempre cai em pé?", "mito")
    assert ficha.problemas(video) == []
    assert ficha.problemas(video, para_publicar=True) == ["falta canal", "falta capa", "falta horario", "falta nota_do_founder"]


def test_ficha_ausente_incompleta_ou_de_outro_video_reprova(video):
    assert "ausente" in ficha.problemas(video)[0]
    ficha.criar(video, **{**BASE, "projeto": " "})
    assert ficha.problemas(video) == ["falta projeto"]
    ficha.criar(video, **BASE)
    video.write_bytes(b"outro corte")
    assert "outro vídeo" in ficha.problemas(video)[0]


def test_anotar_nota_e_resultado(video):
    record = ficha.criar(video, **BASE)
    for name, value in {"canal": "animais", "capa": "gato no ar", "horario": "18:00", "nota_do_founder": "4,5", "7d.views": "1200"}.items():
        ficha.anotar(record, name, value)
    ficha.salvar(video.parent / ficha.NOME, record)
    assert record["resultados"]["7d"]["views"] == 1200 and record["resultados"]["24h"]["views"] is None
    assert ficha.problemas(video, para_publicar=True) == []
    for wrong in ("9d.views", "7d.sorte", "video_sha256", "resultados"):
        with pytest.raises(ValueError):
            ficha.anotar(record, wrong, "1")


def test_medida_vem_do_arquivo(tmp_path):
    out = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=90x160:d=2:r=10", str(out)], check=True)
    assert ficha.medir(out) == {"duracao_s": 2.0, "formato": "vertical"}


def test_estudio_usa_o_roteiro_do_episodio(video):
    (video.parent / "dossie.json").unlink()
    (video.parent / "roteiro.json").write_text(json.dumps({"titulo": "O jarro", "gancho": "Ele não podia parar."}), encoding="utf-8")
    ficha.criar(video, **BASE, tema="Um homem e um jarro", voz="Kokoro")
    assert ficha.problemas(video) == []

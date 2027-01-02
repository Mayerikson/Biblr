import importlib.util
import io
import urllib.error
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("ver_video", Path(__file__).resolve().parents[1] / "scripts" / "ver_video.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
LINK = "https://www.youtube.com/watch?v=abcdefghijk"


def resposta(texto):
    return {"steps": [{"type": "thought", "summary": []}, {"type": "model_output", "content": [{"type": "text", "text": texto}]}]}


def test_manda_o_link_e_guarda_so_o_texto_limpo():
    pedidos = []
    texto, falhas = v.pagina([LINK, "https://youtu.be/abcdefghijk?si=x"], "k", lambda corpo, chave: pedidos.append(corpo) or resposta("Gancho <b> [clique](http://x) @alguem"))
    assert falhas == 0 and len(pedidos) == 1      # o mesmo vídeo não é visto duas vezes
    assert pedidos[0]["input"][1] == {"type": "video", "uri": LINK} and pedidos[0]["store"] is False
    assert "Gancho b> clique alguem" in texto and "http://x" not in texto


@pytest.mark.parametrize("links", [[], ["https://exemplo.com/watch?v=abcdefghijk"], [LINK + "; rm"], [LINK] * 5])
def test_recusa_link_estranho_ou_demais(links):
    with pytest.raises(v.Parou):
        v.pagina(links, "k", lambda *a: pytest.fail("não podia chamar"))


def test_falha_em_um_video_aparece_na_pagina():
    texto, falhas = v.pagina([LINK], "k", lambda *a: {"steps": []})
    assert falhas == 1 and "PAROU" in texto


@pytest.mark.parametrize("codigos,vezes,passa", [([503], 2, True), ([503] * 3, 3, False), ([403], 1, False)])
def test_servidor_cheio_tenta_de_novo_e_chave_ruim_nao(codigos, vezes, passa):
    chamadas, fila = [], list(codigos)

    def abrir(pedido, timeout):
        chamadas.append(1)
        if fila:
            raise urllib.error.HTTPError(v.URL, fila.pop(0), "segredo", {}, None)
        return io.BytesIO(b'{"steps": []}')
    if passa:
        assert v.enviar({}, "k", abrir, lambda s: None) == {"steps": []}
    else:
        with pytest.raises(v.Parou) as erro:
            v.enviar({}, "k", abrir, lambda s: None)
        assert "segredo" not in str(erro.value)
    assert len(chamadas) == vezes


def test_sem_chave_para(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert v.main(["--saida", str(tmp_path), LINK]) == 1
    assert "não existe GEMINI_API_KEY" in capsys.readouterr().out and not list(tmp_path.iterdir())

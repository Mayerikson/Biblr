"""A folha confere os arquivos de verdade, e o vídeo usa só o que foi aprovado. Repete o céu vermelho de 31/12/2026."""
import hashlib
import json
import shutil

import pytest

from scripts import mvp7_motor as cli
from test_mvp7_motor import OlhosFalsos, camera, folha_para_trocar
from vbp.motor import cenas, firme, previa, provas, revisor, troca

FALAS = ["O azul do céu está sendo roubado agora.", "As moléculas de ar espalham a luz em todas as direções.", "As cores de ondas curtas se espalham com muito mais força.",
         "Isso faz com que o azul suma do caminho da luz.", "Só que isso muda completamente quando o sol se põe.", "A luz precisa percorrer uma distância muito maior na atmosfera.",
         "Nesse trajeto longo, o céu começa a mudar de cor.", "Então, por que o pôr do sol fica vermelho?", "O filtro da atmosfera.", "O caminho longo remove quase todo o azul e verde.",
         "Sobram apenas as ondas longas de laranja e vermelho.", "Gotas de nuvens iluminam o horizonte com esses tons.", "O céu não está perdendo a cor, ele só está mudando."]
FOTOS, TREMIDAS = {6, 10}, {2: 6.03, 9: 4.26, 13: 16.84}   # execução 53000383254
BOA = {"fit": 9, "beauty": 8, "text": False, "face": False, "wrong_subject": False}


def ceu(tmp_path, monkeypatch, shaky=TREMIDAS, still=()):
    """A folha 52984948333, com as medidas que a produção encontrou. Sem rede e sem modelo."""
    from PIL import Image
    (tmp_path / "miniaturas").mkdir(exist_ok=True)
    options = []
    for n in range(1, 14):
        Image.new("RGB", (448, 252), (15 * n, 90, 160)).save(tmp_path / "miniaturas" / f"q{n}.jpg")
        options.append([{"id": f"c{n}", "tipo": "image" if n in FOTOS else "video", "titulo": f"Sky {chr(96 + n)}", "autor": "Ana", "licenca": "CC0", "situacao": "CC0", "pagina": "https://c", "em": 3,
                         "quadro": f"q{n}.jpg", "arquivo": f"https://c/{n}", "miniatura": "https://c/t.jpg", "duracao": 60}])
    script = {"titulo": "O Roubo do Azul", "tema": "Por que o céu fica vermelho?", "trechos": [{"fala": f, "mostrar": "sky"} for f in FALAS]}
    board = previa.montar(script, options, tmp_path, lambda *a: dict(BOA))
    for name, content in (("roteiro.json", script), ("candidatas.json", options), ("storyboard.json", board)):
        provas.gravar(tmp_path / name, content)

    def download(row, target, need):
        target = target.with_suffix(".jpg" if row["tipo"] == "image" else ".mp4")
        target.write_bytes(row["id"].encode())
        return target
    number = lambda path: int(path.read_bytes().decode().strip("cnova"))
    shake = lambda path: shaky.get(number(path), .4) if path.read_bytes().startswith(b"c") else .4
    monkeypatch.setattr(cenas, "download", download)
    monkeypatch.setattr(cenas, "frame", lambda *a: True)
    monkeypatch.setattr(cenas, "approve", lambda *a: dict(BOA))
    monkeypatch.setattr(firme, "estabilizar", lambda path: {"antes": shake(path), "depois": shake(path), "estabilizada": False})
    monkeypatch.setattr(revisor, "tremido", shake)
    monkeypatch.setattr(revisor, "movimento", lambda path: .1 if number(path) in still else 2.0)
    return script, options, board


def test_ceu_vermelho_para_na_folha_e_nao_depois_da_voz(tmp_path, monkeypatch):
    _, options, board = ceu(tmp_path, monkeypatch)
    assert not board["avisos"]   # era isto que o Founder via: nenhum aviso
    review = provas.provar(tmp_path)
    assert review["faltam"] == [2, 9, 13] and not review["aprovado"] and .39 < review["parado"] < .42
    board = provas.ler(tmp_path / "storyboard.json")
    assert "tremida demais: 6.03" in board["cenas"][1]["avisos"][0] and "16.84" in board["cenas"][12]["avisos"][0]
    page = previa.resumo(tmp_path, 1, "7")
    assert "AINDA NÃO PODE IR PARA O VÍDEO: trocar as cenas 2, 9, 13" in page and "origem **7** e os números" in page and "etapa **video**" not in page
    assert previa.folha_storyboard(board, tmp_path).stat().st_size > 5_000
    monkeypatch.setattr("sys.argv", ["mvp7_motor.py", "aprovar", str(tmp_path), "--por", "Mayerikson"])
    with pytest.raises(ValueError, match="trocar as cenas 2, 9, 13"):
        cli.main()
    assert not (tmp_path / "aprovacao.json").exists()   # sem aprovação, a voz não roda

    # trocadas por filmagem firme, passa, e os outros arquivos não são baixados de novo
    before = {n: (tmp_path / f"cenas/trecho-{n:02d}.json").read_bytes() for n in (0, 5, 11)}
    for n in (2, 9, 13):
        row = options[n - 1][0] | {"id": f"nova{n}"}
        options[n - 1], board["cenas"][n - 1]["escolhida"] = [row], row["id"]
    board["opcoes_sha256"] = previa.marca(options)
    provas.gravar(tmp_path / "candidatas.json", options)
    provas.gravar(tmp_path / "storyboard.json", board)
    review = provas.provar(tmp_path)
    assert review["aprovado"] and review["parado"] < .2 and not any(a.startswith("REPROVADA") for s in provas.ler(tmp_path / "storyboard.json")["cenas"] for a in s["avisos"])
    assert all((tmp_path / f"cenas/trecho-{n:02d}.json").read_bytes() == data for n, data in before.items())
    assert cli.main() == 0
    files = provas.ler(tmp_path / "aprovacao.json")["arquivos_sha256"]
    assert files["1"] == hashlib.sha256(b"nova2").hexdigest() and len(files) == 13
    previa.exigir(tmp_path)


def test_arquivo_trocado_depois_da_folha_para_antes_da_voz(tmp_path, monkeypatch):
    ceu(tmp_path, monkeypatch, shaky={})
    assert provas.provar(tmp_path)["aprovado"] and len(provas.exigir(tmp_path)) == 13
    (tmp_path / "cenas/trecho-03.mp4").write_bytes(b"c99")
    with pytest.raises(ValueError, match="trocar as cenas 4,"):
        provas.exigir(tmp_path)


def test_montagem_recusa_arquivo_que_nao_e_o_aprovado(tmp_path, monkeypatch):
    ceu(tmp_path, monkeypatch, shaky={})
    provas.provar(tmp_path)
    previa.aprovar(tmp_path, "Mayerikson", provas.exigir(tmp_path) | {"4": "outro"})
    provas.gravar(tmp_path / "voz/voz.json", {"duracao": 44.0, "palavras": [[{"inicio": n * 3.4, "fim": n * 3.4 + 1}] for n in range(13)]})
    with pytest.raises(ValueError, match="cena 5: o arquivo não é o que foi aprovado"):
        cli.assemble(tmp_path)


def test_filmagem_quase_parada_conta_como_foto_e_os_limites_nao_mudaram(tmp_path, monkeypatch):
    ceu(tmp_path, monkeypatch, shaky={}, still={1, 2, 9, 13})
    review = provas.provar(tmp_path)
    assert (revisor.MAX_PARADO, revisor.MAX_PARADO_SEGUIDO, firme.MAX_TREMIDO) == (.40, 6.0, 3.0)
    assert not review["aprovado"] and not review["faltam"] and review["parado"] > .45 and review["maior_trecho_parado_s"] > 7
    assert "Quase parada" in provas.ler(tmp_path / "storyboard.json")["cenas"][0]["avisos"][0]
    with pytest.raises(ValueError, match="imagem parada em"):
        provas.exigir(tmp_path)


def test_folha_perto_do_limite_avisa_e_folha_antiga_e_recusada(tmp_path, monkeypatch):
    ceu(tmp_path, monkeypatch, shaky={}, still={13})
    with pytest.raises(ValueError, match="folha é antiga"):
        provas.exigir(tmp_path)
    review = provas.provar(tmp_path)
    assert review["aprovado"] and review["perto_do_limite"] and "perto do limite" in provas.frase(review)[0]   # 5,6 s seguidos: a pausa da voz passa de 6


def test_folha_nao_aceita_miniatura_boa_de_arquivo_ruim(tmp_path, monkeypatch):
    script, options, _ = ceu(tmp_path, monkeypatch)
    options[1].append(options[1][0] | {"id": "nova2", "titulo": "Sunny air"})
    board = previa.montar(script, options, tmp_path, lambda *a: dict(BOA), prove=provas.testar)
    assert board["cenas"][1]["escolhida"] == "nova2" and board["cenas"][8]["escolhida"] is None   # a 9 não tinha outra opção
    assert previa.motivo(BOA | {"reprovada": "tremida demais: 6.03"}) == "tremida demais: 6.03"


def test_troca_descarta_o_arquivo_que_a_producao_recusaria(tmp_path):
    folha_para_trocar(tmp_path)
    asked = []
    done = troca.trocar(tmp_path, "3", "99", "", OlhosFalsos(), lambda *a: dict(BOA), lambda *a: [], lambda *a: ["red sky"], prove=lambda folder, script, n, row, part: asked.append((n, row["id"])) or "tremida demais: 9.9")
    assert asked == [(2, "boa")] and done["trocadas"] == [] and done["recusadas"]["3"] == [{"titulo": "Red dusk", "motivo": "tremida demais: 9.9"}]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="precisa do FFmpeg")
def test_arquivo_real_e_baixado_medido_e_guardado(tmp_path, monkeypatch):
    source = camera(tmp_path / "boa.mp4", 0, 240)
    monkeypatch.setattr(cenas, "approve", lambda *a: dict(BOA))
    script = {"tema": "céu", "trechos": [{"fala": "O azul some.", "mostrar": "sky"}]}
    row = {"id": "x", "tipo": "video", "titulo": "Sky", "arquivo": str(source), "duracao": 8.0, "em": 4.0}
    assert provas.testar(tmp_path, script, 0, row) == ""
    kept = provas.guardada(tmp_path, 0, row)
    assert kept and revisor.movimento(tmp_path / "cenas" / kept["arquivo"]) >= revisor.MIN_MOVIMENTO and provas.guardada(tmp_path, 0, row | {"em": 5.0}) is None
    assert cenas.duration(str(tmp_path / "cenas" / kept["arquivo"])) >= provas.tempos(script)[0]   # sobra para a voz
    monkeypatch.setattr(cenas, "approve", lambda *a: BOA | {"text": True})
    assert provas.testar(tmp_path, script, 0, row) == "tem texto na imagem"

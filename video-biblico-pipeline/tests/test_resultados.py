"""MVP13, tarefa 2: leitor do arquivo exportado do Studio. Todos os números e vídeos são inventados."""
import csv
import importlib.util
import json
import subprocess
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from vbp import ficha, resultados
from vbp.resultados import Recusa

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "tests/fixtures/publicar/studio-inventado.csv"
spec = importlib.util.spec_from_file_location("publicar_resultados", ROOT / "scripts/publicar.py")
publicar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publicar)
AGORA = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
SETE = {"janela": "7d", "de": date(2026, 12, 8), "ate": date(2026, 12, 14), "exportado_em": date(2026, 12, 20), "agora": AGORA}


def nova(folder, code="INVENTADO01", **values):
    folder.mkdir(exist_ok=True)
    record = {k: "x" for k in ficha.ENTREGA + ficha.PUBLICACAO} | {
        "schema": ficha.SCHEMA, "nota_do_founder": 4, "titulo": "Inventado", "endereco": f"https://youtu.be/{code}", "formato": "vertical", "duracao_s": 40,
        "resultados": {w: dict.fromkeys(ficha.MEDIDAS) for w in ficha.LEITURAS}} | values
    ficha.salvar(folder / ficha.NOME, record)
    return folder


@pytest.fixture
def pasta(tmp_path):
    return nova(tmp_path / "video")


def tabela(path, change):
    """Cópia do arquivo inventado com o cabeçalho ou as linhas alterados."""
    with CSV.open(encoding="utf-8", newline="") as fh:
        rows = change(list(csv.reader(fh)))
    with path.open("w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows(rows)
    return path


def sem(*names):
    def change(rows):
        keep = [i for i, n in enumerate(rows[0]) if n not in names]
        return [[r[i] for i in keep] for r in rows]
    return change


def renomear(old, new):
    return lambda rows: [[new if c == old else c for c in rows[0]], *rows[1:]]


def trocar(column, value):
    def change(rows):
        rows[2][rows[0].index(column)] = value
        return rows
    return change


def lido(folder):
    return tuple(json.loads((folder / n).read_text(encoding="utf-8")) for n in (ficha.NOME, resultados.NOME))


def intacta(folder, before):
    return (folder / ficha.NOME).read_bytes() == before and not (folder / resultados.NOME).exists()


def test_le_o_video_certo_e_preenche_os_dois_arquivos(pasta):
    assert resultados.ler(pasta, CSV, **SETE) == {"situacao": "LIDA", "avisos": []}
    record, data = lido(pasta)
    assert record["resultados"]["7d"] == {"views": 2000, "retencao_pct": 104.5, "ctr_pct": 3.1, "ficaram_pct": 71.3, "curtidas": 60,
                                          "comentarios": None, "compartilhamentos": 7, "inscritos": 8}
    for when in ("24h", "28d"):
        assert set(record["resultados"][when].values()) == {None} and data["leituras"][when] is None
    reading = data["leituras"]["7d"]
    assert data["schema"] == "biblr.resultados.v1" and data["formato"] == "short"
    assert set(reading) == {"views", "engajadas", "impressoes", "periodo", "origem"}
    assert (reading["views"], reading["engajadas"], reading["impressoes"]) == (2000, 900, 100)
    assert reading["periodo"] == {"de": "2026-12-08", "ate": "2026-12-14", "publicado_em": "2026-12-08"}
    assert reading["origem"]["nao_informados"] == ["comentarios"] and reading["origem"]["colunas"]["ctr_pct"] == "Thumbnail click-through rate (%)"


def test_ficha_continua_valida_para_o_resto_do_produto(pasta):
    (pasta / "video.mp4").write_bytes(b"v")
    from vbp.state import sha256_file
    nova(pasta, video_sha256=sha256_file(pasta / "video.mp4"))
    resultados.ler(pasta, CSV, **SETE)
    assert ficha.problemas(pasta / "video.mp4") == []


def test_vazio_fica_nulo_e_zero_continua_zero(tmp_path):
    folder = nova(tmp_path / "v", "-NVENTADO03")   # o Studio põe espaço antes do hífen
    resultados.ler(folder, CSV, **SETE)
    record, data = lido(folder)
    week = record["resultados"]["7d"]
    assert week["views"] == 0 and week["curtidas"] == 0 and week["inscritos"] == -1
    assert week["compartilhamentos"] is week["ctr_pct"] is week["retencao_pct"] is data["leituras"]["7d"]["impressoes"] is None


def test_coluna_ausente_fica_nula(pasta, tmp_path):
    resultados.ler(pasta, tabela(tmp_path / "a.csv", sem("Engaged views", "Stayed to watch (%)")), **SETE)
    record, data = lido(pasta)
    assert record["resultados"]["7d"]["ficaram_pct"] is None and data["leituras"]["7d"]["engajadas"] is None
    assert {"ficaram_pct", "engajadas"} <= set(data["leituras"]["7d"]["origem"]["nao_informados"])


def test_coluna_desconhecida_pede_ajuda_e_aceita_a_resposta(pasta, tmp_path):
    path = tabela(tmp_path / "a.csv", renomear("Stayed to watch (%)", "Nome Nunca Visto (%)"))
    out = resultados.ler(pasta, path, **SETE)
    assert any("Nome Nunca Visto (%)" in a and "--coluna" in a for a in out["avisos"])
    assert lido(pasta)[0]["resultados"]["7d"]["ficaram_pct"] is None
    assert resultados.ler(pasta, path, ajuda={"ficaram_pct": "Nome nunca visto (%)"}, **SETE)["situacao"] == "LIDA"
    record, data = lido(pasta)
    assert record["resultados"]["7d"]["ficaram_pct"] == 71.3 and len(data["anteriores"]) == 1


def test_nomes_em_portugues_e_antigos(pasta, tmp_path):
    names = {"Content": "Conteúdo", "Views": "Visualizações", "Thumbnail impressions": "Impressões",
             "Thumbnail click-through rate (%)": "Taxa de cliques de impressões (%)", "Video publish time": "Horário de publicação do vídeo"}
    path = tabela(tmp_path / "a.csv", lambda rows: [[names.get(c, c) for c in rows[0]], *rows[1:]])
    resultados.ler(pasta, path, **SETE)
    record, data = lido(pasta)
    assert record["resultados"]["7d"]["ctr_pct"] == 3.1 and data["leituras"]["7d"]["impressoes"] == 100


@pytest.mark.parametrize("column, value", [("Views", "1.234"), ("Views", "1,234"), ("Views", "-3"), ("Views", "abc"), ("Likes", "²"),
                                           ("Stayed to watch (%)", "130"), ("Thumbnail click-through rate (%)", "1,234")])
def test_numero_duvidoso_fica_nulo_com_aviso(pasta, tmp_path, column, value):
    out = resultados.ler(pasta, tabela(tmp_path / "a.csv", trocar(column, value)), **SETE)
    assert len(out["avisos"]) == 1 and column in out["avisos"][0] and value not in out["avisos"][0]
    key = next(k for k, names in resultados.COLUNAS.items() if column.casefold() in names)
    assert lido(pasta)[0]["resultados"]["7d"][key] is None


def test_porcentagem_com_virgula(pasta, tmp_path):
    resultados.ler(pasta, tabela(tmp_path / "a.csv", trocar("Stayed to watch (%)", "71,35%")), **SETE)
    assert lido(pasta)[0]["resultados"]["7d"]["ficaram_pct"] == 71.35


@pytest.mark.parametrize("change, expected", [
    ({"janela": "24h"}, "a de 24h fica nula"),
    ({"exportado_em": date(2026, 12, 14)}, "ainda está aberta"),
    ({"janela": "28d", "ate": date(2027, 1, 4)}, "ainda está aberta: ela vai até 04/01/2027. Exporte a partir de 07/01/2027"),
    ({"exportado_em": date(2027, 2, 1)}, "no futuro"),
    ({"ate": date(2026, 12, 15)}, "escolha de 08/12/2026 a 14/12/2026"),
    ({"de": date(2026, 12, 9)}, "escolha de 08/12/2026 a 14/12/2026"),
])
def test_janela_errada_ou_aberta_nao_muda_nada(pasta, change, expected):
    before = (pasta / ficha.NOME).read_bytes()
    with pytest.raises(Recusa, match=expected):
        resultados.ler(pasta, CSV, **SETE | change)
    assert intacta(pasta, before)


def test_dado_recente_avisa(pasta):
    out = resultados.ler(pasta, CSV, **SETE | {"exportado_em": date(2026, 12, 16)})
    assert "72 horas" in out["avisos"][0]


def test_sem_data_de_exportacao_avisa_que_supos_hoje(pasta):
    assert "exportado hoje" in resultados.ler(pasta, CSV, **SETE | {"exportado_em": None})["avisos"][0]


def test_repetir_nao_duplica_e_numero_diferente_nao_apaga(pasta, tmp_path):
    resultados.ler(pasta, CSV, **SETE)
    first = [(pasta / n).read_bytes() for n in (ficha.NOME, resultados.NOME)]
    assert resultados.ler(pasta, CSV, **SETE)["situacao"] == "JA_LIDA"
    other = tabela(tmp_path / "a.csv", trocar("Views", "2100"))
    with pytest.raises(Recusa, match="outros números em: Views"):
        resultados.ler(pasta, other, **SETE)
    assert first == [(pasta / n).read_bytes() for n in (ficha.NOME, resultados.NOME)]
    resultados.ler(pasta, other, corrigir=True, **SETE)
    record, data = lido(pasta)
    assert record["resultados"]["7d"]["views"] == 2100 and data["leituras"]["7d"]["views"] == 2100
    assert data["anteriores"][0]["ficha"]["views"] == 2000 and data["anteriores"][0]["leitura"]["views"] == 2000


def test_nulo_novo_nao_apaga_numero_antigo(pasta, tmp_path):
    resultados.ler(pasta, CSV, **SETE)
    resultados.ler(pasta, tabela(tmp_path / "a.csv", sem("Likes")), **SETE)
    assert lido(pasta)[0]["resultados"]["7d"]["curtidas"] == 60


def test_numero_anotado_a_mao_tambem_e_protegido(pasta):
    record = json.loads((pasta / ficha.NOME).read_text(encoding="utf-8"))
    ficha.anotar(record, "7d.views", "1999")
    ficha.salvar(pasta / ficha.NOME, record)
    with pytest.raises(Recusa, match="outros números"):
        resultados.ler(pasta, CSV, **SETE)
    resultados.ler(pasta, CSV, corrigir=True, **SETE)
    assert lido(pasta)[1]["anteriores"][0]["ficha"]["views"] == 1999


@pytest.mark.parametrize("url, code", [
    ("https://www.youtube.com/watch?v=INVENTADO01&t=3", "INVENTADO01"), ("https://www.youtube.com/watch?t=3&v=INVENTADO01", "INVENTADO01"),
    ("https://youtube.com/shorts/INVENTADO01?x=1", "INVENTADO01"), ("https://youtu.be/-NVENTADO03", "-NVENTADO03")])
def test_codigo_do_endereco(url, code):
    assert resultados.codigo_do_video(url) == code


@pytest.mark.parametrize("url", [None, "", "x", "https://youtu.be/curto", "https://youtu.be/INVENTADO01longo"])
def test_sem_endereco_recusa(pasta, url):
    nova(pasta, endereco=url)
    with pytest.raises(Recusa, match="endereço do vídeo"):
        resultados.ler(pasta, CSV, **SETE)


def test_video_ausente_ou_repetido_no_arquivo(tmp_path):
    folder = nova(tmp_path / "v", "INVENTADO99")
    with pytest.raises(Recusa, match="não está no arquivo"):
        resultados.ler(folder, CSV, **SETE)
    nova(folder)
    with pytest.raises(Recusa, match="mais de uma vez"):
        resultados.ler(folder, tabela(tmp_path / "a.csv", lambda rows: [*rows, rows[2]]), **SETE)


def test_zip_do_studio_usa_a_tabela_e_ignora_os_graficos(pasta, tmp_path):
    path = tmp_path / "studio.zip"
    with zipfile.ZipFile(path, "w") as pack:
        pack.writestr("Chart data.csv", "Date,Content,Video title,Views\n2026-12-08,INVENTADO01,x,5\n")
        pack.writestr("Totals.csv", "Date,Views\n2026-12-08,5\n")
        pack.write(CSV, "Table data.csv")
    resultados.ler(pasta, path, **SETE)
    assert lido(pasta)[0]["resultados"]["7d"]["views"] == 2000


@pytest.mark.parametrize("content, expected", [
    (b"", "Colunas encontradas: nenhuma"),
    (b"Date,Content,Views\n2026-12-08,INVENTADO01,5\n", "uma linha por v"),
    ("Coisa,Views\nINVENTADO01,5\n".encode(), "Colunas encontradas: Coisa, Views"),
    (b"Content,Views\nINVENTADO01\n", "errado de colunas"),
    (b"Content,Impressions,Thumbnail impressions\nINVENTADO01,1,2\n", "duas colunas"),
    ("Conteúdo,Views\n".encode("cp1252"), "UTF-8"),
])
def test_arquivo_errado_explica(pasta, tmp_path, content, expected):
    path = tmp_path / "a.csv"
    path.write_bytes(content)
    with pytest.raises(Recusa, match=expected):
        resultados.ler(pasta, path, **SETE)


def test_data_em_formato_novo_pede_ajuda(pasta, tmp_path):
    path = tabela(tmp_path / "a.csv", trocar("Video publish time", "8 de dez. de 2026"))
    with pytest.raises(Recusa, match="--publicado-em"):
        resultados.ler(pasta, path, **SETE)
    assert resultados.ler(pasta, path, publicado_em=date(2026, 12, 8), **SETE)["situacao"] == "LIDA"


@pytest.mark.parametrize("shape, seconds, url, expected", [
    ("vertical", 180, "", "short"), ("quadrado", 60, "", "short"), ("vertical", 181, "", "longo"), ("horizontal", 40, "", "longo"),
    ("horizontal", 40, "https://youtube.com/shorts/INVENTADO01", "short"), (None, 40, "", None), ("vertical", None, "", None)])
def test_formato(shape, seconds, url, expected):
    assert resultados.formato({"formato": shape, "duracao_s": seconds, "endereco": url}) == expected


def test_nao_grava_em_pasta_do_repositorio_publico(tmp_path, capsys):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    folder = nova(tmp_path / "video")
    before = (folder / ficha.NOME).read_bytes()
    command = ["resultados", str(folder), str(CSV), "--janela", "7d", "--de", "2026-12-08", "--ate", "2026-12-14", "--exportado-em", "2026-12-20"]
    assert publicar.main(command) == 1
    assert "público" in capsys.readouterr().out and intacta(folder, before) and not (folder / resultados.PAGINA).exists()
    (tmp_path / ".gitignore").write_text("video/\n", encoding="utf-8")
    assert publicar.main(command) == 0


def rodar(folder, path=CSV, *extra, window="7d", end="2026-12-14"):
    code = publicar.main(["resultados", str(folder), str(path), "--janela", window, "--de", "2026-12-08", "--ate", end, "--exportado-em", "2026-12-20", *extra])
    return code, (folder / resultados.PAGINA).read_text(encoding="utf-8")


def test_pagina_do_short_poe_quem_ficou_na_frente(pasta, capsys):
    nova(pasta, titulo="<script>x</script>")
    code, page = rodar(pasta)
    printed = capsys.readouterr().out
    assert code == 0 and "<script" not in page
    assert '<tr class=principal><th scope="row">Ficaram no Short</th><td>71,3%</td></tr>' in page and "Ainda não lida: 28 dias" in page
    assert page.index("Ficaram no Short") < page.index("podem cobrir só parte do público") < page.index("CTR da capa")
    assert "2.000" in page and "não informado" in page and "24 horas é opcional" in page and "foi revisto" in page
    assert not any(n in printed for n in ("71.3", "71,3", "2000", "104"))   # número privado não vai para o registro


def test_pagina_do_video_longo(tmp_path):
    folder = nova(tmp_path / "v", "INVENTADO02", formato="horizontal", duracao_s=420)
    page = rodar(folder)[1]
    assert '<tr class=principal><th scope="row">CTR da capa</th><td>4,8%</td>' in page
    assert "podem cobrir só parte" not in page and "Ficaram no Short" not in page


def test_recusa_aparece_na_pagina_sem_perder_a_leitura_boa(pasta):
    rodar(pasta)
    code, page = rodar(pasta, window="28d", end="2027-01-04")
    assert code == 1 and "Leitura recusada" in page and "ainda está aberta" in page and "71,3%" in page


def test_recusa_sem_nenhuma_leitura_nao_mostra_tabela_vazia(pasta):
    page = rodar(pasta, window="28d", end="2027-01-04")[1]
    assert "<table" not in page and "Ainda não lida: 7 dias e 28 dias" in page and "A janela de 28 dias ainda está aberta" in page

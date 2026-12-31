"""MVP13, tarefas 2 e 3: lê a tabela exportada do YouTube Studio pelo dono do canal, preenche a ficha e diagnostica o vídeo.

Não usa rede nem conta. O que o arquivo não traz fica nulo, nunca zero, e coluna desconhecida não é adivinhada.
Os números são privados: só grava em pasta que o Git não acompanha.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import subprocess
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import ficha

SCHEMA = "biblr.resultados.v1"
NOME = "resultados.json"
PAGINA = "resultados.html"
JANELAS = {"7d": 7, "28d": 28}   # a de 24h é opcional e fica nula: não confirmamos que o Studio a exporta
NA_FICHA = ficha.MEDIDAS
AQUI = ("engajadas", "impressoes")   # a ficha ainda não tem lugar para estas; views vai para os dois
MAX_BYTES = 10_000_000
LIMITE_DO_STUDIO = 500
DIAS_PARA_ASSENTAR = 3   # o Studio pode levar de 48 a 72 horas para fechar os números
PACIFICO = timezone(timedelta(hours=-8))   # os dias do Studio seguem este fuso

NOMES = {
    "views": "Views", "engajadas": "Views engajadas", "retencao_pct": "Retenção média", "ficaram_pct": "Ficaram no Short",
    "impressoes": "Impressões da capa", "ctr_pct": "CTR da capa", "inscritos": "Inscritos", "curtidas": "Curtidas",
    "comentarios": "Comentários", "compartilhamentos": "Compartilhamentos",
}
# Só nomes já vistos. Um nome novo aparece como aviso e o Founder diz o que ele é, com --coluna.
COLUNAS = {
    "video": ("content", "conteúdo"),
    "publicado": ("video publish time", "horário de publicação do vídeo"),
    "views": ("views", "visualizações"),
    "engajadas": ("engaged views",),
    "retencao_pct": ("average percentage viewed (%)",),
    "ficaram_pct": ("stayed to watch (%)",),
    "impressoes": ("thumbnail impressions", "impressions", "impressões"),
    "ctr_pct": ("thumbnail click-through rate (%)", "impressions click-through rate (%)", "taxa de cliques de impressões (%)"),
    "inscritos": ("subscribers",),
    "curtidas": ("likes",),
    "compartilhamentos": ("shares",),
}
DISPENSADAS = {
    "video title", "título do vídeo", "duration", "duração", "average view duration", "duração média da visualização",
    "watch time (hours)", "unique viewers", "unique reach", "views (co-viewed)", "average views per viewer", "new viewers",
    "returning viewers", "casual viewers", "regular viewers", "subscribers gained",
}
VAZIOS = {"", "-", "–", "—", "n/a", "na", "null"}
MESES = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


class Recusa(ValueError):
    """A leitura não foi feita e nada mudou na ficha."""


def _nome(text: str) -> str:
    return " ".join(text.split()).casefold()


def _linhas(raw: bytes) -> list[list[str]]:
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise Recusa("o arquivo não está em UTF-8; exporte de novo em .csv, sem abrir e salvar em planilha") from exc
    first = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=first.count)
    try:
        return [row for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True) if any(c.strip() for c in row)]
    except csv.Error as exc:
        raise Recusa("o arquivo não é uma tabela .csv válida") from exc


def _colunas(header: list[str], ajuda: dict[str, str]) -> tuple[dict[str, int], list[str]]:
    """(posição de cada medida, nomes não reconhecidos). `ajuda` é o que o Founder explicou: medida -> nome no arquivo."""
    known = {_nome(name): key for key, names in COLUNAS.items() for name in names}
    for key, name in ajuda.items():
        if key not in (*COLUNAS, "comentarios"):
            raise Recusa(f"medida desconhecida em --coluna: {key}")
        if _nome(name) not in map(_nome, header):
            raise Recusa(f"o arquivo não tem a coluna '{name}'")
        known[_nome(name)] = key
    found: dict[str, int] = {}
    strange = []
    for index, name in enumerate(header):
        key = known.get(_nome(name))
        if key in found:
            raise Recusa(f"duas colunas para a mesma medida: '{header[found[key]].strip()}' e '{name.strip()}'")
        if key:
            found[key] = index
        elif _nome(name) not in DISPENSADAS:
            strange.append(name.strip() or "(sem nome)")
    return found, strange


def abrir(path: Path, ajuda: dict[str, str] | None = None) -> dict:
    """A tabela por vídeo, do .csv ou de dentro do .zip que o Studio baixa."""
    ajuda = ajuda or {}
    if not path.is_file():
        raise Recusa(f"não achei o arquivo {path.name}")
    if path.stat().st_size > MAX_BYTES:
        raise Recusa("arquivo grande demais para uma exportação do Studio")
    raw = path.read_bytes()
    candidates = [raw]
    if zipfile.is_zipfile(path):
        try:
            with zipfile.ZipFile(path) as pack:
                items = [i for i in pack.infolist() if i.filename.lower().endswith(".csv")]
                if sum(i.file_size for i in items) > MAX_BYTES:
                    raise Recusa("arquivo grande demais para uma exportação do Studio")
                candidates = [pack.read(i) for i in items]
        except (zipfile.BadZipFile, RuntimeError) as exc:
            raise Recusa("não consegui abrir o zip; baixe de novo") from exc
    tables, headers = [], []
    for content in candidates:
        rows = _linhas(content)
        if not rows:
            continue
        headers.append(rows[0])
        # o zip traz também os gráficos, com uma linha por dia
        if any(_nome(c) in ("date", "data") for c in rows[0]):
            continue
        try:
            columns, strange = _colunas(rows[0], ajuda)
        except Recusa:
            if len(candidates) == 1:
                raise
            continue
        if "video" in columns:
            tables.append((rows, columns, strange))
    if len(tables) != 1:
        seen = "; ".join(", ".join(c.strip() for c in h) for h in headers) or "nenhuma"
        raise Recusa(f"não achei uma tabela com uma linha por vídeo. Colunas encontradas: {seen}. "
                     "Exporte a aba Conteúdo do modo avançado; se o nome da coluna do vídeo for outro, use --coluna video=\"NOME\"")
    rows, columns, strange = tables[0]
    if any(len(row) != len(rows[0]) for row in rows):
        raise Recusa("há linha com número errado de colunas; exporte de novo, sem editar")
    return {"cabecalho": [c.strip() for c in rows[0]], "colunas": columns, "desconhecidas": strange, "linhas": rows[1:],
            "sha256": hashlib.sha256(raw).hexdigest()}


def codigo_do_video(endereco: object) -> str:
    """Os 11 caracteres que identificam o vídeo no endereço anotado na ficha."""
    match = re.search(r"(?:youtu\.be/|youtube\.com/(?:shorts/|live/|embed/|watch\?(?:[^#\s]*&)?v=))([\w-]{11})(?![\w-])", str(endereco or ""), re.ASCII)
    if not match:
        raise Recusa("a ficha não tem o endereço do vídeo no YouTube. Anote com: python scripts/ficha_video.py anotar "
                     "PASTA/video.mp4 endereco=ENDERECO")
    return match[1]


def data_de_publicacao(text: str) -> date:
    text = text.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return date.fromisoformat(text)
        match = re.fullmatch(r"([A-Za-z]{3}) (\d{1,2}), (\d{4})", text)
        if match and match[1].lower() in MESES:
            return date(int(match[3]), MESES.index(match[1].lower()) + 1, int(match[2]))
    except ValueError:
        pass
    raise Recusa("não entendi a data de publicação no arquivo; informe com --publicado-em AAAA-MM-DD")


def numero(key: str, text: str) -> int | float | None:
    """Vazio é nulo. Número que possa ter dois sentidos (1.234 ou 1,234) levanta ValueError, sem palpite."""
    text = text.strip()
    if text.casefold() in VAZIOS:
        return None
    if key.endswith("_pct"):
        if not re.fullmatch(r"\d+(\.\d+|,\d{1,2})?\s?%?", text, re.ASCII):
            raise ValueError
        value = float(text.rstrip("% ").replace(",", "."))
        if value > 100 and key != "retencao_pct":   # retenção passa de 100 quando o vídeo é revisto
            raise ValueError
        return value
    if not re.fullmatch(r"-?\d+" if key == "inscritos" else r"\d+", text, re.ASCII):
        raise ValueError
    return int(text)


def formato(record: dict) -> str | None:
    """Short: em pé ou quadrado, até 3 minutos. Sem duração ou formato, fica nulo."""
    if "/shorts/" in str(record.get("endereco") or ""):
        return "short"
    shape, seconds = record.get("formato"), record.get("duracao_s")
    if shape not in ("vertical", "quadrado", "horizontal") or not isinstance(seconds, (int, float)):
        return None
    return "short" if shape != "horizontal" and seconds <= 180 else "longo"


def fora_do_git(folder: Path) -> None:
    """Resultado do canal é privado e o repositório é público."""
    folder = folder.resolve()
    if not any((p / ".git").exists() for p in (folder, *folder.parents)):
        return
    try:
        for name in (ficha.NOME, NOME, PAGINA, DIAGNOSTICO):
            if subprocess.run(["git", "-C", str(folder), "check-ignore", "-q", name], capture_output=True, timeout=30).returncode != 0:
                break
        else:
            return
    except (OSError, subprocess.SubprocessError):
        pass
    raise Recusa("esta pasta é acompanhada pelo Git, e o repositório é público. Ponha a pasta do vídeo em workspace/ ou fora do repositório")


def _ler(path: Path, schema: str) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["schema"] == schema:
            return data
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise Recusa(f"{path.name} ausente, ilegível ou de outro modelo")


def carregar(folder: Path) -> tuple[dict, dict]:
    """(ficha, resultados). Sem resultados.json, começa um vazio."""
    record = _ler(folder / ficha.NOME, ficha.SCHEMA)
    if not isinstance(record.get("resultados"), dict) or any(not isinstance(record["resultados"].get(w), dict) for w in ficha.LEITURAS):
        raise Recusa("ficha.json sem o lugar dos resultados; crie a ficha de novo")
    code = codigo_do_video(record.get("endereco"))
    if (folder / NOME).exists():
        data = _ler(folder / NOME, SCHEMA)
        if data.get("video_id") != code or data.get("video_sha256") != record.get("video_sha256"):
            raise Recusa(f"{NOME} é de outro vídeo")
        return record, data
    return record, {"schema": SCHEMA, "video_id": code, "video_sha256": record.get("video_sha256"), "formato": formato(record),
                    "leituras": dict.fromkeys(ficha.LEITURAS), "anteriores": []}


def ler(folder: Path, arquivo: Path, janela: str, de: date, ate: date, exportado_em: date | None = None,
        publicado_em: date | None = None, ajuda: dict[str, str] | None = None, corrigir: bool = False,
        agora: datetime | None = None) -> dict:
    """Confere tudo e só então grava. Devolve {"situacao", "avisos"}; levanta Recusa sem mudar nada."""
    fora_do_git(folder)
    record, data = carregar(folder)
    if janela not in JANELAS:
        raise Recusa("as janelas lidas são 7d e 28d; a de 24h fica nula até confirmarmos que o Studio a exporta")
    agora = agora or datetime.now(timezone.utc)
    today, warnings = agora.astimezone(PACIFICO).date(), []
    if exportado_em is None:
        exportado_em = today
        warnings.append("considerei que o arquivo foi exportado hoje; se não foi, use --exportado-em")
    # o Founder pode estar um dia à frente do fuso do Studio
    if exportado_em > today + timedelta(days=1):
        raise Recusa("a data de exportação está no futuro")

    table = abrir(arquivo, ajuda)
    columns, code = table["colunas"], data["video_id"]
    # o Studio põe um espaço antes de código que começa com hífen
    rows = [r for r in table["linhas"] if r[columns["video"]].strip() == code]
    if len(rows) != 1:
        why = "aparece mais de uma vez" if rows else "não está"
        more = f" O Studio exporta no máximo {LIMITE_DO_STUDIO} vídeos." if len(table["linhas"]) >= LIMITE_DO_STUDIO else ""
        raise Recusa(f"o vídeo da ficha {why} no arquivo; nada foi preenchido.{more}")
    if publicado_em is None:
        if "publicado" not in columns:
            raise Recusa("o arquivo não traz a data de publicação; informe com --publicado-em AAAA-MM-DD")
        publicado_em = data_de_publicacao(rows[0][columns["publicado"]])
    end = publicado_em + timedelta(days=JANELAS[janela] - 1)
    if de > publicado_em or ate != end:
        raise Recusa(f"o período não é a janela de {JANELAS[janela]} dias. No Studio, escolha de {publicado_em:%d/%m/%Y} a {end:%d/%m/%Y} e exporte de novo")
    if exportado_em <= end:
        raise Recusa(f"a janela de {JANELAS[janela]} dias ainda está aberta: ela vai até {end:%d/%m/%Y}. "
                     f"Exporte a partir de {end + timedelta(days=DIAS_PARA_ASSENTAR):%d/%m/%Y}")
    if (exportado_em - end).days < DIAS_PARA_ASSENTAR:
        warnings.append("os números podem mudar: o Studio leva até 72 horas para fechar. Exporte de novo depois")

    values: dict[str, int | float | None] = dict.fromkeys(NOMES)
    used = {}
    for key, index in columns.items():
        if key not in NOMES:
            continue
        name = table["cabecalho"][index]
        try:
            values[key] = numero(key, rows[0][index])
            used[key] = name
        except ValueError:
            warnings.append(f"não entendi o número da coluna '{name}'; ficou como não informado")
    if all(v is None for v in values.values()):
        raise Recusa("não reconheci nenhum número para este vídeo. Colunas encontradas: " + ", ".join(table["cabecalho"]))
    warnings += [f"não conheço a coluna '{name}'. Se for uma medida, diga qual com --coluna MEDIDA=\"{name}\"" for name in table["desconhecidas"]]

    current, reading = record["resultados"][janela], data["leituras"][janela]
    old = {k: current.get(k) for k in NA_FICHA} | {k: (reading or {}).get(k) for k in AQUI}
    changed = [k for k in NOMES if old[k] is not None and values[k] is not None and old[k] != values[k]]
    if changed and not corrigir:
        raise Recusa(f"já existe leitura de {JANELAS[janela]} dias com outros números em: " + ", ".join(NOMES[k] for k in changed)
                     + ". Nada foi trocado. Para trocar e guardar a anterior, use --corrigir")
    merged = {k: old[k] if values[k] is None else values[k] for k in NOMES}
    if reading and merged == old:
        return {"situacao": "JA_LIDA", "avisos": warnings}
    if reading or changed:
        data["anteriores"].append({"janela": janela, "leitura": reading, "ficha": dict(current)})
    before = (reading or {}).get("origem", {}).get("colunas", {})
    data["leituras"][janela] = {
        "views": merged["views"], "engajadas": merged["engajadas"], "impressoes": merged["impressoes"],
        "periodo": {"de": de.isoformat(), "ate": ate.isoformat(), "publicado_em": publicado_em.isoformat()},
        "origem": {"fonte": FONTE, "arquivo_sha256": table["sha256"],
                   "exportado_em": exportado_em.isoformat(), "lido_em": agora.astimezone(timezone.utc).isoformat(timespec="seconds"),
                   "colunas": before | used, "nao_informados": [k for k in NOMES if merged[k] is None]},
    }
    for key in NA_FICHA:
        if merged[key] is not None and merged[key] != current.get(key):
            ficha.anotar(record, f"{janela}.{key}", str(merged[key]))
    ficha.salvar(folder / NOME, data)
    ficha.salvar(folder / ficha.NOME, record)
    return {"situacao": "LIDA", "avisos": warnings}


def quadro(record: dict, data: dict) -> dict:
    """O que a página mostra: cada janela com as dez medidas, nulas quando não informadas."""
    out = {}
    for when in ficha.LEITURAS:
        reading = data["leituras"].get(when) or {}
        out[when] = {k: record["resultados"][when].get(k) for k in NA_FICHA} | {k: reading.get(k) for k in AQUI} | {"periodo": reading.get("periodo")}
    return out


# --- tarefa 3: diagnóstico -------------------------------------------------------------------------------------------

DIAGNOSTICO = "diagnostico.html"
MINIMO = 5        # vídeos lidos, contando este; abaixo disso é cedo
MARGEM = 0.20     # escolha nossa, ainda sem prova: diferença menor que 20% da mediana é tratada como normal
PUBLICO = 100     # com menos views ou impressões, CTR e retenção variam demais (Ajuda do YouTube, 7628154)
FONTE = "YouTube Studio, arquivo exportado pelo dono do canal"   # dado da API tem outra regra e não entra aqui
# medida -> o que ela costuma indicar quando fica abaixo. Em Shorts, impressões e CTR cobrem só parte do público e não entram.
SINAIS = {
    "longo": {"impressoes": "tema", "ctr_pct": "capa", "retencao_pct": "abertura ou ritmo"},
    "short": {"engajadas": "tema", "ficaram_pct": "abertura", "retencao_pct": "ritmo"},
}
# Uma mudança por vez. O teste A/B do Studio não existe para vídeo infantil nem para Short: a capa muda no próximo vídeo.
TESTES = {
    "tema": "No próximo vídeo, mude só o tema ou o ângulo da pergunta. Mantenha o estilo da capa, a abertura e a duração.",
    "capa": "No próximo vídeo, mude só o estilo da capa e do título. Mantenha o tipo de tema, a abertura e a duração.",
    "abertura": "No próximo vídeo, mude só os primeiros segundos: mostre a pergunta e a imagem mais forte logo no começo.",
    "ritmo": "No próximo vídeo, mude só o ritmo: corte frases repetidas e troque de cena mais vezes.",
    "abertura ou ritmo": "Abra o gráfico de retenção deste vídeo no Studio. Se a maior queda for nos primeiros 30 segundos, mude só a abertura do "
                         "próximo; se for no meio, mude só o ritmo. O arquivo exportado não separa os dois.",
}


def _mediana(values: list[float]) -> float:
    ordered, middle = sorted(values), len(values) // 2
    return ordered[middle] if len(values) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def _lidos(folder: Path, janela: str) -> tuple[dict, dict, dict | None]:
    """(ficha, resultados, medidas da janela). Medidas nulas se a janela não foi lida do arquivo do Studio."""
    record, data = carregar(folder)
    reading = (data["leituras"].get(janela) or {})
    if reading.get("origem", {}).get("fonte") != FONTE:
        return record, data, None
    return record, data, quadro(record, data)[janela]


def diagnosticar(folder: Path, canal: Path, janela: str) -> dict:
    """Compara o vídeo com a mediana dos outros do mesmo canal, formato e janela. Só lê; levanta Recusa se faltar o básico."""
    if janela not in JANELAS:
        raise Recusa("o diagnóstico usa as janelas 7d e 28d")
    record, data, mine = _lidos(folder, janela)
    days, kind, name = JANELAS[janela], data["formato"], str(record.get("canal") or "").strip().casefold()
    if mine is None:
        raise Recusa(f"este vídeo ainda não tem a leitura de {days} dias. Leia primeiro o arquivo do Studio")
    if kind not in SINAIS:
        raise Recusa("não sei se este vídeo é Short ou longo; a ficha está sem formato ou duração")
    if not name:
        raise Recusa("a ficha não diz o canal; sem ele, não dá para comparar")

    others, durations, unread, broken = {}, [], 0, 0
    for path in sorted(canal.rglob(ficha.NOME)):
        if path.parent.resolve() == folder.resolve():
            continue
        try:
            other, info, values = _lidos(path.parent, janela)
        except Recusa:
            broken += 1
            continue
        code = info["video_id"]
        if code == data["video_id"] or code in others or info["formato"] != kind or str(other.get("canal") or "").strip().casefold() != name:
            continue
        if values is None:
            unread += 1
            continue
        others[code] = values
        if isinstance(other.get("duracao_s"), (int, float)):
            durations.append(other["duracao_s"])
    warnings = []
    if unread:
        warnings.append(f"{unread} vídeo(s) deste formato sem a leitura de {days} dias: ficaram de fora")
    if broken:
        warnings.append(f"{broken} pasta(s) sem endereço do vídeo ou com arquivo ilegível: ficaram de fora")
    out = {"janela": janela, "formato": kind, "videos": len(others) + 1, "situacao": "CEDO", "problema": None, "proximo": None,
           "medidas": [], "avisos": warnings}
    if out["videos"] < MINIMO:
        out["proximo"] = "Continue publicando e lendo os números. Não mude capa, tema ou abertura por causa de um vídeo só."
        return out

    few = mine["views"] is None or mine["views"] < PUBLICO
    drops = {}
    for key, cause in SINAIS[kind].items():
        base = [v[key] for v in others.values() if v[key] is not None]
        row = {"medida": key, "valor": mine[key], "mediana": _mediana(base) if len(base) >= MINIMO - 1 else None, "situacao": "SEM_DADO"}
        out["medidas"].append(row)
        if mine[key] is None or not row["mediana"]:
            continue
        # CTR e retenção de pouca gente não dizem nada; já o alcance baixo é, ele mesmo, a informação
        if key.endswith("_pct") and (few or (key == "ctr_pct" and (mine["impressoes"] or 0) < PUBLICO)):
            row["situacao"] = "POUCO_PUBLICO"
            continue
        ratio = mine[key] / row["mediana"]
        row["situacao"] = "ABAIXO" if ratio < 1 - MARGEM else "ACIMA" if ratio > 1 + MARGEM else "NORMAL"
        if row["situacao"] == "ABAIXO":
            drops[key] = (ratio, cause)

    states = {row["medida"]: row["situacao"] for row in out["medidas"]}
    if "ctr_pct" in drops and states["impressoes"] == "ACIMA":
        del drops["ctr_pct"]
        warnings.append("o CTR ficou abaixo, mas a capa apareceu para bem mais gente que o normal; nesse caso, é comum ele cair")
    if durations and isinstance(record.get("duracao_s"), (int, float)) and not 0.5 <= record["duracao_s"] / _mediana(durations) <= 2:
        warnings.append("a duração é muito diferente da dos outros vídeos; isso sozinho muda a retenção")
    if any(s in ("SEM_DADO", "POUCO_PUBLICO") for s in states.values()):
        warnings.append("parte das medidas não pôde ser comparada; a conclusão é mais fraca")

    if drops:
        # alcance baixo pode ser só consequência de capa ou retenção fracas: ele só responde quando está sozinho
        inside = {k: v for k, v in drops.items() if k.endswith("_pct")} or drops
        out["situacao"], out["problema"] = "PROBLEMA", min(inside.values())[1]
        out["proximo"] = TESTES[out["problema"]]
    elif not any(s in ("NORMAL", "ACIMA", "ABAIXO") for s in states.values()):
        out["situacao"] = "SEM_DADO"
        out["proximo"] = "Exporte de novo com todas as colunas do guia, ou espere mais gente assistir."
    elif all(s == "ACIMA" for s in states.values()):
        out["situacao"] = "ACIMA"
        out["proximo"] = "Faça uma continuação do mesmo tema, com a mesma receita."
    else:
        out["situacao"] = "NORMAL"
        out["proximo"] = "Nada a corrigir por este vídeo. No próximo, mantenha a receita."
    return out

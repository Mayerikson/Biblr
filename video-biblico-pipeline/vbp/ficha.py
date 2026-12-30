"""Ficha obrigatória de todo vídeo, de qualquer projeto: o que foi feito, para depois comparar com o resultado.

Sem ficha válida o vídeo não vira rascunho (scripts/ficha_video.py nos fluxos) nem é enviado (vbp/publish.py).
Nenhum valor é inventado: o que não se sabe fica nulo e aparece como pendência.
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .state import sha256_file

SCHEMA = "biblr.ficha-video.v1"
NOME = "ficha.json"
# Sem estes, o vídeo não é entregue.
ENTREGA = ("projeto", "metodo", "tema", "titulo", "idioma", "formato", "duracao_s", "voz", "estilo_visual", "gancho", "video_sha256")
# Sem estes, o vídeo não é publicado.
PUBLICACAO = ("canal", "tipo_de_gancho", "capa", "horario", "nota_do_founder")
# Opcionais: úteis para aprender, mas nem sempre existem.
OPCIONAIS = ("o_que_incomodou", "etapa_que_travou", "tempo_de_producao_min", "mudanca_testada", "endereco")
MEDIDAS = ("views", "retencao_pct", "ctr_pct", "ficaram_pct", "curtidas", "comentarios", "compartilhamentos", "inscritos")
LEITURAS = ("24h", "7d", "28d")
NUMEROS = ("duracao_s", "tempo_de_producao_min", "nota_do_founder")

# Fluxos antigos de pesquisa, anteriores à regra. Não acrescente: um fluxo novo cria a ficha ou explica a dispensa.
ANTERIORES = {"a2-blender-probe.yml", "a2-character-baseline.yml", "a2-hyperframes-benchmark.yml", "a2-hyperframes-render.yml"}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _vazio(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def medir(video: Path) -> dict:
    """Duração e formato lidos do próprio arquivo, não do plano."""
    raw = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                          "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout
    data = json.loads(raw)
    width, height = (int(data["streams"][0][k]) for k in ("width", "height"))
    return {"duracao_s": round(float(data["format"]["duration"]), 1),
            "formato": "vertical" if height > width else "horizontal" if width > height else "quadrado"}


def coletar(folder: Path) -> dict:
    """Aproveita o que os motores já gravam: dossie.json (MVP7 e salmos) ou roteiro.json (Estúdio)."""
    dossier = _json(folder / "dossie.json")
    script = dossier.get("roteiro") or dossier.get("dados") or _json(folder / "roteiro.json")
    parts = script.get("trechos") or []
    return {"tema": dossier.get("tema") or script.get("tema") or script.get("referencia"), "titulo": script.get("titulo"),
            "gancho": script.get("gancho") or (parts[0].get("fala") if parts else None),
            "tipo_de_gancho": script.get("jeito"), "voz": (dossier.get("voz") or {}).get("nome")}


def criar(video: Path, execucao: str | None = None, **dados: object) -> dict:
    """Grava ficha.json ao lado do vídeo. O que vem em `dados` vale mais do que o coletado."""
    desconhecidos = set(dados) - set(ENTREGA + PUBLICACAO + OPCIONAIS)
    if desconhecidos:
        raise ValueError("campo desconhecido: " + ", ".join(sorted(desconhecidos)))
    folder = video.parent
    values = {**coletar(folder), **medir(video), **{k: v for k, v in dados.items() if not _vazio(v)}, "video_sha256": sha256_file(video)}
    record = {"schema": SCHEMA, "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "execucao": execucao,
              **{k: values.get(k) for k in ENTREGA + PUBLICACAO + OPCIONAIS},
              "resultados": {when: dict.fromkeys(MEDIDAS) for when in LEITURAS}}
    salvar(folder / NOME, record)
    return record


def salvar(path: Path, record: dict) -> None:
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def anotar(record: dict, campo: str, valor: str) -> None:
    """Preenche um campo: "canal", "nota_do_founder" ou um resultado, como "7d.views"."""
    when, _, name = campo.rpartition(".")
    numeric = bool(when) or campo in NUMEROS
    if when:
        if when not in LEITURAS or name not in MEDIDAS:
            raise ValueError(f"campo desconhecido: {campo}")
        target = record["resultados"][when]
    elif campo in ENTREGA + PUBLICACAO + OPCIONAIS and campo not in ("video_sha256", "duracao_s"):
        target = record
    else:
        raise ValueError(f"campo desconhecido ou medido pelo sistema: {campo}")
    target[name] = float(valor.replace(",", ".")) if numeric else valor.strip()


def problemas(video: Path, para_publicar: bool = False) -> list[str]:
    """O que impede a entrega ou a publicação deste exato vídeo. Lista vazia: pode seguir."""
    try:
        record = json.loads((video.parent / NOME).read_text(encoding="utf-8"))
        if record["schema"] != SCHEMA:
            return ["ficha de outro modelo"]
        out = [f"falta {k}" for k in ENTREGA + (PUBLICACAO if para_publicar else ()) if _vazio(record.get(k))]
        if record.get("video_sha256") != sha256_file(video):
            out.append("ficha de outro vídeo ou versão; crie de novo")
        note = record.get("nota_do_founder")
        if note is not None and not (isinstance(note, (int, float)) and 0 <= note <= 5):
            out.append("nota_do_founder precisa ir de 0 a 5")
        if set(record["resultados"]) != set(LEITURAS):
            out.append("leituras de resultado incompletas")
        return out
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ["ficha ausente ou ilegível; use scripts/ficha_video.py criar"]


def fluxos_sem_ficha(folder: Path) -> list[str]:
    """Fluxos do GitHub que mexem com vídeo e não criam nem entregam a ficha."""
    out = []
    for path in sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")]):
        text = path.read_text(encoding="utf-8")
        code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#")).replace("\\\n", " ")
        if path.name in ANTERIORES or ".mp4" not in code or re.search(r"^\s*# ficha-video: dispensada, \S.{9,}", text, re.M):
            continue
        if "ficha_video.py criar" not in code:
            out.append(f"{path.name}: não cria a ficha")
        for line in code.splitlines():
            if "gh release create" in line and ".mp4" in line and NOME not in line:
                out.append(f"{path.name}: entrega o vídeo sem {NOME}")
    return out

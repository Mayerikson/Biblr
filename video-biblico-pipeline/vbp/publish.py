"""Etapa PUBLICACAO (YouTube Data API v3).

- DRY_RUN (padrão): só grava publish_plan.json com os metadados — nada sai da máquina.
- LIVE: exige --live na CLI, aprovação válida, público decidido no pacote.json (infantil ou não), licenças registradas, ficha completa e relatório do mesmo vídeo sem falha
  crítica; envia SEMPRE como 'private' (ou agendado com publishAt).
  O agendamento usa o próprio YouTube: não precisamos de servidor/cron (ver ADR-006).
- TRAVAS: só sai com BIBLR_ENVIO_YOUTUBE=LIGADO (começa desligado), um por dia, só com a permissão de enviar. Legenda, à mão.
- ENSAIO (MVP13): `ensaiar` lê a pasta do motor novo com pacote.json e mostra o que seria enviado. Não tem caminho de envio.
- Dependências opcionais: google-api-python-client, google-auth-oauthlib (requirements-optional.txt).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from . import ficha
from .asset_registry import RIGHTS
from .assets import FORBIDDEN, check_licenses
from .obs import StageResult
from .state import sha256_file


# Só enviar vídeo e capa. Nada que edite ou apague: por isso a legenda sobe à mão (MVP15, tarefa 1).
PERMISSOES = ["https://www.googleapis.com/auth/youtube.upload"]
INTERRUPTOR = "BIBLR_ENVIO_YOUTUBE"  # variável de ambiente; só a palavra LIGADO libera
LEGENDA_MANUAL = "a legenda não vai no envio: suba legendas.srt à mão no YouTube Studio"


def envio_ligado() -> bool:
    return os.environ.get(INTERRUPTOR, "").strip() == "LIGADO"


def _reserva(cfg, agora: datetime | None = None) -> Path:
    """Arquivo que marca o envio do dia, no horário de Brasília."""
    return cfg.workspace / "envios" / f"{(agora or datetime.now(timezone.utc)).astimezone(BRASILIA):%Y-%m-%d}.json"


def _limite(path: Path) -> StageResult:
    return StageResult("BLOCKED", f"limite de um envio por dia: já houve envio ou tentativa em {path.stem}. "
                                  "Se a tentativa falhou, confira no YouTube Studio se o vídeo chegou antes de enviar de novo")


def reservar_dia(path: Path, video: Path) -> None:
    """Marca o dia ANTES de enviar. Tentativa que falha também conta: na dúvida, não se envia de novo."""
    unsaved = f"não consegui registrar o envio do dia em {path}; nada foi enviado"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise StageResult("BLOCKED", unsaved) from exc
    try:
        with path.open("x", encoding="utf-8") as fh:  # "x" falha se já existir, mesmo com dois envios ao mesmo tempo
            json.dump({"video_sha256": sha256_file(video), "reservado_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}, fh)
    except FileExistsError as exc:
        raise _limite(path) from exc
    except OSError as exc:
        raise StageResult("BLOCKED", unsaved) from exc


def conferir_permissao(token: Path) -> None:
    """Permissão guardada antes deste conserto pode apagar vídeos: não é usada."""
    try:
        extra = set(json.loads(token.read_text(encoding="utf-8"))["scopes"]) - set(PERMISSOES)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise StageResult("BLOCKED", f"não consegui conferir as permissões de {token.name}; autorize de novo") from exc
    if extra:
        raise StageResult("BLOCKED", f"{token.name} tem permissão além de enviar. Remova o acesso em "
                                     "https://myaccount.google.com/connections, apague o arquivo e autorize de novo")


def normalize_publish_at(value: str, now: datetime | None = None) -> str:
    """Valida o agendamento: ISO 8601 com fuso, no futuro. Devolve em UTC."""
    try:
        when = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise StageResult("BLOCKED", f"--publicar-em inválido: '{value}' (ex.: 2027-01-05T21:00:00Z)") from exc
    if when.tzinfo is None:
        raise StageResult("BLOCKED", "--publicar-em precisa de fuso (termine com Z ou -03:00)")
    if when <= (now or datetime.now(timezone.utc)):
        raise StageResult("BLOCKED", f"--publicar-em está no passado: {value}")
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_description(ep_dir: Path, text: str, credits: list[str]) -> str:
    """Descrição + referências e créditos montados por código (não dependem do LLM). Limite de 4900."""
    extra = ""
    board_path = ep_dir / "storyboard.json"
    if board_path.exists():
        board = json.loads(board_path.read_text(encoding="utf-8"))
        refs = list(dict.fromkeys(r for s in board["cenas"] for r in s.get("referencias", [])))
        if refs:
            extra += "\n\nReferências bíblicas: " + "; ".join(refs)
    if credits:
        extra += "\n\nCréditos:\n" + "\n".join(f"- {c}" for c in credits)
    # o texto do LLM é cortado antes; referências e créditos são preservados
    full = text[:max(0, 4900 - len(extra))] + extra
    return full.replace("<", "‹").replace(">", "›")[:4900]


def declaracoes(ep_dir: Path) -> tuple[bool | None, bool, list[str]]:
    """(feito para crianças, aviso de IA, pendências), do pacote.json deste exato vídeo.

    Público não decidido fica nulo e impede o envio: marcar errado é problema legal. Sem resposta sobre IA, o aviso fica ligado.
    """
    path, video = ep_dir / "pacote.json", ep_dir / "video.mp4"
    try:
        pack = json.loads(path.read_text(encoding="utf-8"))
        if pack["schema"] != PACOTE or not video.is_file() or pack["video_sha256"] != sha256_file(video):
            return None, True, ["pacote.json é de outro vídeo, versão ou modelo; o público não foi confirmado"]
    except (OSError, ValueError, KeyError, TypeError):
        return None, True, ["falta decidir se o vídeo é feito para crianças (pacote.json ausente ou ilegível)"]
    kids, ai = pack.get("infantil"), pack.get("aviso_ia")
    ok = type(kids) is bool
    return kids if ok else None, ai if type(ai) is bool else True, [] if ok else ["falta decidir se o vídeo é feito para crianças"]


def build_metadata(ep_dir: Path, cfg, publish_at: str | None = None) -> dict:
    script = json.loads((ep_dir / "roteiro.json").read_text(encoding="utf-8"))
    _, credits = check_licenses(ep_dir)
    # sempre privado, mesmo que a configuração diga outra coisa: tornar público é decisão do Founder no YouTube
    kids, ai, _ = declaracoes(ep_dir)
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": kids, "containsSyntheticMedia": ai}
    if publish_at:
        status["publishAt"] = normalize_publish_at(publish_at)
    return {
        "snippet": {"title": script["titulo"][:100], "description": build_description(ep_dir, script["descricao_youtube"], credits),
                    "categoryId": str(cfg.get_path("publicacao.categoria_id", "27")),
                    "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"},
        "status": status,
    }


def report_problems(ep_dir: Path) -> list[str]:
    """Falhas do relatório técnico deste exato video.mp4. Sem relatório válido, também é pendência."""
    from .episode_report import SCHEMA
    video = ep_dir / "video.mp4"
    try:
        report = json.loads((ep_dir / "relatorio.json").read_text(encoding="utf-8"))
        if report["schema"] != SCHEMA or report["video_sha256"] != sha256_file(video):
            return ["relatório de outro vídeo ou versão; refaça com episode-report"]
        if report["status"] == "READY_FOR_HUMAN_REVIEW" and report["falhas_criticas"] == []:
            return []
        return [str(f) for f in report["falhas_criticas"]] or ["relatório sem situação válida"]
    except (OSError, ValueError, KeyError, TypeError):
        return ["relatório ausente ou ilegível; refaça com episode-report"]


def publish(ep_dir: Path, cfg, live: bool, publish_at: str | None = None,
            on_uploaded: Callable[[str], None] | None = None) -> dict:
    meta = build_metadata(ep_dir, cfg, publish_at)
    plan = {"modo": "LIVE" if live else "DRY_RUN", "video": str(ep_dir / "video.mp4"),
            "thumbnail": str(ep_dir / "thumbnail.png"), "legendas": str(ep_dir / "legendas.srt"), "metadata": meta,
            "pendencias_publico": declaracoes(ep_dir)[2],
            "pendencias_licenca": check_licenses(ep_dir)[0],
            "pendencias_qualidade": report_problems(ep_dir),
            "pendencias_ficha": ficha.problemas(ep_dir / "video.mp4", para_publicar=True),
            "avisos": [LEGENDA_MANUAL] if (ep_dir / "legendas.srt").exists() else []}
    (ep_dir / "publish_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    if not live:
        return {**plan, "video_id": None}
    if plan["pendencias_licenca"]:
        raise StageResult("BLOCKED", "licenças pendentes: " + "; ".join(plan["pendencias_licenca"][:3]))
    if plan["pendencias_qualidade"]:
        raise StageResult("BLOCKED", "relatório técnico reprovado: " + "; ".join(plan["pendencias_qualidade"][:3]))
    if plan["pendencias_ficha"]:
        raise StageResult("BLOCKED", "ficha do vídeo incompleta: " + "; ".join(plan["pendencias_ficha"]))
    if plan["pendencias_publico"]:
        raise StageResult("BLOCKED", "público do vídeo: " + "; ".join(plan["pendencias_publico"]))
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise StageResult("BLOCKED", "instale requirements-optional.txt para publicar no YouTube") from exc
    if not envio_ligado():
        raise StageResult("BLOCKED", f"envio ao YouTube DESLIGADO; só sai com {INTERRUPTOR}=LIGADO")
    today = _reserva(cfg)
    if today.exists():
        raise _limite(today)
    from .config import ROOT
    token_path = Path(cfg.get_path("publicacao.token_path"))
    token_path = token_path if token_path.is_absolute() else ROOT / token_path
    if token_path.exists():
        conferir_permissao(token_path)
        creds = Credentials.from_authorized_user_file(str(token_path), PERMISSOES)
    else:
        secret = Path(cfg.get_path("publicacao.client_secret"))
        secret = secret if secret.is_absolute() else ROOT / secret
        if not secret.exists():
            raise StageResult("BLOCKED", f"client_secret do Google não encontrado em {secret}")
        creds = InstalledAppFlow.from_client_secrets_file(str(secret), PERMISSOES).run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")
    yt = build("youtube", "v3", credentials=creds)
    reservar_dia(today, ep_dir / "video.mp4")
    req = yt.videos().insert(part="snippet,status", body=meta,
                             media_body=MediaFileUpload(str(ep_dir / "video.mp4"), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    if on_uploaded:  # registra ANTES da capa: se ela falhar, o vídeo não é enviado de novo
        on_uploaded(vid)
    if (ep_dir / "thumbnail.png").exists():
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(ep_dir / "thumbnail.png"))).execute()
    plan["video_id"] = vid
    (ep_dir / "publish_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    return plan


# --- MVP13, tarefa 1: ensaio da pasta do motor novo -------------------------------------------------------------------

PACOTE = "biblr.pacote.v1"
ENVIADOS = "biblr.enviados.v1"
MAX_TITULO, MAX_DESCRICAO, MAX_TAGS = 100, 5000, 500
BRASILIA = timezone(timedelta(hours=-3), "Brasília")  # sem horário de verão desde 2019
DO_PACOTE = {"falta capa", "falta horario"}  # a ficha pede; aqui quem informa é o pacote
NA_FICHA = {"falta canal": "canal não escolhido", "falta tipo_de_gancho": "tipo de gancho não informado",
            "falta nota_do_founder": "falta a sua nota para o vídeo"}


def _ler(path: Path, faltas: list[str]) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    faltas.append(f"{path.name} ausente ou ilegível")
    return {}


def _texto(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _lista(value: object) -> list[str]:
    return [v.strip() for v in value if _texto(v)] if isinstance(value, list) else []


def _escolha(value: object, options: list[str]) -> str:
    """O que o Founder escolheu, pelo número (1 em diante) ou pelo próprio texto. Vazio se não estiver na lista."""
    if type(value) is int:
        return options[value - 1] if 1 <= value <= len(options) else ""
    return _texto(value) if _texto(value) in options else ""


def direitos(dossie: dict) -> tuple[list[str], list[str], bool]:
    """(problemas, créditos, há imagem gerada), lidos das cenas que o motor registrou no dossiê."""
    scenes = dossie.get("cenas")
    if not isinstance(scenes, list) or not scenes or not all(isinstance(s, dict) for s in scenes):
        return ["dossiê sem a lista de cenas: não dá para conferir licenças"], [], False
    problems, credits, generated = [], [], False
    for number, scene in enumerate(scenes, 1):
        real = scene.get("origem") == "acervo"
        generated |= not real
        licence, author, page = (_texto(scene.get(k)) for k in ("licenca", "autor", "pagina"))
        if not licence or scene.get("situacao") not in RIGHTS - {"NOT_CONFIRMED"}:
            problems.append(f"cena {number}: sem licença confirmada")
        elif FORBIDDEN.search(licence):
            problems.append(f"cena {number}: a licença '{licence}' proíbe uso comercial ou mudança")
        elif real and (not page or (scene["situacao"] == "CC_BY" and not author)):
            problems.append(f"cena {number}: falta autor ou endereço para o crédito")
        if real:
            line = " — ".join((_texto(scene.get("titulo"))[:90] or "sem título", author or "autor não informado", licence, page))
            if line not in credits:
                credits.append(line)
    return problems, credits, generated


def ja_enviado(sha256: str, record: dict, registro: Path | None) -> str:
    """Motivo da recusa, ou vazio. Registro ilegível também recusa: na dúvida, não se envia duas vezes."""
    if _texto(record.get("endereco")):
        return f"a ficha já tem endereço de publicação: {record['endereco']}"
    if registro is None or not registro.exists():
        return ""
    try:
        data = json.loads(registro.read_text(encoding="utf-8"))
        if data["schema"] != ENVIADOS:
            raise ValueError("modelo desconhecido")
        for row in data["enviados"]:
            if row["video_sha256"] == sha256:
                return f"este mesmo arquivo já foi enviado em {row['enviado_em']}, para o canal {row['canal']}"
    except (OSError, ValueError, KeyError, TypeError):
        return f"não consegui ler o registro de envios ({registro.name}); sem ele, não dá para garantir que é a primeira vez"
    return ""


def montar_descricao(texto: str, hashtags: list[str], creditos: list[str]) -> str:
    """Texto aprovado, créditos que ainda não estejam nele e hashtags. Não corta nada."""
    missing = [c for c in creditos if c not in texto]
    tags = " ".join(t for t in ("#" + h.lstrip("#") for h in hashtags) if t not in texto.split())
    return "\n\n".join(p for p in (texto, "Créditos:\n" + "\n".join(f"- {c}" for c in missing) if missing else "", tags) if p)


def ensaiar(folder: Path, registro: Path | None = None, agora: datetime | None = None) -> dict:
    """O que seria enviado e o que impede o envio. Só lê a pasta: não usa rede, não entra em conta e não envia."""
    agora = agora or datetime.now(timezone.utc)
    faltas: list[str] = []
    video = folder / "video.mp4"
    sha = sha256_file(video) if video.is_file() else ""
    if not sha:
        faltas.append("video.mp4 ausente")
    pacote, dossie, record = (_ler(folder / name, faltas) for name in ("pacote.json", "dossie.json", ficha.NOME))
    if pacote:
        if pacote.get("schema") != PACOTE:
            faltas.append("pacote.json de outro modelo")
        if "youtube" not in _texto(pacote.get("plataforma")).casefold():
            faltas.append("o pacote não é para o YouTube")
    for name, data in (("pacote.json", pacote), ("dossie.json", dossie)):
        if sha and data and data.get("video_sha256") != sha:
            faltas.append(f"{name} é de outro vídeo ou versão")
    if sha and record:
        faltas += [NA_FICHA.get(p, f"ficha: {p}") for p in ficha.problemas(video, para_publicar=True) if p not in DO_PACOTE]

    title = _escolha(pacote.get("titulo_escolhido"), _lista(pacote.get("titulos")))
    if not title:
        faltas.append("título não escolhido entre as opções do pacote")
    elif len(title) > MAX_TITULO or set("<>") & set(title):
        faltas.append(f"o YouTube não aceita este título: máximo de {MAX_TITULO} letras, sem < ou >")

    cover = _escolha(pacote.get("capa_escolhida"), _lista(pacote.get("capas")))
    if not cover:
        faltas.append("capa não escolhida entre as opções do pacote")
    elif Path(cover).name != cover or Path(cover).suffix.lower() not in (".png", ".jpg", ".jpeg"):
        faltas.append(f"capa com nome ou formato inválido: {cover}")
        cover = ""
    elif not (folder / cover).is_file():
        faltas.append(f"a capa escolhida não está na pasta: {cover}")
        cover = ""

    problems, credits, generated = direitos(dossie) if dossie else ([], [], False)
    faltas += problems
    text = _texto(pacote.get("descricao"))
    if not text:
        faltas.append("descrição vazia")
    credits = list(dict.fromkeys(credits + _lista(pacote.get("creditos"))))
    description = montar_descricao(text, _lista(pacote.get("hashtags")), credits)
    if len(description) > MAX_DESCRICAO:
        faltas.append(f"descrição com créditos tem {len(description)} letras; o YouTube aceita {MAX_DESCRICAO}")
    if set("<>") & set(description):
        faltas.append("a descrição tem < ou >, que o YouTube não aceita")
    tags = _lista(pacote.get("palavras_chave"))
    if sum(len(t) + 2 * (" " in t) + 1 for t in tags) - 1 > MAX_TAGS:
        faltas.append(f"palavras-chave passam de {MAX_TAGS} letras")

    kids, ai = pacote.get("infantil"), pacote.get("aviso_ia")
    if type(kids) is not bool:
        faltas.append("falta decidir se o vídeo é feito para crianças")
        kids = None
    if type(ai) is not bool:
        faltas.append("falta decidir o aviso de IA")
        ai = None
    elif generated and not ai:
        faltas.append("o vídeo tem imagem gerada por IA, mas o pacote diz que não precisa de aviso")

    when = None
    try:
        when = normalize_publish_at(_texto(pacote.get("horario_sugerido")), agora) if pacote.get("horario_sugerido") else None
        if when is None:
            faltas.append("horário não definido")
    except StageResult:
        faltas.append(f"horário inválido, sem fuso ou no passado: {pacote.get('horario_sugerido')}")

    language = _texto(pacote.get("idioma"))
    if not language:
        faltas.append("idioma não informado no pacote")
    elif record.get("idioma") and record["idioma"] != language:
        faltas.append(f"idioma do pacote ({language}) diferente do da ficha ({record['idioma']})")
    faltas += [f"pendência do pacote: {p}" for p in _lista(pacote.get("pendencias"))]
    if not _texto(pacote.get("aprovado_em")):
        faltas.append("o pacote ainda não foi aprovado por você")

    captions = "legendas.srt" if (folder / "legendas.srt").is_file() else None
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": kids, "containsSyntheticMedia": ai}
    if when:
        status["publishAt"] = when
    refused = ja_enviado(sha, record, registro) if sha else ""
    return {
        "modo": "ENSAIO", "enviado": False, "situacao": "RECUSADO" if refused else "FALTA" if faltas else "PRONTO",
        "recusa": refused or None, "faltas": list(dict.fromkeys(faltas)),
        "avisos": [LEGENDA_MANUAL if captions else "sem legendas.srt: o vídeo ficaria sem legenda"],
        "canal": _texto(record.get("canal")) or None, "video": "video.mp4" if sha else None, "video_sha256": sha or None,
        "capa": cover or None, "legendas": captions,
        "horario": {"utc": when, "sugerido": pacote["horario_sugerido"],
                    "brasilia": datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(BRASILIA).isoformat()} if when else None,
        "imagem_gerada": generated, "creditos": credits,
        "metadata": {"snippet": {"title": title, "description": description, "tags": tags, "categoryId": "27",
                                 "defaultLanguage": language or None, "defaultAudioLanguage": language or None}, "status": status},
    }

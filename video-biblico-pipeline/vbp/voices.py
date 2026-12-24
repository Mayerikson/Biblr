"""Voice-library scaffolding and bounded TTS sample generation.

Provider rates are deliberately configured by the operator; unknown prices block
live generation. No provider key is stored in the project or voice catalog.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import math
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import wave
from contextlib import ExitStack, contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .config import ROOT
from .tts_providers import NEW_PROVIDERS, PROVIDERS, effective_identity
from .local_files import LocalDirectory, pinned_directory
from .state import sha256_file
from .voice_capture import capture_origin, trusted_capture
from .voice_authority import CharonDispatch, DispatchDenied, dispatch_charon, require_charon_decision

DOCUMENTARY_PROFILE = "m-documentario-45"
CHARON_PROFILE = "m-documentario-charon"
CHARON_REFERENCE_SHA256 = "b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d"
CHARON_MODEL = "gemini-3.8-flash-tts"


PROFILES = [
    ("m-didatico-35", "Narrador didático", "Masculina adulta; clara, didática, ritmo médio.",
     "Explique com clareza, como um professor experiente. Dicção natural em português brasileiro.",
     "Hoje vamos entender uma ideia simples: aprender não é decorar palavras. É conectar informações, observar exemplos e conseguir explicar o que mudou na nossa compreensão."),
    ("f-didatica-35", "Narradora didática", "Feminina adulta; articulada, acolhedora, ritmo médio.",
     "Voz feminina adulta, didática, segura e natural, sem soar publicitária.",
     "Quando organizamos uma informação em etapas, fica mais fácil perceber o que é essencial. Primeiro identificamos o problema, depois avaliamos as evidências e só então escolhemos o próximo passo."),
    ("m-documentario-45", "Documentário sério", "Masculina adulta madura; grave moderada, pausas deliberadas.",
     "Narração documental sóbria, precisa, com emoção contida e sem dramatização excessiva.",
     "Em poucos minutos, uma decisão mudou o rumo daquela história. Os registros permitem reconstruir os acontecimentos, separar fatos de versões e compreender as consequências para quem estava presente."),
    ("f-storytelling-35", "Storytelling emotivo", "Feminina adulta; calorosa, expressiva, ritmo variável.",
     "Conte uma história com emoção genuína e pausas naturais, sem melodrama.",
     "Ela guardou aquela carta durante muitos anos. Não porque esperasse uma resposta, mas porque algumas palavras ajudam a lembrar quem éramos quando tudo ainda parecia possível."),
    ("m-storytelling-40", "Storytelling masculino", "Masculina adulta; próxima, narrativa, dinâmica.",
     "Voz masculina adulta, envolvente, conversacional, com variação de ritmo.",
     "Imagine chegar a um lugar desconhecido e perceber que todos parecem saber algo que você ainda não descobriu. Foi assim que a jornada começou: com uma pergunta e uma escolha difícil."),
    ("m-humor-30", "Humor masculino", "Masculina adulta jovem; leve, timing cômico, sorriso vocal.",
     "Humor conversacional brasileiro, timing preciso, sem caricatura ou imitação de pessoa real.",
     "Eu tinha um plano perfeito. Tinha horário, lista, café e até uma planilha. Só esqueci de combinar com a realidade, que aparentemente não recebeu o convite."),
    ("f-humor-30", "Humor feminino", "Feminina adulta jovem; espontânea, irônica, ritmo ágil.",
     "Humor feminino adulto, espontâneo e expressivo, sem imitar celebridades ou pessoas reais.",
     "Eu disse que hoje ia resolver tudo. Aí abri o computador, respondi uma mensagem e, quando percebi, estava pesquisando como organizar melhor a minha lista de tarefas."),
    ("f-infantil-narradora", "Contadora infantil", "Feminina adulta; doce, clara, lúdica e tranquila.",
     "Narradora adulta para histórias infantis, acolhedora e imaginativa, sem infantilizar artificialmente.",
     "Naquela manhã, uma pequena estrela apareceu perto da janela. Nina fez um pedido em silêncio e descobriu que a maior aventura começava quando ela ajudava alguém."),
    ("c-personagem-ficticio-08", "Personagem infantil fictício", "Personagem sintético infantil fictício; leve, claro, sem imitar criança real.",
     "Voz de personagem infantil inteiramente fictício e sintético. Não imitar criança, ator ou pessoa real.",
     "Eu encontrei um mapa debaixo da árvore! Ele tem três desenhos, uma estrela e uma pista que parece levar até o lago. Vamos descobrir juntos?"),
    ("m-jovem-shorts-25", "Jovem para Shorts", "Masculina adulta jovem; energética, direta, ritmo rápido controlado.",
     "Narração curta para vídeos verticais, energia alta, articulação limpa, sem gritar.",
     "Você já reparou como uma pequena escolha pode mudar completamente o resultado? Em menos de um minuto, vou mostrar o detalhe que quase todo mundo deixa passar."),

    ("m-documentario-charon", "Documentário sério - Charon", "Masculina adulta madura; grave moderada, pausas deliberadas.",
     "Narração documental sóbria, precisa, com emoção contida e sem dramatização excessiva.",
     "Existem descobertas capazes de mudar para sempre a maneira como compreendemos o passado. Em 1947, nas proximidades do Mar Morto, uma descoberta extraordinária começaria a revelar segredos preservados durante quase dois mil anos. Em meio às montanhas áridas do deserto da Judeia, antigos manuscritos foram encontrados em cavernas. Seus fragmentos guardavam textos de importância extraordinária para a compreensão da história religiosa e da tradição bíblica. Mas aquela descoberta levantaria uma pergunta fascinante: como documentos tão antigos conseguiram atravessar tantos séculos escondidos do mundo? O que estava guardado naquelas cavernas era muito mais do que um conjunto de pergaminhos. Era uma janela para o passado."),

]


def _yaml_quote(value: str) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def init_voice_library(voice_root: Path) -> Path:
    root = Path(voice_root)
    root.mkdir(parents=True, exist_ok=True)
    (root / "samples").mkdir(exist_ok=True)
    catalog = ["schema_version: biblr.voice-library.v1", "language: pt-BR", "profiles:"]
    for profile_id, name, style, direction, sample in PROFILES:
        with pinned_directory(root) as library:
            library.ensure_directory(profile_id)
        folder = root / profile_id
        ficha = {
            "schema_version": "biblr.voice-profile.v1",
            "id": profile_id, "name": name, "language": "pt-BR",
            "style": style, "direction": direction,
            "sample_text": sample,
            "winner": None, "reference_audio": None,
            "provider_overrides": {
                "gemini": {"voice_name": ""},
                "fish": {"reference_id": ""},
                "elevenlabs": {"voice_id": ""},
            },
            "rights": {"source_type": "synthetic_or_licensed", "confirmed": False, "evidence": ""},
            "audit": {"naturalness_ptbr": None, "emotion": None, "style_match": None,
                      "audio_cleanliness": None, "reviewer": None, "notes": ""},
            "linked_channels": [],
        }
        with pinned_directory(folder) as directory, directory.lock(".fichas.lock"):
            _recover_voice_cards(directory)
            directory.ensure_directory("amostras")
            if directory.check("referencia.txt") is None:
                directory.replace("referencia.txt", b"")
            if directory.check("ficha.json") is None:
                if directory.check("ficha.yaml") is not None:
                    raise ValueError("ficha JSON ausente; preserve a ficha YAML e revise o perfil")
                ficha["audits"] = {}
                _commit_voice_cards(directory, [None, None], ficha)
            elif directory.check("ficha.yaml") is None:
                profile, before = _read_profile_cards(directory, profile_id)
                _commit_voice_cards(directory, before, profile)
        catalog.append(f"  - id: {_yaml_quote(profile_id)}")
        catalog.append(f"    name: {_yaml_quote(name)}")
        catalog.append(f"    folder: {_yaml_quote(profile_id)}")
        catalog.append(f"    style: {_yaml_quote(style)}")
    if not (root / "catalogo.yaml").exists():
        (root / "catalogo.yaml").write_text("\n".join(catalog) + "\n", encoding="utf-8")
    readme = """# Biblioteca de vozes Biblr

Biblioteca local de perfis de voz PT-BR. Cada perfil contém `ficha.json`,
`referencia.txt` e `amostras/`. O áudio de referência só é criado após seleção
explícita e confirmação de direitos/licença.

## Regras
- Nunca clonar, imitar ou representar uma pessoa real sem autorização documentada.
- Voz de personagem infantil deve ser inteiramente fictícia; não usar áudio de criança real como molde.
- Confira licença, retenção de dados e uso comercial de cada provedor.
- O agente pode pontuar amostras, mas a seleção final exige escuta/revisão humana.
- Não considerar estimativas de custo como cobrança confirmada.
- Não enviar chaves para o Git; use variáveis de ambiente.

## Provedores
Configure `config/voices.toml` a partir de `config/voices.example.toml`.
A unidade da tarifa depende do provedor. Use o template e confirme a tabela
vigente antes de planejar. O transporte remoto permanece bloqueado.

## Fluxo
1. `python scripts/vbp.py voice init`
2. Configure os provedores, suas tarifas e vínculos por perfil.
3. `python scripts/vbp.py voice benchmark` para obter o plano offline.
4. Escute as capturas autorizadas e registre as notas com `voice score`.
5. Use `voice select` para registrar a referência revisada. A confirmação de direitos exige revisão separada.

A biblioteca é local ao workspace e não deve conter chaves, contratos privados ou
áudios sem autorização. Para comparar 10 perfis x 3 provedores, o limite padrão
é 30 chamadas por lote; a execução é sequencial e interrompe ao atingir o teto.
"""
    if not (root / "README.md").exists():
        (root / "README.md").write_text(readme, encoding="utf-8")
    return root


def _provider_config_path(root: Path) -> Path:
    path = root / "config" / "voices.toml"
    return path if path.exists() else root / "config" / "voices.example.toml"


def _provider_config_revision() -> tuple:
    path = _provider_config_path(ROOT)
    try:
        info = path.stat()
    except FileNotFoundError:
        return (path,)
    return (path, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _load_provider_config(root: Path) -> dict:
    import tomllib

    return tomllib.loads(_provider_config_path(root).read_text(encoding="utf-8"))


CARD_NAMES = ("ficha.json", "ficha.yaml")
CARD_TRANSACTION = ".fichas-pending.json"


def _decode_voice_card(data: bytes) -> dict:
    def unique_fields(pairs: list[tuple[str, Any]]) -> dict:
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("ficha de voz contém campos duplicados")
        return fields

    card = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    if not isinstance(card, dict):
        raise ValueError("ficha de voz deve conter um objeto JSON")
    return card


def _voice_folder(root: Path, profile_id: str) -> Path:
    if not profile_id or not all(ch.isalnum() or ch in "-_" for ch in profile_id):
        raise ValueError("ID de perfil de voz inválido")
    if profile_id.casefold() == CHARON_PROFILE and profile_id != CHARON_PROFILE:
        raise ValueError("use o ID canônico do perfil Charon")
    return Path(root) / profile_id


def _decode_profile(data: bytes | None, profile_id: str) -> dict:
    if data is None:
        raise FileNotFoundError(f"perfil de voz não encontrado: {profile_id}; execute voice init")
    profile = _decode_voice_card(data)
    if "id" in profile and profile["id"] != profile_id:
        raise ValueError("ID da ficha diverge do perfil solicitado")
    return profile


def _read_profile_cards(directory: LocalDirectory, profile_id: str) -> tuple[dict, list[bytes | None]]:
    cards = [directory.read(name) for name in CARD_NAMES]
    profile = _decode_profile(cards[0], profile_id)
    # Legacy profiles use JSON as the source of truth; older tools may have
    # left an outdated YAML mirror. Charon already required matching cards.
    if profile_id == CHARON_PROFILE and cards[1] is not None and json.dumps(profile, sort_keys=True) != json.dumps(
        _decode_voice_card(cards[1]), sort_keys=True,
    ):
        raise ValueError("fichas de voz divergentes")
    return profile, cards


def _profile(root: Path, profile_id: str) -> dict:
    with pinned_directory(_voice_folder(root, profile_id)) as directory:
        if directory.check(CARD_TRANSACTION) is not None:
            raise ValueError("fichas de voz com atualização interrompida; recupere antes de usar")
        profile, _ = _read_profile_cards(directory, profile_id)
        if directory.check(CARD_TRANSACTION) is not None:
            raise ValueError("fichas de voz em atualização; tente novamente")
        return profile


def _card_digest(data: bytes | None) -> str | None:
    return hashlib.sha256(data).hexdigest() if data is not None else None


def _recover_voice_cards(directory: LocalDirectory) -> None:
    pending = directory.read(CARD_TRANSACTION)
    if pending is None:
        return
    transaction = _decode_voice_card(pending)
    after, before = transaction.get("after"), transaction.get("before")
    if not isinstance(after, str) or not isinstance(before, list) or len(before) != len(CARD_NAMES):
        raise ValueError("registro de recuperação das fichas inválido")
    content = after.encode("utf-8")
    profile_id = directory.path.name
    profile = _decode_profile(content, profile_id)
    digest = _card_digest(content)
    current_cards = [directory.read(name) for name in CARD_NAMES]
    current = [_card_digest(card) for card in current_cards]
    if any(actual not in (previous, digest) for actual, previous in zip(current, before)):
        raise ValueError("não é seguro recuperar fichas alteradas fora da transação")
    assets = transaction.get("assets", {})
    if not isinstance(assets, dict) or set(assets) - {"referencia.wav", "referencia.txt"}:
        raise ValueError("registro de recuperação de referência inválido")
    if profile_id.casefold() == CHARON_PROFILE.casefold():
        if assets:
            raise ValueError("conflito: journal não pode publicar WAV ou transcrição canônicos do Charon")
        rights = profile.get("rights")
        if isinstance(rights, dict) and rights.get("confirmed") is True:
            for old, actual in zip(current_cards, current):
                if actual != digest and (old is None or _decode_voice_card(old).get("rights") != rights):
                    raise ValueError("conflito: journal não pode promover ou substituir direitos do Charon")
        if profile.get("reference_audio") not in (None, "referencia.wav"):
            raise ValueError("conflito: journal aponta para referência não canônica do Charon")
        seal = profile.get("reference_sha256")
        if seal is not None and (
            seal != CHARON_REFERENCE_SHA256
            or _card_digest(directory.read("referencia.wav", limit=30_000_000)) != seal
        ):
            raise ValueError("conflito: referência canônica do Charon ausente ou divergente")
    pending_assets = {}
    for name, asset in assets.items():
        if (not isinstance(asset, dict) or "before" not in asset
                or not isinstance(asset.get("after"), str)):
            raise ValueError("registro de recuperação de referência inválido")
        data = base64.b64decode(asset["after"], validate=True)
        actual = _card_digest(directory.read(name, limit=30_000_000))
        desired = _card_digest(data)
        if actual not in (asset["before"], desired):
            raise ValueError("referência alterada fora da transação")
        if actual != desired:
            pending_assets[name] = data
    for name, data in pending_assets.items():
        directory.replace(name, data)
    for name, actual in zip(CARD_NAMES, current):
        if actual != digest:
            directory.replace(name, content)
    directory.unlink(CARD_TRANSACTION)


def _commit_voice_cards(directory: LocalDirectory, before: list[bytes | None], profile: dict,
                        assets: dict[str, bytes] | None = None) -> None:
    if [directory.read(name) for name in CARD_NAMES] != before:
        raise ValueError("fichas mudaram durante a edição; tente novamente")
    # Include an edit nonce so an A → B → A edit cannot resurrect a prepared context.
    if before[0] is not None and profile != _decode_voice_card(before[0]):
        from uuid import uuid4
        profile["revision"] = uuid4().hex
    content = json.dumps(profile, ensure_ascii=False, indent=2)
    transaction = {"before": [_card_digest(card) for card in before], "after": content}
    if assets:
        if directory.path.name.casefold() == CHARON_PROFILE.casefold():
            raise ValueError("conflito: journal não pode publicar WAV ou transcrição canônicos do Charon")
        transaction["assets"] = {
            name: {"before": _card_digest(directory.read(name, limit=30_000_000)),
                   "after": base64.b64encode(data).decode("ascii")}
            for name, data in assets.items()
        }
    directory.replace(CARD_TRANSACTION, json.dumps(transaction, ensure_ascii=False).encode("utf-8"))
    _recover_voice_cards(directory)


@contextmanager
def _edit_voice_profile(root: Path, profile_id: str, *, assets: dict[str, bytes] | None = None):
    with pinned_directory(_voice_folder(root, profile_id)) as directory, directory.lock(".fichas.lock"):
        _recover_voice_cards(directory)
        profile, before = _read_profile_cards(directory, profile_id)
        yield profile, directory
        _commit_voice_cards(directory, before, profile, assets)


def _estimate_job_cost(text: str, settings: dict) -> float:
    """Estimate provider cost using the configured billing unit.

    `audio_seconds` is used for Gemini TTS: estimate duration from word count
    and speech rate, then add the text-token component when configured.
    """
    valid_before = settings.get("pricing_valid_before")
    if valid_before is not None:
        try:
            deadline = date.fromisoformat(valid_before)
        except (TypeError, ValueError):
            raise ValueError("pricing_valid_before deve ser uma data YYYY-MM-DD entre aspas") from None
        if datetime.now(timezone.utc).date() >= deadline:
            raise ValueError("tarifa expirada; confirme a tabela vigente antes de planejar")
    unit = settings.get("pricing_unit", "characters")
    if unit == "audio_seconds":
        per_10_seconds = float(settings.get("estimated_usd_per_10_seconds", 0) or 0)
        words_per_minute = float(settings.get("estimated_words_per_minute", 150) or 0)
        text_token_rate = float(settings.get("estimated_usd_per_1m_text_tokens", 0) or 0)
        if (not math.isfinite(per_10_seconds) or per_10_seconds <= 0
                or not math.isfinite(words_per_minute) or words_per_minute <= 0
                or not math.isfinite(text_token_rate) or text_token_rate < 0):
            raise ValueError("preço/unidade de áudio inválido para estimativa")
        estimated_seconds = max(1.0, len(text.split()) / words_per_minute * 60.0)
        estimated_text_tokens = max(1, math.ceil(len(text) / 4))
        return (estimated_seconds / 10.0) * per_10_seconds + (
            estimated_text_tokens / 1_000_000.0
        ) * text_token_rate
    if unit not in {"characters", "utf8_bytes"}:
        raise ValueError(f"pricing_unit inválida: {unit}")
    rate = float(settings.get("estimated_usd_per_1k_units", 0) or 0)
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("preço por 1.000 unidades não configurado")
    units = len(text.encode("utf-8")) if unit == "utf8_bytes" else len(text)
    return units * rate / 1000.0


class TTSProductionBlocked(RuntimeError):
    """A live narration request has no production authorization."""


def _require_remote_transport() -> None:
    raise TTSProductionBlocked("TTS remoto do Voice Lab bloqueado: produção não autorizada")


def _http(url: str, headers: dict, body: bytes, timeout: int = 120, max_bytes: int = 30_000_000) -> bytes:
    _require_remote_transport()
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = response.read(max_bytes + 1)
            if len(data) > max_bytes:
                raise RuntimeError("resposta de áudio excedeu 30 MB")
            return data
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"provedor TTS retornou HTTP {exc.code}") from None


def _gemini(text: str, style: str, config: dict, key: str) -> tuple[bytes, str]:
    model = config.get("model", "gemini-3.8-flash-tts")
    voice = config.get("voice_name", "Kore")
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    body = {
        "model": model,
        "input": [{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{"type": "speech_metadata", "style": style}],
            }],
        }],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    raw = _http(url, {"Content-Type": "application/json", "x-goog-api-key": key},
                json.dumps(body).encode("utf-8"))
    payload = json.loads(raw.decode("utf-8"))
    audio = None
    for step in payload.get("steps", []):
        if step.get("type") == "model_output":
            for item in step.get("content", []):
                if item.get("type") == "audio" and item.get("data"):
                    audio = item
                    break
        if audio:
            break
    if not audio and payload.get("output_audio", {}).get("data"):
        audio = payload["output_audio"]
    if not audio:
        raise RuntimeError("Gemini Interactions não retornou bloco de áudio")
    return base64.b64decode(audio["data"]), audio.get("mime_type", "audio/wav")


def _fish(text: str, config: dict, key: str) -> tuple[bytes, str]:
    body = {"text": text, "format": config.get("format", "mp3")}
    if config.get("reference_id"):
        body["reference_id"] = config["reference_id"]
    if config.get("language_code"):
        body["language"] = config["language_code"]
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
               "model": config.get("model", "drama-3")}
    data = _http("https://api.fish.audio/v1/tts", headers, json.dumps(body).encode("utf-8"))
    if len(data) < 4 or not (data.startswith(b"ID3") or data[0] == 0xff and data[1] & 0xe0 == 0xe0):
        raise RuntimeError("Fish Audio retornou conteúdo que não é MP3")
    return data, "audio/mpeg"


def _elevenlabs(text: str, config: dict, key: str) -> tuple[bytes, str]:
    voice_id = str(config.get("voice_id", "")).strip()
    if not voice_id:
        raise ValueError("ElevenLabs exige voice_id em config/voices.toml")
    model = config.get("model", "eleven_v4")
    output = config.get("output_format", "mp3_44100_128")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voice_id)}?output_format={urllib.parse.quote(output)}"
    body = {"text": text, "model_id": model}
    language_code = str(config.get("language_code", "")).strip()
    if language_code:
        body["language_code"] = language_code
    return _http(url, {"xi-api-key": key, "Content-Type": "application/json"},
                 json.dumps(body).encode("utf-8")), "audio/mpeg"


def _azure(text: str, settings: dict, key: str) -> tuple[bytes, str]:
    from xml.sax.saxutils import escape

    voice = PROVIDERS["azure"].validate("azure", settings)
    if not text.strip() or len(text) > 5000:
        raise ValueError("texto Azure vazio ou acima de 5.000 caracteres")
    ssml = (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="pt-BR">'
            f'<voice name="{voice}">{escape(text)}</voice></speak>')
    data = _http(
        f"https://{settings['region']}.tts.speech.microsoft.com/cognitiveservices/v1",
        {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
         "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm", "User-Agent": "Biblr"},
        ssml.encode("utf-8"))
    if len(data) <= 44 or not data.startswith(b"RIFF"):
        raise RuntimeError("Azure retornou áudio WAV inválido")
    return data, "audio/wav"


def _google_cloud(text: str, settings: dict) -> tuple[bytes, str]:
    # Block before loading the optional SDK or resolving ADC.
    _require_remote_transport()
    PROVIDERS["google_cloud"].validate("google_cloud", settings)
    if not text.strip() or len(text.encode("utf-8")) > 5000:
        raise ValueError("texto Chirp excede o limite de 5.000 bytes ou está vazio")
    try:
        from google.cloud import texttospeech
    except ImportError:
        raise RuntimeError("instale o extra voz-google-cloud para usar ADC") from None

    try:
        client = texttospeech.TextToSpeechClient(
            transport="rest", client_options={"api_endpoint": "texttospeech.googleapis.com"},
        )
        response = client.synthesize_speech(
            request={
                "input": {"text": text},
                "voice": {"language_code": "pt-BR", "name": settings["voice_name"]},
                "audio_config": {"audio_encoding": texttospeech.AudioEncoding.LINEAR16},
            },
            retry=None, timeout=30,
        )
        data = response.audio_content
    except Exception:
        raise RuntimeError("Google Cloud TTS: falha de ADC, autenticação ou requisição") from None
    if not isinstance(data, bytes) or not 44 < len(data) <= 30_000_000 or not data.startswith(b"RIFF"):
        raise RuntimeError("Google Cloud TTS retornou áudio LINEAR16 inválido")
    return data, "audio/wav"


def _validate_wav(path: Path) -> None:
    try:
        with wave.open(str(path), "rb") as wf:
            if wf.getnframes() <= 0 or wf.getframerate() <= 0 or wf.getnchannels() not in (1, 2):
                raise ValueError("WAV sem frames ou parâmetros de áudio válidos")
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"arquivo WAV inválido: {path.name}") from exc


def _write_gemini_wav(data: bytes, target: Path) -> None:
    if data[:4] == b"RIFF":
        target.write_bytes(data)
        return
    # Gemini PCM output fallback: mono 24 kHz, signed 16-bit.
    with wave.open(str(target), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(data)


def generate_samples(voice_root: Path, profile_ids: list[str], providers: list[str],
                     max_cost_usd: float, max_calls: int = 30, dry_run: bool = True) -> dict:
    if not math.isfinite(max_cost_usd) or max_cost_usd <= 0 or max_calls < 1 or max_calls > 30:
        raise ValueError("limites inválidos: max_cost_usd finito > 0 e max_calls entre 1 e 30")
    if not dry_run:
        _require_remote_transport()
    profile_ids = list(dict.fromkeys(profile_ids))
    providers = list(dict.fromkeys(providers))
    cfg = _load_provider_config(ROOT)
    provider_cfg = cfg.get("providers", {})
    root = Path(voice_root)
    if not (root / "catalogo.yaml").exists():
        init_voice_library(root)
    estimate = 0.0
    jobs = []
    for profile_id in profile_ids:
        profile = _profile(root, profile_id)
        for provider in providers:
            if provider not in PROVIDERS:
                raise ValueError(f"provedor desconhecido: {provider}")
            settings = dict(provider_cfg.get(provider, {}))
            profile_overrides = profile.get("provider_overrides", {}).get(provider, {})
            if provider in NEW_PROVIDERS:
                profile_overrides = {key: value for key, value in profile_overrides.items()
                                     if key in _provider_override_fields(provider)}
            settings.update({key: value for key, value in profile_overrides.items() if value not in (None, "")})
            if not settings.get("enabled", False):
                raise ValueError(f"provedor {provider} não habilitado em config/voices.toml")
            text_to_generate = profile["sample_text"]
            try:
                job_cost = estimate_selected_voice_cost(text_to_generate, {"provider": provider, "settings": settings})
            except ValueError as exc:
                raise ValueError(f"preço de {provider} não configurado ou inválido; geração bloqueada: {exc}") from exc
            estimate += job_cost
            jobs.append((profile, provider, settings, job_cost))
    if len(profile_ids) > 1:
        for provider in providers:
            key = PROVIDERS[provider].binding
            bound = []
            for profile_id in profile_ids:
                profile = _profile(root, profile_id)
                value = profile.get("provider_overrides", {}).get(provider, {}).get(key, "")
                if not value:
                    raise ValueError(f"lote com vários perfis exige voice bind individual: {profile_id}/{provider}")
                bound.append(value)
            if len(set(bound)) != len(bound):
                raise ValueError(f"{provider}: perfis diferentes estão vinculados à mesma voz; configure IDs distintos")
    if len(jobs) > max_calls:
        raise ValueError(f"lote teria {len(jobs)} chamadas; limite atual é {max_calls}")
    if estimate > max_cost_usd:
        raise ValueError(f"custo estimado US${estimate:.4f} excede o teto US${max_cost_usd:.2f}")
    if dry_run:
        return {"status": "DRY_RUN", "calls_planned": len(jobs), "estimated_cost_usd": round(estimate, 6),
                "max_cost_usd": max_cost_usd, "profiles": profile_ids, "providers": providers}
    completed = []
    spent_estimate = 0.0
    for profile, provider, settings, job_cost in jobs:
        spec = PROVIDERS[provider]
        env_name = settings.get("api_key_env", spec.key_env or "")
        text = profile["sample_text"]
        data, mime = synthesize_selected_voice(text, {
            "provider": provider, "settings": settings, "style": profile["direction"],
            "api_key": os.environ.get(env_name, ""),
        })
        ext = spec.extension
        folder = root / profile["id"] / "amostras"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{provider}{ext}"
        tmp = target.with_suffix(target.suffix + ".tmp")
        try:
            if provider == "gemini":
                _write_gemini_wav(data, tmp)
                _validate_wav(tmp)
            else:
                tmp.write_bytes(data)
            tmp.replace(target)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
        sidecar = {
            "profile_id": profile["id"], "provider": provider, "model": settings.get("model"),
            "generated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
            "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "style_direction": profile["direction"],
            "audio_sha256": sha256_file(target), "mime_type": mime,
            "estimated_cost_usd": round(job_cost, 6), "cost_confirmed": False,
        }
        target.with_suffix(target.suffix + ".json").write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
        completed.append({"profile_id": profile["id"], "provider": provider, "file": str(target),
                          "estimated_cost_usd": round(job_cost, 6)})
        spent_estimate += job_cost
    return {"status": "PASS", "calls_completed": len(completed), "estimated_cost_usd": round(spent_estimate, 6),
            "cost_confirmed": False, "samples": completed}


def _nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_data_processing_acknowledgment(profile: dict, provider: str) -> None:
    """Validate provider data-processing acknowledgment independently of voice rights.

    The acknowledgment records the operator's acceptance of provider terms. It is
    not a license, permission, or proof of rights to use a voice.
    """
    if provider in NEW_PROVIDERS:
        acknowledgment = profile.get("data_processing_acknowledgment")
        if (not isinstance(acknowledgment, dict) or acknowledgment.get("provider") != provider
                or acknowledgment.get("accepted") is not True
                or not _nonempty_text(acknowledgment.get("accepted_by"))
                or not _nonempty_text(acknowledgment.get("accepted_at"))):
            raise ValueError(f"{provider}: aceite de processamento de dados ausente")
        return
    if provider != "gemini":
        return
    acknowledgment = profile.get("data_processing_acknowledgment") or {}
    if (not isinstance(acknowledgment, dict)
            or acknowledgment.get("provider") != "google_gemini_api"
            or acknowledgment.get("service_tier") != "free_tier"
            or acknowledgment.get("accepted") is not True
            or not _nonempty_text(acknowledgment.get("accepted_by"))
            or not _nonempty_text(acknowledgment.get("accepted_at"))):
        raise ValueError(
            "aceite das condições de tratamento de dados do Gemini Free Tier "
            "não foi registrado; isso é separado dos direitos da voz"
        )


def _validate_voice_rights(profile: dict) -> None:
    """Require independent evidence and reviewer for production voice rights."""
    rights = profile.get("rights") or {}
    if (not isinstance(rights, dict) or rights.get("confirmed") is not True
            or rights.get("status") in ("pending_verification", "revoked")
            or not _nonempty_text(rights.get("evidence"))
            or not _nonempty_text(rights.get("reviewer"))):
        raise ValueError("direitos da voz não foram confirmados com evidência e revisor")


def _charon_authorization(profile: dict, voice: str, model: str, reference_sha256: str) -> dict:
    """Read an owner-pinned review from the configuration trust boundary."""
    configured = _load_provider_config(ROOT).get("charon_authorization")
    if not isinstance(configured, dict) or configured.get("status") != "approved":
        raise ValueError("direitos Charon sem aprovação humana ativa")
    pin = configured.get("sha256")
    if not isinstance(pin, str) or not re.fullmatch(r"[a-f0-9]{64}", pin):
        raise ValueError("pin de aprovação humana Charon inválido")
    try:
        with pinned_directory(ROOT / "config" / "charon-authorizations") as directory:
            record = directory.read(pin + ".json", limit=65_536)
            if record is None or _card_digest(record) != pin:
                raise ValueError("registro de aprovação humana Charon ausente ou divergente")
            approval = _decode_voice_card(record)
            evidence_pin = approval.get("evidence_sha256")
            if not isinstance(evidence_pin, str) or not re.fullmatch(r"[a-f0-9]{64}", evidence_pin):
                raise ValueError("digest de evidência da aprovação Charon inválido")
            evidence = directory.read(evidence_pin + ".evidence", limit=2_000_000)
            if not evidence or _card_digest(evidence) != evidence_pin:
                raise ValueError("evidência da aprovação Charon ausente ou divergente")
    except FileNotFoundError:
        raise ValueError("direitos Charon sem registro de aprovação acessível") from None

    scope = {"profile": CHARON_PROFILE, "provider": "gemini", "voice": voice,
             "model": model, "reference_sha256": reference_sha256, "purpose": "episode_narration"}
    if any(approval.get(key) != value for key, value in scope.items()):
        raise ValueError("aprovação humana Charon incompatível com voz, modelo, referência ou finalidade")
    route = approval.get("route", "agent-platform")
    if route not in ("agent-platform", "developer-free"):
        raise ValueError("rota Charon da aprovação inválida")
    reviewer = approval.get("reviewer")
    if (not _nonempty_text(reviewer) or reviewer != profile["rights"]["reviewer"]
            or not _nonempty_text(approval.get("evidence_reference"))):
        raise ValueError("identidade ou referência documental da aprovação Charon inválida")
    try:
        approved_at = datetime.fromisoformat(approval["approved_at"])
        expires_at = datetime.fromisoformat(approval["expires_at"])
        now = datetime.now(timezone.utc)
        if approved_at.utcoffset() is None or expires_at.utcoffset() is None or not approved_at <= now < expires_at:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("aprovação humana Charon fora da vigência") from None
    contents = approval.get("text_sha256")
    if (not isinstance(contents, list) or not contents or any(
            not isinstance(item, str) or not re.fullmatch(r"[a-f0-9]{64}", item) for item in contents)):
        raise ValueError("aprovação humana Charon sem escopo de conteúdo válido")
    require_charon_decision(pin, reviewer)
    authorized = {"sha256": pin, "reviewer": reviewer, "text_sha256": frozenset(contents)}
    if route == "developer-free":
        authorized["route"] = route
    return authorized


def inspect_charon_reference(voice_root: Path, profile: dict | None = None) -> dict:
    """Read the recovered Charon reference without changing approval or workspace state."""
    folder = _voice_folder(voice_root, CHARON_PROFILE)
    if not folder.is_dir():
        raise ValueError("pasta original Charon ausente ou fora da biblioteca")

    with pinned_directory(folder) as directory:
        if directory.check(CARD_TRANSACTION) is not None:
            raise ValueError("fichas Charon com atualização pendente")
        originals = {}
        for name in (*CARD_NAMES, "referencia.wav", "referencia.txt"):
            data = directory.read(name)
            if data is None:
                raise ValueError(f"{name} ausente ou redirecionado")
            originals[name] = data
        if directory.check(CARD_TRANSACTION) is not None:
            raise ValueError("fichas Charon em atualização; tente novamente")

    try:
        current = _decode_voice_card(originals["ficha.json"])
        mirror = _decode_voice_card(originals["ficha.yaml"])
    except (ValueError, UnicodeError):
        raise ValueError("fichas Charon inválidas no formato JSON do Voice Lab") from None
    serialized = json.dumps(current, sort_keys=True)
    if (serialized != json.dumps(mirror, sort_keys=True)
            or (profile is not None and serialized != json.dumps(profile, sort_keys=True))):
        raise ValueError("fichas Charon divergentes")
    if (current.get("id") != CHARON_PROFILE or current.get("winner") != "gemini"
            or current.get("reference_audio") != "referencia.wav"):
        raise ValueError("ficha Charon incompleta ou referência fora do caminho esperado")

    digest = _card_digest(originals["referencia.wav"])
    if digest != CHARON_REFERENCE_SHA256:
        raise ValueError("SHA-256 da referência Charon diverge do original registrado")
    selection_seal = current.get("reference_sha256")
    if selection_seal is not None and selection_seal != digest:
        raise ValueError("SHA-256 da ficha Charon diverge da referência")

    try:
        if not originals["referencia.txt"].decode("utf-8-sig").strip():
            raise ValueError("transcrição Charon vazia")
    except UnicodeError:
        raise ValueError("transcrição Charon deve usar UTF-8") from None

    try:
        with wave.open(io.BytesIO(originals["referencia.wav"]), "rb") as wav:
            frames = wav.getnframes()
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 3, 48000):
                raise ValueError("referência Charon precisa de PCM24 mono a 48 kHz")
            duration = frames / wav.getframerate()
            if abs(duration - 18.74) > 0.05 or len(wav.readframes(frames)) != frames * 3:
                raise ValueError("referência Charon truncada ou com duração divergente")
    except (wave.Error, EOFError):
        raise ValueError("WAV Charon inválido; WAV PCM extensível requer Python 3.12+") from None
    return {
        "profile": CHARON_PROFILE, "status": "PASS", "reference_sha256": digest,
        "selection_seal": "PASS" if selection_seal else "NOT_RUN",
        "files_sha256": {name: _card_digest(originals[name]) for name in (*CARD_NAMES, "referencia.txt")},
        "channels": 1, "sample_rate_hz": 48000, "bits_per_sample": 24,
        "duration_seconds": round(duration, 4),
    }


def prepare_selected_voice(voice_root: Path, profile_id: str, provider: str) -> dict:
    root = Path(voice_root).resolve()
    return _prepare_voice(root, profile_id, provider, _profile(root, profile_id))


def _prepare_voice(root: Path, profile_id: str, provider: str, profile: dict) -> dict:
    """Load a selected, audited production voice after independent compliance gates.

    Provider data-processing acknowledgment and voice usage rights are separate
    requirements. Acknowledging Gemini Free Tier terms never confirms voice rights.
    API keys stay in memory and are never serialized. Missing keys are tolerated here so cached scene audio can be reused.
    """
    if provider not in PROVIDERS:
        raise ValueError("provedor TTS não suportado na produção")
    if profile_id == CHARON_PROFILE and provider != "gemini":
        raise ValueError("o perfil Charon exige Gemini")

    if profile.get("winner") != provider:
        raise ValueError(f"perfil {profile_id} ainda não selecionou {provider} como voz vencedora")

    _validate_data_processing_acknowledgment(profile, provider)
    _validate_voice_rights(profile)

    reference = profile.get("reference_audio")
    if not isinstance(reference, str) or not reference.strip():
        raise ValueError("áudio de referência selecionado não existe; refaça a seleção da voz")
    profile_dir = (root / profile_id).resolve()
    reference_path = Path(reference)
    resolved_reference = (profile_dir / reference_path).resolve()
    if reference_path.is_absolute() or not resolved_reference.is_relative_to(profile_dir):
        raise ValueError("áudio de referência deve ficar dentro da pasta do perfil")
    if not resolved_reference.is_file():
        raise ValueError("áudio de referência selecionado não existe; refaça a seleção da voz")

    selected_hash = profile.get("reference_sha256")
    if (not isinstance(selected_hash, str) or len(selected_hash) != 64
            or any(char not in "0123456789abcdef" for char in selected_hash)):
        raise ValueError("referência sem SHA-256 de seleção válido; revise e selecione novamente a referência")
    if profile_id == CHARON_PROFILE:
        reference_hash = inspect_charon_reference(root, profile)["reference_sha256"]
    else:
        reference_hash = sha256_file(resolved_reference)
    if reference_hash != selected_hash:
        raise ValueError("SHA-256 da referência diverge da seleção; áudio alterado ou substituído")

    audits = profile.get("audits")
    audit = audits.get(provider) if isinstance(audits, dict) else None
    required_scores = ("naturalness_ptbr", "emotion", "style_match", "audio_cleanliness")
    if not isinstance(audit, dict) or not _nonempty_text(audit.get("reviewer")) or any(
        isinstance(audit.get(key), bool) or not isinstance(audit.get(key), int) or not 1 <= audit[key] <= 5
        for key in required_scores
    ):
        raise ValueError("voz sem auditoria auditiva completa")

    if profile_id == CHARON_PROFILE and audit.get("reference_sha256") != reference_hash:
        raise ValueError("auditoria Charon não está vinculada ao SHA-256 da referência original")

    config_revision = _provider_config_revision()
    settings = _effective_settings(profile, provider)
    spec = PROVIDERS[provider]
    voice = spec.validate(provider, settings)
    if provider == "gemini" and profile_id == CHARON_PROFILE and (
        voice != "Charon" or settings.get("model") != CHARON_MODEL
    ):
        raise ValueError("perfil Charon exige vínculo efetivo com Charon e o modelo registrado")
    if provider in NEW_PROVIDERS or profile_id == DOCUMENTARY_PROFILE:
        identity = effective_identity(provider, settings)
        rights = profile["rights"]
        if (audit.get("reference_sha256") != reference_hash or audit.get("binding") != identity
                or rights.get("binding") != identity or rights.get("reference_sha256") != reference_hash):
            raise ValueError("referência, direitos ou auditoria não correspondem ao vínculo atual")
        origin = audit.get("capture_origin")
        if provider in NEW_PROVIDERS and (not isinstance(origin, dict)
                                          or origin.get("status") != "verified_external"
                                          or origin.get("identity") != identity
                                          or origin.get("audio_sha256") != reference_hash
                                          or rights.get("capture_origin") != origin):
            raise ValueError("amostra sem procedência registrada; refaça a auditoria e a seleção")
        if provider in NEW_PROVIDERS:
            _capture_trust(root, origin["receipt_sha256"], origin["capture_id"], reference_hash,
                           identity, expected_origin=origin)
        if provider == "fish" and not _nonempty_text(rights.get("consent_evidence")):
            raise ValueError("Fish Audio exige evidência de consentimento da voz vinculada")

    authorization = None
    if profile_id == CHARON_PROFILE:
        authorization = _charon_authorization(profile, voice, settings["model"], reference_hash)
    if config_revision != _provider_config_revision():
        raise ValueError("configuração de voz mudou durante a preparação")
    env_name = str(settings.get("api_key_env", spec.key_env or "")).strip() if spec.key_env else ""
    api_key = os.environ.get(env_name, "").strip() if env_name and profile_id != CHARON_PROFILE else ""
    version = hashlib.sha256(json.dumps(profile, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"profile_id": profile_id, "provider": provider, "settings": settings,
            "voice_root": root, "profile_version": version, "config_revision": config_revision,
            "charon_authorization": authorization,
            "style": str(profile.get("direction", "")), "api_key": api_key,
            "api_key_env": env_name, "reference_sha256": reference_hash, spec.binding: voice}


def _provider_override_fields(provider: str) -> set[str]:
    return {PROVIDERS[provider].binding, "model", "language_code", "format", "speaking_rate"}


def _effective_settings(profile: dict, provider: str, *, require_enabled: bool = True) -> dict:
    config = _load_provider_config(ROOT)
    settings = dict((config.get("providers") or {}).get(provider) or {})
    overrides = (profile.get("provider_overrides") or {}).get(provider) or {}
    if provider in NEW_PROVIDERS:
        allowed = _provider_override_fields(provider)
        overrides = {key: value for key, value in overrides.items() if key in allowed}
    settings.update({key: value for key, value in overrides.items() if value not in (None, "")})
    if require_enabled and settings.get("enabled") is not True:
        raise ValueError(f"{provider} está desabilitado em config/voices.toml")
    return settings


def is_charon_developer_free(context: dict) -> bool:
    approval = context.get("charon_authorization")
    return (context.get("provider") == "gemini" and context.get("profile_id") == CHARON_PROFILE
            and context.get("voice_name") == "Charon"
            and context.get("settings", {}).get("model") == CHARON_MODEL
            and isinstance(approval, dict) and approval.get("route") == "developer-free")


def estimate_selected_voice_cost(text: str, context: dict) -> float:
    """Return the configured estimate for one production scene."""
    provider, settings = context.get("provider"), context["settings"]
    if is_charon_developer_free(context):
        return 0.0
    if provider == "google_cloud":
        if not text.strip() or len(text.encode("utf-8")) > 5000:
            raise ValueError("texto Chirp excede o limite de 5.000 bytes ou está vazio")
        PROVIDERS[provider].validate(provider, settings)
    if provider == "fish":
        quote = fish_tariff(settings)
        return len(text.encode("utf-8")) * quote["estimated_usd_per_1k_units"] / 1000
    return _estimate_job_cost(text, settings)

FISH_PRICE_SOURCE = ("https://github.com/fishaudio/docs/blob/"
                     "5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/"
                     "developer-guide/models-pricing/pricing-and-rate-limits.mdx")
FISH_PRICE_VERSION = "fish-list-5e76ddb-2026-12"
FISH_PRICE_START = date(2026, 12, 11)
FISH_PRICE_END = date(2027, 1, 1)
FISH_PRICE_FLOORS = {"s3-pro": 0.015, "drama-3": 0.050}


def _fish_today() -> date:
    return datetime.now(timezone.utc).date()


def fish_tariff(settings: dict, *, today: date | None = None) -> dict:
    PROVIDERS["fish"].validate("fish", settings)
    model = settings["model"]
    tariffs = settings.get("tariffs")
    tariff = tariffs.get(model) if isinstance(tariffs, dict) else None
    if not isinstance(tariff, dict) or not tariff.get("pricing_valid_before") or model not in FISH_PRICE_FLOORS:
        raise ValueError("Fish Audio exige tarifa vigente cadastrada para o modelo efetivo")
    try:
        local_end = date.fromisoformat(tariff["pricing_valid_before"])
    except (ValueError, TypeError):
        raise ValueError("vigência local Fish inválida") from None
    today = today or _fish_today()
    end = min(local_end, FISH_PRICE_END)
    if today >= end:
        raise ValueError("tarifa Fish expirada; revise a tabela versionada")
    if today < FISH_PRICE_START or tariff.get("pricing_version") != FISH_PRICE_VERSION:
        raise ValueError("versão Fish sem vigência comprovada")
    if tariff.get("source") != FISH_PRICE_SOURCE:
        raise ValueError("origem da tarifa Fish não reconhecida")
    rate = tariff.get("estimated_usd_per_1k_units")
    if type(rate) not in (int, float) or not FISH_PRICE_FLOORS[model] <= rate <= 1000:
        raise ValueError("tarifa vigente Fish inválida ou inferior à tabela documentada")
    return {"model": model, "version": FISH_PRICE_VERSION, "source": FISH_PRICE_SOURCE,
            "valid_from": FISH_PRICE_START.isoformat(), "valid_before": end.isoformat(),
            "estimated_usd_per_1k_units": rate, "unit": "utf8_bytes", "currency": "USD"}


def confirm_fish_tariff(context: dict, expected: dict | None) -> None:
    if context.get("config_revision") != _provider_config_revision():
        raise ValueError("tabela Fish mudou durante a reserva")
    if fish_tariff(context["settings"]) != expected:
        raise ValueError("cotação Fish mudou durante a reserva")


@contextmanager
def current_voice(context: dict):
    root = context.get("voice_root")
    version = context.get("profile_version")
    if not isinstance(root, Path) or not version:
        raise TTSProductionBlocked("contexto de voz sem versão verificável")
    provider, profile_id = context["provider"], context["profile_id"]
    with ExitStack() as stack:
        try:
            directory = stack.enter_context(pinned_directory(_voice_folder(root, profile_id)))
            stack.enter_context(directory.lock(".fichas.lock"))
            if directory.check(CARD_TRANSACTION) is not None:
                raise ValueError("atualização de ficha interrompida")
            profile, _ = _read_profile_cards(directory, profile_id)
            current = _prepare_voice(root, profile_id, provider, profile)
            fields = ("profile_version", "config_revision", "settings", "reference_sha256", "charon_authorization")
            if any(context.get(field) != current[field] for field in fields):
                raise ValueError("ficha, configuração ou referência mudou")
        except (ValueError, OSError, RuntimeError) as exc:
            raise TTSProductionBlocked(f"contexto de voz invalidado: {exc}") from None
        yield current


def validate_charon_text(text: str, context: dict) -> None:
    authorization = context.get("charon_authorization")
    if authorization is not None and hashlib.sha256(text.encode("utf-8")).hexdigest() not in authorization["text_sha256"]:
        raise TTSProductionBlocked("texto fora do escopo da aprovação humana Charon")


def synthesize_selected_voice(text: str, context: dict) -> tuple[bytes, str]:
    """Revalidate the persisted approval under the profile lock before dispatch."""
    with current_voice(context) as current:
        validate_charon_text(text, current)
        if current["profile_id"] == CHARON_PROFILE:
            approval = current["charon_authorization"]
            operation = context.get("charon_operation_id")
            if operation is None:
                operation = hashlib.sha256(json.dumps(
                    [approval["sha256"], current["style"], text], ensure_ascii=False
                ).encode("utf-8")).hexdigest()
            request = CharonDispatch(
                operation, approval["sha256"], approval["reviewer"], current["provider"],
                current["voice_name"], current["settings"]["model"], current["reference_sha256"],
                "episode_narration", text, current["style"], approval.get("route"),
            )
            try:
                return dispatch_charon(request)
            except DispatchDenied as exc:
                raise TTSProductionBlocked(str(exc)) from None
        if current["provider"] == "fish":
            try:
                confirm_fish_tariff(current, context.get("reserved_tariff"))
            except ValueError as exc:
                raise TTSProductionBlocked(str(exc)) from None
        return _dispatch_voice(text, current)


def _dispatch_voice(text: str, context: dict) -> tuple[bytes, str]:
    if context.get("profile_id") == CHARON_PROFILE:
        raise TTSProductionBlocked("Charon exige despacho atômico pela autoridade")
    provider = context.get("provider")
    if provider not in PROVIDERS:
        raise ValueError("provedor TTS não suportado")
    settings = context["settings"]
    spec = PROVIDERS[provider]
    if provider == "fish":
        spec.validate(provider, settings)
    if spec.key_env is None:
        return _google_cloud(text, settings)
    key = context.get("api_key")
    if not key:
        raise RuntimeError(f"credencial de {provider} ausente")
    if provider == "gemini":
        return _gemini(text, str(context.get("style", "")), settings, key)
    adapter = {"elevenlabs": _elevenlabs, "fish": _fish, "azure": _azure}[provider]
    return adapter(text, settings, key)


def bind_provider_voice(voice_root: Path, profile_id: str, provider: str,
                        voice_id: str = "", voice_name: str = "") -> dict:
    if provider not in PROVIDERS:
        raise ValueError("provedor inválido")
    binding_key = PROVIDERS[provider].binding
    binding = voice_name.strip() if binding_key == "voice_name" else voice_id.strip()
    if not binding:
        raise ValueError(f"{provider} exige {binding_key}")
    root = Path(voice_root)
    with _edit_voice_profile(root, profile_id) as (profile, _):
        overrides = profile.setdefault("provider_overrides", {})
        overrides.setdefault(provider, {})
        new_binding = binding[:80 if binding_key == "voice_name" else 160]
        old_binding = str(overrides[provider].get(binding_key, ""))
        overrides[provider][binding_key] = new_binding
        if old_binding != new_binding:
            # A sample audit and rights selection belong to one exact provider voice.
            # Changing the binding invalidates them so an old approval cannot carry over.
            _archive_review(profile, provider)
            if profile_id != CHARON_PROFILE:
                profile["winner"] = None
                profile["reference_audio"] = None
            profile.pop("reference_sha256", None)
            profile["rights"] = {"source_type": "synthetic_or_licensed", "confirmed": False, "evidence": ""}
            profile.setdefault("audits", {}).pop(provider, None)
        return overrides[provider]


def _inspect_charon_audited_source(root: Path, profile: dict, provider: str,
                                   source_path: str | Path | None) -> tuple[Path, str]:
    """Charon is reviewed in place; provider samples cannot replace its original."""
    target = root.resolve() / CHARON_PROFILE / "referencia.wav"
    if provider != "gemini" or not source_path or Path(source_path).expanduser().resolve() != target:
        raise ValueError("Charon exige Gemini e --source apontando para a referencia.wav original em uso")
    return target, inspect_charon_reference(root, profile)["reference_sha256"]


def _archive_review(profile: dict, provider: str) -> None:
    audit = profile.get("audits", {}).get(provider)
    if audit is None and profile.get("winner") is None:
        return
    snapshot = {"provider": provider, "audit": audit, "winner": profile.get("winner"),
                "reference_sha256": profile.get("reference_sha256"), "rights": profile.get("rights")}
    history = profile.setdefault("review_history", [])
    if not history or history[-1] != snapshot:
        history.append(snapshot)


def _capture_trust(root: Path, receipt_hash: str, capture_id: str, digest: str, identity: dict,
                   *, expected_origin: dict | None = None) -> dict:
    trust = _load_provider_config(ROOT).get("capture_trust", {})
    if not isinstance(trust, dict):
        raise ValueError("configuração de confiança de capturas inválida")
    approved = trust.get("receipts", {})
    return trusted_capture(root, approved, receipt_hash, capture_id, digest, identity,
                           expected_origin=expected_origin)


def _reviewed_provider_sample(root: Path, profile_id: str, source_path, profile: dict, provider: str):
    folder = _voice_folder(root, profile_id) / "amostras"
    if provider in NEW_PROVIDERS and source_path is None:
        raise ValueError("forneça --source com a amostra cuja procedência foi revisada")
    source = Path(source_path).expanduser().absolute() if source_path else folder / f"{provider}.wav"
    if source.parent.resolve() != folder.resolve() or source.suffix.lower() != ".wav":
        raise ValueError("forneça --source com o WAV aprovado dentro de amostras do perfil")
    with pinned_directory(folder) as samples:
        data = samples.read(source.name, limit=30_000_000)
        attestation = receipt = None
        if provider in NEW_PROVIDERS:
            attestation = samples.read(source.name + ".origin.json", limit=65_536)
            receipt = samples.read(source.name + ".receipt.json", limit=65_536)
    if data is None:
        raise FileNotFoundError("amostra WAV auditada ausente")
    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            frames = wav.getnframes()
            if frames <= 0 or frames * wav.getsampwidth() * wav.getnchannels() != len(wav.readframes(frames)):
                raise ValueError("WAV inválido: PCM vazio ou truncado")
    except (EOFError, wave.Error) as exc:
        raise ValueError("WAV inválido") from exc
    digest = hashlib.sha256(data).hexdigest()
    settings = _effective_settings(profile, provider, require_enabled=False)
    binding_key = PROVIDERS[provider].binding
    if provider in NEW_PROVIDERS and (
        not profile.get("provider_overrides", {}).get(provider, {}).get(binding_key)
        or profile["provider_overrides"][provider][binding_key] != settings.get(binding_key)
    ):
        raise ValueError("vínculo explícito por perfil é obrigatório")
    binding = effective_identity(provider, settings)
    origin = None
    if provider in NEW_PROVIDERS:
        origin = capture_origin(attestation, receipt, digest, binding)
        origin.update(_capture_trust(root, origin["receipt_sha256"], origin["capture_id"], digest, binding))
    return data, digest, binding, origin


def score_sample(voice_root: Path, profile_id: str, provider: str, *,
                 naturalness: int, emotion: int, style_match: int,
                 cleanliness: int, reviewer: str, notes: str = "",
                 source_path: str | Path | None = None) -> dict:
    if provider not in PROVIDERS:
        raise ValueError("provedor inválido")
    scores = [naturalness, emotion, style_match, cleanliness]
    if any(isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 5 for v in scores):
        raise ValueError("notas devem ser inteiros de 1 a 5")
    if not reviewer.strip():
        raise ValueError("auditor obrigatório")
    root = Path(voice_root)
    with _edit_voice_profile(root, profile_id) as (profile, _):
        audited_reference = {}
        if profile_id == CHARON_PROFILE:
            _, digest = _inspect_charon_audited_source(root, profile, provider, source_path)
            audited_reference["reference_sha256"] = digest
        elif provider in NEW_PROVIDERS or profile_id == DOCUMENTARY_PROFILE:
            _, digest, binding, origin = _reviewed_provider_sample(root, profile_id, source_path, profile, provider)
            audited_reference.update(reference_sha256=digest, binding=binding, capture_origin=origin)
        else:
            if source_path is not None:
                raise ValueError("--source em voice score é reservado ao Charon")
            sample_files = (root / profile_id / "amostras").glob(f"{provider}.*")
            if not any(p.is_file() and p.suffix.lower() in {".wav", ".mp3"} for p in sample_files):
                raise FileNotFoundError(f"amostra de {provider} não encontrada")
        _archive_review(profile, provider)
        profile.setdefault("audits", {})[provider] = {
            **audited_reference,
            "naturalness_ptbr": naturalness, "emotion": emotion, "style_match": style_match,
            "audio_cleanliness": cleanliness, "average": round(sum(scores) / len(scores), 2),
            "reviewer": reviewer.strip()[:120], "notes": notes.strip()[:1200],
            "reviewed_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
            "evidence": "amostra escutada e avaliada pelo revisor informado",
        }
        return profile["audits"][provider]


def select_reference(voice_root: Path, profile_id: str, provider: str,
                     rights_evidence: str, reviewer: str,
                     source_path: str | Path | None = None) -> Path:
    if provider not in PROVIDERS:
        raise ValueError("provedor inválido")
    if not reviewer.strip():
        raise ValueError("revisor é obrigatório")
    root = Path(voice_root)
    assets: dict[str, bytes] = {}
    bound_reference = provider in NEW_PROVIDERS or profile_id == DOCUMENTARY_PROFILE
    with _edit_voice_profile(root, profile_id, assets=assets) as (profile, directory):
        audit = profile.get("audits", {}).get(provider)
        if not isinstance(audit, dict) or not _nonempty_text(audit.get("reviewer")) or any(
            type(audit.get(k)) is not int or not 1 <= audit[k] <= 5
            for k in ("naturalness_ptbr", "emotion", "style_match", "audio_cleanliness")
        ):
            raise ValueError("registre a auditoria auditiva antes de selecionar a referência")
        folder = root / profile_id

        if profile_id == CHARON_PROFILE:
            target, reference_hash = _inspect_charon_audited_source(root, profile, provider, source_path)
            if audit.get("reference_sha256") != reference_hash:
                raise ValueError("auditoria Charon não está vinculada ao SHA-256 da referência original")
        elif bound_reference:
            data, reference_hash, binding, origin = _reviewed_provider_sample(root, profile_id, source_path, profile, provider)
            if (audit.get("reference_sha256") != reference_hash or audit.get("binding") != binding
                    or audit.get("capture_origin") != origin):
                raise ValueError("a amostra ou o vínculo divergem da auditoria")
            target = folder / "referencia.wav"
            assets[target.name] = data
        else:
            if source_path:
                source = Path(source_path).expanduser()
                if not source.is_absolute():
                    source = Path.cwd() / source
                source = source.resolve()
                if not source.is_file():
                    raise FileNotFoundError(f"arquivo de origem não encontrado: {source}")
            else:
                candidates = [folder / "amostras" / f"{provider}.wav",
                              folder / "amostras" / f"{provider}.mp3"]
                source = next((p for p in candidates if p.exists()), None)
                if source is None:
                    raise FileNotFoundError(f"amostra de {provider} não encontrada para {profile_id}")

            if source.suffix.lower() not in {".wav", ".mp3"}:
                raise ValueError("formato de origem não suportado; use WAV ou MP3")

            target = folder / "referencia.wav"
            # Stage and validate before replacing the destination. An existing selected
            # WAV can be explicitly re-reviewed in place without rewriting its bytes.
            if source.resolve() == target.resolve() and not target.is_symlink():
                _validate_wav(target)
                reference_hash = sha256_file(target)
            else:
                with tempfile.TemporaryDirectory() as staging:
                    staged = Path(staging) / target.name
                    if source.suffix.lower() == ".wav":
                        shutil.copy2(source, staged)
                    else:
                        if not shutil.which("ffmpeg"):
                            raise RuntimeError("ffmpeg é necessário para converter MP3 para referencia.wav")
                        proc = subprocess.run(
                            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(source),
                             "-ar", "24000", "-ac", "1", str(staged)], capture_output=True, text=True,
                        )
                        if proc.returncode:
                            raise RuntimeError("falha ao converter amostra para WAV")
                    _validate_wav(staged)
                    reference_hash = sha256_file(staged)
                    directory.replace(target.name, staged.read_bytes())

        _archive_review(profile, provider)
        profile["winner"] = provider
        profile["reference_audio"] = "referencia.wav"
        profile["reference_sha256"] = reference_hash
        # Selecionar uma referência de áudio NÃO comprova licença ou direitos de uso.
        # A evidência pode ser registrada, mas a confirmação permanece pendente.
        previous_rights = profile.get("rights", {})
        if not isinstance(previous_rights, dict):
            previous_rights = {}
        if (provider in NEW_PROVIDERS or profile_id == DOCUMENTARY_PROFILE) and (
            previous_rights.get("binding") != binding or previous_rights.get("reference_sha256") != reference_hash
            or previous_rights.get("capture_origin") != origin
        ):
            previous_rights = {}
        profile["rights"] = {
            **previous_rights,
            "confirmed": False,
            "evidence": rights_evidence.strip()[:1200] if rights_evidence.strip()
                        else previous_rights.get("evidence", ""),
            "reviewer": reviewer.strip()[:120],
            "status": "pending_verification",
        }
        if provider in NEW_PROVIDERS or profile_id == DOCUMENTARY_PROFILE:
            profile["rights"].pop("consent_evidence", None)
            profile["rights"].update(binding=binding, reference_sha256=reference_hash, capture_origin=origin)
        if profile_id != CHARON_PROFILE:
            transcript = profile["sample_text"].encode("utf-8")
            if bound_reference:
                assets["referencia.txt"] = transcript
            else:
                directory.replace("referencia.txt", transcript)
        return target
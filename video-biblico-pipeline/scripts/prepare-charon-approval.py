"""Autoriza a voz Charon gratuita para os textos exatos de um episódio aprovado.

Registra a decisão do owner na autoridade externa existente. Não chama o Gemini nem gera áudio.
Vale 48 horas, só para as falas atuais deste episódio, com até 60 segundos estimados de narração.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import tomllib
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vbp import approval, media, voices
from vbp.config import ROOT, load_config
from vbp.local_files import lock_episode, pinned_directory
from vbp.state import State
from vbp.voice_authority import record_charon_decision, require_charon_decision

MAX_SECONDS = 60
SCOPE = "one episode, technical and artistic assessment; publication and commercial use need a separate decision"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def previous_is_over(source: str, records: Path, now: datetime) -> bool:
    """Só uma autorização comprovadamente vencida pode ser trocada."""
    old = tomllib.loads(source).get("charon_authorization")
    if old is None:
        return True
    pin = str(old.get("sha256", "")) if isinstance(old, dict) else ""
    if not re.fullmatch(r"[a-f0-9]{64}", pin):
        return False
    try:
        raw = (records / (pin + ".json")).read_bytes()
        return digest(raw) == pin and datetime.fromisoformat(json.loads(raw)["expires_at"]) <= now
    except (OSError, ValueError, KeyError, TypeError):
        return False


def config_with_pin(source: str, pin: str) -> str:
    source = re.sub(r"(?ms)^\[charon_authorization\][^\n]*\n.*?(?=^\[|\Z)", "", source)
    table = re.search(r"(?ms)^\[providers\.gemini\][^\n]*\n(.*?)(?=^\[|\Z)", source)
    if table is None:
        raise ValueError("tabela providers.gemini ausente")
    section, count = re.subn(r"(?m)^([ \t]*enabled[ \t]*=[ \t]*)false\b", r"\g<1>true", table.group(1))
    if count > 1 or "charon_authorization" in tomllib.loads(source):
        raise ValueError("configuração Gemini ambígua")
    updated = source[:table.start(1)] + section + source[table.end(1):]
    updated = updated.rstrip() + f'\n\n[charon_authorization]\nstatus = "approved"\nsha256 = "{pin}"\n'
    check = tomllib.loads(updated)
    expected = tomllib.loads(source)
    expected["providers"]["gemini"]["enabled"] = True
    expected["charon_authorization"] = {"status": "approved", "sha256": pin}
    if check != expected:
        raise ValueError("alteração de configuração não se limita ao pin e habilitação Gemini")
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--decision", required=True, help="onde a decisão do owner está registrada, ex.: link da PR do AVP")
    parser.add_argument("--confirm-original-text", action="store_true", required=True,
                        help="Confirmo texto original, sem dado pessoal, confidencial ou de cliente")
    parser.add_argument("--confirm-audited-reference", action="store_true", required=True,
                        help="Confirmo que minha auditoria já registrada corresponde ao WAV original verificado")
    parser.add_argument("--accept-free-data-use", action="store_true", required=True,
                        help="Aceito que o Google leia e use estes textos para melhorar produtos, no plano gratuito")
    args = parser.parse_args()
    reviewer = args.reviewer.strip()
    if not reviewer or len(reviewer) > 120:
        parser.error("revisor inválido")
    episode_id, decision = args.episode.strip().upper(), args.decision.strip()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{1,39}", episode_id) or not 0 < len(decision) <= 300:
        parser.error("episódio ou referência da decisão inválidos")
    evidence_ref = f"{episode_id}: {decision}"
    cfg = load_config()
    episode = cfg.workspace / "episodios" / episode_id
    with lock_episode(cfg.workspace, episode_id):
        state = State(cfg.workspace / "estado.sqlite3")
        ok, reason = approval.is_approved(state, episode_id, episode)
        if not ok:
            raise ValueError("aprovação editorial inválida: " + reason)
        board = json.loads((episode / "storyboard.json").read_text(encoding="utf-8-sig"))
        texts = [media.spoken_for_tts(sc, cfg.get_path("pronuncia", {}) or {}) for sc in board["cenas"]]
        seconds = sum(len(text.split()) for text in texts) / float(cfg.get_path("video.palavras_por_minuto", 140)) * 60
        if not texts or seconds > MAX_SECONDS:
            raise ValueError(f"narração estimada em {seconds:.0f} s; a autorização cobre até {MAX_SECONDS} s")
        hashes = tuple(dict.fromkeys(digest(text.encode()) for text in texts))
        reference = voices.inspect_charon_reference(cfg.voice_library)["reference_sha256"]
        if reference != voices.CHARON_REFERENCE_SHA256:
            raise ValueError("referência Charon divergente")

        config_path = ROOT / "config" / "voices.toml"
        source_path = voices._provider_config_path(ROOT)
        source = source_path.read_text(encoding="utf-8")
        now = datetime.now(timezone.utc)
        if not previous_is_over(source, ROOT / "config" / "charon-authorizations", now):
            raise ValueError("há autorização Charon vigente ou ilegível; não será sobrescrita")
        evidence = encoded({
            "scope": f"{episode_id}: {SCOPE}",
            "reviewer": reviewer,
            "reviewed_at": now.isoformat(),
            "owner_confirmation": "Existing audition belongs to the verified original reference; original text without personal or client data; accepts Gemini Free data use",
            "reference_sha256": reference,
            "text_sha256": list(hashes),
            "terms": [
                "https://ai.google.dev/gemini-api/terms#use-generated",
                "https://ai.google.dev/gemini-api/terms#data-use-unpaid",
                "https://ai.google.dev/gemini-api/docs/speech-generation",
                "https://ai.google.dev/gemini-api/docs/pricing#gemini-3.8-flash-tts",
            ],
            "limitations": "Native preset voice, no cloning. Free tier data may be processed for product improvement. No assertion of exclusive or universal commercial rights. No quota proof.",
            "decision_reference": evidence_ref,
        })
        evidence_hash = digest(evidence)
        record = encoded({
            "profile": voices.CHARON_PROFILE, "provider": "gemini", "voice": "Charon",
            "model": voices.CHARON_MODEL, "route": "developer-free", "purpose": "episode_narration",
            "reference_sha256": reference, "text_sha256": list(hashes),
            "reviewer": reviewer, "approved_at": now.isoformat(),
            "expires_at": (now + timedelta(hours=48)).isoformat(),
            "evidence_reference": evidence_ref, "evidence_sha256": evidence_hash,
        })
        pin = digest(record)
        updated_config = config_with_pin(source, pin)
        with pinned_directory(ROOT / "config") as config_dir, config_dir.lock(".charon-authorization.lock"):
            if source_path.read_text(encoding="utf-8") != source or voices._provider_config_path(ROOT) != source_path:
                raise ValueError("configuração mudou durante a preparação")
            with voices._edit_voice_profile(cfg.voice_library, voices.CHARON_PROFILE) as (profile, _):
                if profile.get("winner") != "gemini" or profile.get("reference_audio") != "referencia.wav":
                    raise ValueError("perfil selecionado divergente")
                audit = profile.get("audits", {}).get("gemini", {})
                if audit.get("reviewer") != reviewer or any(type(audit.get(k)) is not int or not 1 <= audit[k] <= 5
                        for k in ("naturalness_ptbr", "emotion", "style_match", "audio_cleanliness")):
                    raise ValueError("auditoria existente não corresponde ao revisor ou é incompleta")
                if audit.get("reference_sha256") not in (None, reference) or profile.get("reference_sha256") not in (None, reference):
                    raise ValueError("vínculo existente diverge da referência")
                settings = voices._effective_settings(profile, "gemini", require_enabled=False)
                if settings.get("model") != voices.CHARON_MODEL or settings.get("voice_name") != "Charon":
                    raise ValueError("modelo/voz efetivos divergentes; não serão substituídos")
                rights = profile.get("rights", {})
                if rights.get("status") == "revoked":
                    raise ValueError("direitos anteriormente revogados; revisão explícita necessária")
                audit["reference_sha256"] = reference
                profile["reference_sha256"] = reference
                profile["data_processing_acknowledgment"] = {
                    "provider": "google_gemini_api", "service_tier": "free_tier",
                    "accepted": True, "accepted_by": reviewer, "accepted_at": now.isoformat(),
                    "scope": f"{episode_id}: {SCOPE}",
                }
                config_dir.ensure_directory("charon-authorizations")
                with pinned_directory(ROOT / "config" / "charon-authorizations") as records:
                    records.replace(evidence_hash + ".evidence", evidence)
                    records.replace(pin + ".json", record)
            expected_revision = profile.get("revision")
            # Explicit owner administration; journal recovery must never promote rights.
            event = record_charon_decision(pin, "approve", evidence_ref,
                                           approval_bytes=record, evidence_bytes=evidence)
            if event.actor != reviewer:
                raise ValueError("identidade remota do revisor divergente")
            require_charon_decision(pin, reviewer)
            folder = cfg.voice_library / voices.CHARON_PROFILE
            with pinned_directory(folder) as directory, directory.lock(".fichas.lock"):
                profile, before = voices._read_profile_cards(directory, voices.CHARON_PROFILE)
                if directory.check(voices.CARD_TRANSACTION) is not None:
                    raise ValueError("atualização de fichas pendente")
                if (profile.get("revision") != expected_revision
                        or profile.get("reference_sha256") != reference
                        or profile.get("audits", {}).get("gemini", {}).get("reference_sha256") != reference
                        or profile.get("audits", {}).get("gemini", {}).get("reviewer") != reviewer
                        or profile.get("rights", {}).get("status") == "revoked"):
                    raise ValueError("perfil mudou antes da confirmação administrativa")
                audio = directory.read("referencia.wav", limit=30_000_000)
                if audio is None or digest(audio) != reference:
                    raise ValueError("referência mudou antes da confirmação administrativa")
                backup = cfg.workspace / "reports" / (episode_id + "-charon-rights-" + pin)
                backup.mkdir(parents=True, exist_ok=False)
                for name, data in zip(voices.CARD_NAMES, before):
                    (backup / name).write_bytes(data)
                rights = profile.get("rights", {})
                profile["rights"] = {**rights, "confirmed": True, "status": "confirmed",
                    "reviewer": reviewer, "evidence": evidence_ref,
                    "scope": f"{episode_id}: {SCOPE}",
                    "evidence_sha256": evidence_hash}
                profile["revision"] = uuid4().hex
                content = encoded(profile)
                # Interrupted writes cause a card mismatch and block production.
                for name in voices.CARD_NAMES:
                    directory.replace(name, content)
            # Publish the pin last, so a partial local transition cannot authorize TTS.
            if source_path.read_text(encoding="utf-8") != source or voices._provider_config_path(ROOT) != source_path:
                raise ValueError("configuração alterada; não publicar pin local")
            config_dir.replace(config_path.name, updated_config.encode("utf-8"))
    print("AUTORIZACAO CHARON REGISTRADA; TTS AINDA DESATIVADO NO GATEWAY")
    print(f"EPISODIO: {episode_id}; {len(texts)} cenas; cerca de {seconds:.0f} s")
    print("PIN:", pin)
    print("VALIDADE:", (now + timedelta(hours=48)).isoformat())
    print("EVENTO REMOTO:", event.sequence, event.digest)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, RuntimeError) as exc:
        print("BLOQUEADO:", exc, file=sys.stderr)
        raise SystemExit(1)

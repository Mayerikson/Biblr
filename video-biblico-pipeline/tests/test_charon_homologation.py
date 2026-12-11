"""Read-only Charon validation using disposable PCM fixtures."""
import hashlib
import json
import wave
from pathlib import Path, PureWindowsPath

import pytest

from vbp import cli, voices
from vbp.config import ROOT, load_config
from vbp.state import sha256_file


pytestmark = pytest.mark.usefixtures("voice_authority")


@pytest.fixture
def original(tmp_path, monkeypatch):
    root = tmp_path / "Produção Biblr" / "Biblioteca de vozes"
    folder = root / voices.CHARON_PROFILE
    folder.mkdir(parents=True)
    reference = folder / "referencia.wav"
    with wave.open(str(reference), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(899520 * 3))
    digest = sha256_file(reference)
    monkeypatch.setattr(voices, "CHARON_REFERENCE_SHA256", digest)
    profile = {
        "id": voices.CHARON_PROFILE,
        "winner": "gemini",
        "reference_audio": "referencia.wav",
        "reference_sha256": digest,
        "direction": "Narração documental",
        "provider_overrides": {"gemini": {"voice_name": "Charon"}},
        "rights": {"confirmed": False, "status": "pending_verification"},
        "data_processing_acknowledgment": {
            "accepted": True, "accepted_by": "teste", "accepted_at": "2026-12-11",
            "provider": "google_gemini_api", "service_tier": "free_tier",
        },
        "audits": {"gemini": {"reviewer": "teste", "reference_sha256": digest, "naturalness_ptbr": 4,
                              "emotion": 4, "style_match": 4, "audio_cleanliness": 4}},
    }

    def save():
        text = json.dumps(profile, ensure_ascii=False)
        for name in ("ficha.json", "ficha.yaml"):
            (folder / name).write_text(text, encoding="utf-8-sig")

    save()
    (folder / "referencia.txt").write_text("Narração em português", encoding="utf-8-sig")
    return root, folder, profile, save


def pin_charon_approval(root, profile, text="teste", **changes):
    directory = root / "config" / "charon-authorizations"
    directory.mkdir(parents=True, exist_ok=True)
    evidence = b"synthetic rights decision"
    evidence_hash = hashlib.sha256(evidence).hexdigest()
    approval = {
        "profile": voices.CHARON_PROFILE, "provider": "gemini", "voice": "Charon",
        "model": voices.CHARON_MODEL, "purpose": "episode_narration",
        "reference_sha256": profile["reference_sha256"], "reviewer": "teste",
        "approved_at": "2000-01-01T00:00:00+00:00", "expires_at": "2099-01-01T00:00:00+00:00",
        "evidence_reference": "synthetic fixture decision", "evidence_sha256": evidence_hash,
        "text_sha256": [hashlib.sha256(text.encode()).hexdigest()],
        **changes,
    }
    raw = json.dumps(approval).encode()
    pin = hashlib.sha256(raw).hexdigest()
    (directory / (evidence_hash + ".evidence")).write_bytes(evidence)
    (directory / (pin + ".json")).write_bytes(raw)
    from vbp.voice_authority import get_authority, record_charon_decision

    get_authority().add_approval(pin, raw)
    record_charon_decision(pin, "approve", "fixture")
    return {"status": "approved", "sha256": pin}


def test_cli_inspects_correct_hash_without_config_or_writes(original, monkeypatch, capsys):
    root, folder, _, _ = original
    monkeypatch.setattr(cli, "load_config", lambda *args: pytest.fail("leu configuração"))
    before = {file.name: sha256_file(file) for file in folder.iterdir()}
    assert cli.main(["voice", "inspect-charon", "--library", str(root)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["reference_sha256"] == before["referencia.wav"]
    assert result["selection_seal"] == "PASS"
    assert result["duration_seconds"] == 18.74
    assert result["bits_per_sample"] == 24
    assert before == {file.name: sha256_file(file) for file in folder.iterdir()}


@pytest.mark.parametrize(("change", "reason"), [
    ("hash", "SHA-256"),
    ("missing", "referencia.wav ausente"),
    ("corrupt", "WAV Charon inválido"),
    ("incomplete", "ficha Charon incompleta"),
    ("yaml", "fichas Charon divergentes"),
    ("encoding", "transcrição Charon deve usar UTF-8"),
])
def test_audit_rejects_damaged_or_mismatched_input(original, monkeypatch, change, reason):
    root, folder, profile, save = original
    reference = folder / "referencia.wav"
    if change == "hash":
        monkeypatch.setattr(voices, "CHARON_REFERENCE_SHA256", "1" * 64)
    elif change == "missing":
        reference.unlink()
    elif change == "corrupt":
        reference.write_bytes(b"corrupted")
        digest = sha256_file(reference)
        monkeypatch.setattr(voices, "CHARON_REFERENCE_SHA256", digest)
        profile["reference_sha256"] = digest
        save()
    elif change == "incomplete":
        profile.pop("reference_audio")
        save()
    elif change == "yaml":
        (folder / "ficha.yaml").write_text("{}", encoding="utf-8")
    else:
        (folder / "referencia.txt").write_bytes(b"\xff")
    with pytest.raises(ValueError, match=reason):
        voices.inspect_charon_reference(root)


@pytest.mark.parametrize("reference", [
    r"C:\Biblioteca\referencia.wav", r"\\servidor\voz\referencia.wav", r"..\referencia.wav",
])
def test_windows_reference_spellings_cannot_escape_profile(original, reference):
    root, _, profile, save = original
    assert PureWindowsPath(reference) != PureWindowsPath("referencia.wav")
    profile["reference_audio"] = reference
    save()
    with pytest.raises(ValueError, match="caminho esperado"):
        voices.inspect_charon_reference(Path(root))


def test_explicit_opt_in_preserves_other_profile_and_production_gates(original, monkeypatch, tmp_path):
    root, _, profile, save = original
    cfg = load_config(ROOT / "config" / "pipeline.charon.example.toml")
    default = load_config(ROOT / "config" / "pipeline.example.toml")
    assert cfg.get_path("narracao.voice_profile") == voices.CHARON_PROFILE
    assert cfg.get_path("narracao.provedor") == "gemini"
    assert default.get_path("narracao.voice_profile") == "m-documentario-45"
    assert default.get_path("narracao.provedor") == "silencio"
    authority = pin_charon_approval(tmp_path, profile)
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {
        "charon_authorization": authority, "providers": {"gemini": {
            "enabled": True, "voice_name": "Kore", "model": voices.CHARON_MODEL,
        }},
    })
    assert voices.inspect_charon_reference(root)["status"] == "PASS"
    with pytest.raises(ValueError, match="direitos"):
        voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")

    profile["rights"].update(confirmed=True, status="verified", reviewer="teste", evidence="fixture")
    profile["data_processing_acknowledgment"]["accepted"] = False
    save()
    with pytest.raises(ValueError, match="aceite"):
        voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")

    profile["data_processing_acknowledgment"]["accepted"] = True
    save()
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-key")
    context = voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")
    assert context["voice_name"] == "Charon"
    monkeypatch.setattr(voices.urllib.request, "urlopen", lambda *args: pytest.fail("provedor chamado"))
    with pytest.raises(voices.TTSProductionBlocked):
        voices.synthesize_selected_voice("teste", context)

    profile.pop("provider_overrides")
    save()
    with pytest.raises(ValueError, match="vínculo efetivo"):
        voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")


def test_reference_can_be_inspected_before_legacy_seal(original):
    root, _, profile, save = original
    profile.pop("reference_sha256")
    save()
    assert voices.inspect_charon_reference(root)["selection_seal"] == "NOT_RUN"


def test_charon_rejects_any_other_source_even_if_bytes_match(original, tmp_path):
    root, folder, profile, _ = original
    reference = folder / "referencia.wav"
    master = tmp_path / "A-documentary-48k.wav"
    master.write_bytes(reference.read_bytes())
    before = {file: sha256_file(file) for file in (reference, master, folder / "referencia.txt")}
    for provider, source in [("gemini", None), ("gemini", master), ("elevenlabs", reference)]:
        with pytest.raises(ValueError, match="referencia.wav original"):
            voices._inspect_charon_audited_source(root, profile, provider, source)
    assert voices._inspect_charon_audited_source(root, profile, "gemini", reference) == (
        reference, before[reference],
    )
    assert before == {file: sha256_file(file) for file in before}


def test_legacy_audit_cannot_authorize_charon_without_original_digest(original):
    root, _, profile, save = original
    profile["rights"].update(confirmed=True, status="verified", reviewer="teste", evidence="fixture")
    del profile["audits"]["gemini"]["reference_sha256"]
    save()
    with pytest.raises(ValueError, match="auditoria Charon não está vinculada"):
        voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")


def test_profile_reader_rejects_parent_path_and_mismatched_profile_id(original):
    root, _, profile, save = original
    with pytest.raises(ValueError, match="ID de perfil"):
        voices._profile(root, "../outside")
    profile["id"] = "m-documentario-45"
    save()
    with pytest.raises(ValueError, match="ID da ficha"):
        voices._profile(root, voices.CHARON_PROFILE)


def test_charon_rejects_duplicate_fields_even_in_identical_cards(original):
    root, folder, profile, _ = original
    raw = json.dumps(profile)
    for name in ("ficha.json", "ficha.yaml"):
        (folder / name).write_text('{"winner":"fish",' + raw[1:], encoding="utf-8")
    with pytest.raises(ValueError, match="fichas Charon inválidas"):
        voices.inspect_charon_reference(root)

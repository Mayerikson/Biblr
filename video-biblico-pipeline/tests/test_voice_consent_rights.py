"""Regression tests for independent voice consent and rights gates."""

import json

import pytest

from vbp.voices import (
    _validate_data_processing_acknowledgment,
    _validate_voice_rights,
    prepare_selected_voice,
)


def _gemini_profile():
    return {
        "data_processing_acknowledgment": {
            "provider": "google_gemini_api",
            "service_tier": "free_tier",
            "accepted": True,
            "accepted_by": "reviewer",
            "accepted_at": "2026-12-10",
        },
        "rights": {
            "confirmed": False,
            "evidence": "Operator accepted provider data terms only.",
            "reviewer": "reviewer",
            "status": "pending_verification",
        },
    }


def test_gemini_free_tier_acknowledgment_is_validated_separately():
    profile = _gemini_profile()
    _validate_data_processing_acknowledgment(profile, "gemini")


def test_gemini_acknowledgment_does_not_confirm_voice_rights():
    profile = _gemini_profile()
    _validate_data_processing_acknowledgment(profile, "gemini")
    with pytest.raises(ValueError, match="direitos da voz"):
        _validate_voice_rights(profile)


def test_missing_gemini_acknowledgment_blocks_gemini_gate():
    profile = _gemini_profile()
    del profile["data_processing_acknowledgment"]
    with pytest.raises(ValueError, match="aceite das condições"):
        _validate_data_processing_acknowledgment(profile, "gemini")


def test_non_gemini_provider_does_not_require_gemini_acknowledgment():
    _validate_data_processing_acknowledgment({}, "elevenlabs")


def test_confirmed_voice_rights_require_evidence_and_reviewer():
    profile = _gemini_profile()
    profile["rights"] = {
        "confirmed": True,
        "evidence": "Documented license reference",
        "reviewer": "reviewer",
    }
    _validate_voice_rights(profile)


def test_voice_rights_confirmation_without_evidence_is_rejected():
    profile = _gemini_profile()
    profile["rights"] = {
        "confirmed": True,
        "evidence": "",
        "reviewer": "reviewer",
    }
    with pytest.raises(ValueError, match="direitos da voz"):
        _validate_voice_rights(profile)

@pytest.mark.parametrize("reference_kind", ["relative_escape", "absolute", "symlink"])
def test_production_voice_rejects_reference_outside_its_profile(tmp_path, reference_kind):
    profile_id = "m-documentario-charon"
    profile_dir = tmp_path / profile_id
    profile_dir.mkdir()
    outside_audio = tmp_path / "outside.wav"
    outside_audio.touch()
    if reference_kind == "relative_escape":
        reference = "../outside.wav"
    elif reference_kind == "absolute":
        reference = str(outside_audio)
    else:
        link = profile_dir / "referencia.wav"
        try:
            link.symlink_to(outside_audio)
        except OSError:
            pytest.skip("ambiente sem suporte à criação de symlinks")
        reference = link.name

    profile = _gemini_profile()
    profile.update(winner="gemini", reference_audio=reference)
    profile["rights"].update(confirmed=True, status="verified", evidence="Fixture de autorização")
    (profile_dir / "ficha.json").write_text(json.dumps(profile), encoding="utf-8")

    with pytest.raises(ValueError, match="dentro da pasta do perfil"):
        prepare_selected_voice(tmp_path, profile_id, "gemini")

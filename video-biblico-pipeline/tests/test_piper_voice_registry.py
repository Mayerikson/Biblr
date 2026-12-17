from __future__ import annotations

import json
from pathlib import Path
import wave

import pytest

from vbp import local_piper_voice as piper
from vbp import piper_voice_registry as registry


def _fixture(tmp_path: Path):
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"fake-onnx-model")
    Path(str(model) + ".json").write_text(json.dumps({"audio": {"sample_rate": 22050}}), encoding="utf-8")
    sample = tmp_path / "sample.wav"
    with wave.open(str(sample), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(22050)
        wav.writeframes(b"\x00\x00" * 2205)
    identity = piper.inspect_model(model).as_dict()
    result = {
        "status": "SAMPLE_CREATED",
        "path": str(sample),
        "sample_sha256": registry._digest(sample),
        "model": identity,
        "synthesis": {"provider": "piper", "mode": "local", "timeout_seconds": 300},
        "rights_status": "NOT_VERIFIED",
        "human_review_status": "NOT_REVIEWED",
    }
    return model, sample, result


def test_profile_requires_rights_and_human_review_before_selection(tmp_path):
    model, sample, result = _fixture(tmp_path)
    db = tmp_path / "voice-registry.json"
    profile = registry.bind_profile(db, "charon-local", model)
    assert profile["version"] == 1
    registry.record_sample(db, "charon-local", sample, result)
    registry.record_human_review(db, "charon-local", score=4, reviewer="editor")
    with pytest.raises(ValueError, match="direitos"):
        registry.select_profile(db, "charon-local", approved_by="editor")
    registry.record_rights_evidence(db, "charon-local", rights_confirmed=True,
                                     evidence_ref="local-license-record:voice-001")
    with pytest.raises(ValueError, match="avaliação humana válida"):
        registry.select_profile(db, "charon-local", approved_by="editor")
    registry.record_human_review(db, "charon-local", score=4, reviewer="editor")
    selected = registry.select_profile(db, "charon-local", approved_by="editor")
    assert selected["selection"]["status"] == "HUMAN_SELECTED"


def test_rebinding_increments_version_and_invalidates_prior_approval(tmp_path):
    model, sample, result = _fixture(tmp_path)
    db = tmp_path / "voice-registry.json"
    registry.bind_profile(db, "charon-local", model)
    registry.record_sample(db, "charon-local", sample, result)
    registry.record_human_review(db, "charon-local", score=5, reviewer="editor")
    registry.record_rights_evidence(db, "charon-local", rights_confirmed=True, evidence_ref="license:1")
    registry.record_human_review(db, "charon-local", score=5, reviewer="editor")
    registry.select_profile(db, "charon-local", approved_by="editor")
    second = registry.bind_profile(db, "charon-local", model)
    assert second["version"] == 2
    assert second["human_review"] is None
    assert second["selection"]["status"] == "NOT_SELECTED"


def test_model_or_sample_mutation_blocks_review_and_selection(tmp_path):
    model, sample, result = _fixture(tmp_path)
    db = tmp_path / "voice-registry.json"
    registry.bind_profile(db, "charon-local", model)
    registry.record_sample(db, "charon-local", sample, result)
    sample.write_bytes(b"tampered")
    with pytest.raises(RuntimeError, match="amostra alterada"):
        registry.record_human_review(db, "charon-local", score=3, reviewer="editor")


def test_missing_rights_confirmation_is_rejected(tmp_path):
    model, sample, result = _fixture(tmp_path)
    db = tmp_path / "voice-registry.json"
    registry.bind_profile(db, "charon-local", model)
    with pytest.raises(ValueError, match="confirmação explícita"):
        registry.record_rights_evidence(db, "charon-local", rights_confirmed=False, evidence_ref="license:1")


def test_registry_rejects_corrupt_json(tmp_path):
    db = tmp_path / "voice-registry.json"
    model = tmp_path / "valid.onnx"
    model.write_bytes(b"fake-onnx-model")
    Path(str(model) + ".json").write_text(json.dumps({"audio": {"sample_rate": 22050}}), encoding="utf-8")
    db.write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError, match="corrompido"):
        registry.bind_profile(db, "charon-local", model)


def test_changing_rights_evidence_invalidates_review_and_selection(tmp_path):
    model, sample, result = _fixture(tmp_path)
    db = tmp_path / "voice-registry.json"
    registry.bind_profile(db, "charon-local", model)
    registry.record_sample(db, "charon-local", sample, result)
    registry.record_human_review(db, "charon-local", score=5, reviewer="editor")
    registry.record_rights_evidence(
        db, "charon-local", rights_confirmed=True, evidence_ref="license:version-1"
    )
    registry.record_human_review(db, "charon-local", score=5, reviewer="editor")
    registry.select_profile(db, "charon-local", approved_by="editor")

    changed = registry.record_rights_evidence(
        db, "charon-local", rights_confirmed=True, evidence_ref="license:version-2"
    )
    assert changed["human_review"] is None
    assert changed["selection"]["status"] == "NOT_SELECTED"
    with pytest.raises(ValueError, match="avaliação humana válida"):
        registry.select_profile(db, "charon-local", approved_by="editor")


def test_reconfirming_same_rights_evidence_preserves_human_review(tmp_path):
    model, sample, result = _fixture(tmp_path)
    db = tmp_path / "voice-registry.json"
    registry.bind_profile(db, "charon-local", model)
    registry.record_sample(db, "charon-local", sample, result)
    registry.record_rights_evidence(
        db, "charon-local", rights_confirmed=True, evidence_ref="license:stable"
    )
    registry.record_human_review(db, "charon-local", score=5, reviewer="editor")

    updated = registry.record_rights_evidence(
        db, "charon-local", rights_confirmed=True, evidence_ref="license:stable"
    )

    assert updated["human_review"]["status"] == "REVIEWED"
    assert updated["selection"]["status"] == "NOT_SELECTED"

import pytest

from vbp.visual_bible import (
    REQUIRED_CHECKS,
    SCHEMA_VERSION,
    VisualBibleError,
    evaluate_visual_bible,
)


def bible():
    return {
        "schema_version": SCHEMA_VERSION,
        "episode_id": "DSS001",
        "version": "1.0.0",
        "visual_identity": {
            "medium": "documentário híbrido com reconstrução artística identificada",
            "palette": "ocre, areia, grafite e tons naturais",
            "lighting": "luz natural difusa",
            "texture": "textura documental discreta",
            "aspect_ratio": "16:9",
            "style_reference": "referência visual aprovada a definir",
        },
        "visual_identity_provenance": {
            key: {
                "provenance": "INFERRED",
                "description": f"Atributo {key} provisório para teste.",
                "inference_basis": "Fixture sintético; não representa aprovação editorial.",
            }
            for key in ("medium", "palette", "lighting", "texture", "aspect_ratio", "style_reference")
        },
        "scenes": [{
            "scene_id": 1,
            "narrative_function": "Situar a região do Mar Morto.",
            "visual_category": "paisagem_historica",
            "composition": {"shot": "wide", "movement": "pan_right"},
            "continuity": {
                "characters": [],
                "locations": [{
                    "entity_id": "JUDEAN_DESERT",
                    "description": "Paisagem árida com relevo rochoso.",
                    "provenance": "INFERRED",
                    "inference_basis": "Descrição visual proposta para revisão; não é registro fotográfico.",
                }],
                "artifacts": [],
            },
            "references": [{
                "reference_id": "REF-001",
                "source": "Referência visual institucional pendente de seleção.",
                "role": "orientação de paisagem",
                "description": "Imagem de referência para comparação de geografia e relevo.",
                "provenance": "OBSERVED",
                "evidence_ref": "source:fixture:REF-001",
                "license_status": "PENDING",
            }],
            "checks": [
                {
                    "check_id": check_id,
                    "status": "PASS",
                    "rationale": f"Check {check_id} aprovado no fixture sintético.",
                    "evidence": f"Registro de teste {check_id}.",
                    "reference_ids": ["REF-001"] if check_id in {"historical_accuracy", "rights"} else [],
                }
                for check_id in REQUIRED_CHECKS
            ],
        }],
    }


def test_complete_visual_bible_with_pending_reference_is_warn_not_pass():
    report = evaluate_visual_bible(bible(), storyboard_scene_ids=[1])
    assert report["status"] == "WARN"
    assert report["storyboard_coverage"]["complete"] is True
    assert report["scenes"][0]["quality_gate"] == "WARN"
    assert report["automatic_correction_allowed"] is False
    assert report["publication_eligible"] is False


def test_restricted_reference_fails_scene_gate():
    item = bible()
    item["scenes"][0]["references"][0]["license_status"] = "RESTRICTED"
    report = evaluate_visual_bible(item)
    assert report["status"] == "FAIL"
    assert report["scenes"][0]["quality_gate"] == "FAIL"


def test_missing_required_check_is_not_assessed():
    item = bible()
    item["scenes"][0]["checks"].pop()
    report = evaluate_visual_bible(item)
    assert report["status"] == "NOT_ASSESSED"
    assert report["scenes"][0]["missing_checks"]


def test_storyboard_scene_without_visual_bible_entry_is_not_assessed():
    report = evaluate_visual_bible(bible(), storyboard_scene_ids=[1, 2])
    assert report["status"] == "NOT_ASSESSED"
    assert report["storyboard_coverage"]["missing_scene_ids"] == [2]


def test_visual_bible_scene_not_in_storyboard_fails():
    report = evaluate_visual_bible(bible(), storyboard_scene_ids=[2])
    assert report["status"] == "FAIL"
    assert report["storyboard_coverage"]["extra_scene_ids"] == [1]


def test_observed_attribute_requires_evidence_reference():
    item = bible()
    location = item["scenes"][0]["continuity"]["locations"][0]
    location["provenance"] = "OBSERVED"
    location.pop("inference_basis")
    with pytest.raises(VisualBibleError, match="evidence_ref"):
        evaluate_visual_bible(item)


def test_approved_attribute_requires_reviewer_and_approval_reference():
    item = bible()
    location = item["scenes"][0]["continuity"]["locations"][0]
    location["provenance"] = "APPROVED"
    location.pop("inference_basis")
    with pytest.raises(VisualBibleError, match="reviewer"):
        evaluate_visual_bible(item)


def test_duplicate_scene_ids_are_rejected():
    item = bible()
    item["scenes"].append(dict(item["scenes"][0]))
    with pytest.raises(VisualBibleError, match="duplicado"):
        evaluate_visual_bible(item)


def test_duplicate_check_ids_are_rejected():
    item = bible()
    item["scenes"][0]["checks"].append(item["scenes"][0]["checks"][0])
    with pytest.raises(VisualBibleError, match="check_id duplicado"):
        evaluate_visual_bible(item)


def test_failed_check_cannot_be_compensated_by_other_passes():
    item = bible()
    item["scenes"][0]["checks"][0]["status"] = "FAIL"
    report = evaluate_visual_bible(item)
    assert report["status"] == "FAIL"


def test_unknown_visual_category_is_rejected():
    item = bible()
    item["scenes"][0]["visual_category"] = "historical_photo"
    with pytest.raises(VisualBibleError, match="visual_category"):
        evaluate_visual_bible(item)


@pytest.mark.parametrize(("shot", "movement"), [
    ("wide", "pan_left"),
    ("medium", "pan_right"),
    ("medium", "pan_left"),
    ("close_up", "static"),
    ("close_up", "zoom_in_slow"),
])
def test_visual_bible_accepts_renderer_supported_camera_moves(shot, movement):
    item = bible()
    item["scenes"][0]["composition"] = {"shot": shot, "movement": movement}
    report = evaluate_visual_bible(item)
    assert report["scenes"][0]["composition"] == {"shot": shot, "movement": movement}


def test_visual_bible_rejects_unknown_camera_move():
    item = bible()
    item["scenes"][0]["composition"]["movement"] = "pan_diagonal"
    with pytest.raises(VisualBibleError, match="movimento não suportado"):
        evaluate_visual_bible(item)



def test_visual_identity_requires_provenance_for_every_attribute():
    item = bible()
    del item["visual_identity_provenance"]["palette"]
    with pytest.raises(VisualBibleError, match="cobrir todos os atributos"):
        evaluate_visual_bible(item)


def test_visual_identity_observed_attribute_requires_evidence():
    item = bible()
    attribute = item["visual_identity_provenance"]["palette"]
    attribute["provenance"] = "OBSERVED"
    attribute.pop("inference_basis")
    with pytest.raises(VisualBibleError, match="evidence_ref"):
        evaluate_visual_bible(item)


def test_visual_identity_approved_attribute_requires_reviewer_and_reference():
    item = bible()
    attribute = item["visual_identity_provenance"]["palette"]
    attribute["provenance"] = "APPROVED"
    attribute.pop("inference_basis")
    with pytest.raises(VisualBibleError, match="reviewer"):
        evaluate_visual_bible(item)


def test_empty_references_cannot_clear_historical_accuracy_or_rights():
    item = bible()
    item["scenes"][0]["references"] = []
    for check in item["scenes"][0]["checks"]:
        if check["check_id"] in {"historical_accuracy", "rights"}:
            check["reference_ids"] = []
    report = evaluate_visual_bible(item)
    scene = report["scenes"][0]
    assert scene["quality_gate"] == "NOT_ASSESSED"
    assert "historical_accuracy" in scene["evidence_gaps"]
    assert "rights_reference_coverage" in scene["evidence_gaps"]


def test_inferred_only_reference_cannot_clear_historical_accuracy():
    item = bible()
    reference = item["scenes"][0]["references"][0]
    reference["provenance"] = "INFERRED"
    reference.pop("evidence_ref")
    reference["inference_basis"] = "Synthetic inference; not a verified historical source."
    report = evaluate_visual_bible(item)
    assert report["scenes"][0]["quality_gate"] == "NOT_ASSESSED"
    assert "historical_accuracy" in report["scenes"][0]["evidence_gaps"]


def test_rights_clear_requires_license_evidence_reference():
    item = bible()
    item["scenes"][0]["references"][0]["license_status"] = "CLEAR"
    report = evaluate_visual_bible(item)
    assert report["scenes"][0]["quality_gate"] == "NOT_ASSESSED"
    assert "rights_license_evidence:REF-001" in report["scenes"][0]["evidence_gaps"]


def test_rights_clear_with_license_evidence_can_pass():
    item = bible()
    reference = item["scenes"][0]["references"][0]
    reference["license_status"] = "CLEAR"
    reference["license_evidence_ref"] = "license:fixture:grant-001"
    report = evaluate_visual_bible(item, storyboard_scene_ids=[1])
    assert report["status"] == "PASS"
    assert report["scenes"][0]["quality_gate"] == "PASS"
    assert report["scenes"][0]["evidence_gaps"] == []


def test_check_cannot_reference_unknown_visual_source():
    item = bible()
    historical = next(
        check for check in item["scenes"][0]["checks"]
        if check["check_id"] == "historical_accuracy"
    )
    historical["reference_ids"] = ["REF-DOES-NOT-EXIST"]
    with pytest.raises(VisualBibleError, match="reference_ids desconhecido"):
        evaluate_visual_bible(item)


def character_episode():
    from copy import deepcopy
    item = bible()
    item["character_bible"] = [
        dict(entity_id="explorer", identity_version="1", appearance="Short hair",
             wardrobe_version="1", wardrobe="Green jacket"),
        dict(entity_id="robot", identity_version="1", appearance="Oval body",
             wardrobe_version="1", wardrobe="Blue shell"),
    ]
    item["scenes"][0]["continuity"]["characters"] = [
        dict(entity_id=c["entity_id"], identity_version="1", wardrobe_version="1",
             description=c["appearance"], provenance="INFERRED",
             inference_basis="Original synthetic fixture")
        for c in item["character_bible"]
    ]
    for scene_id, shot in [(2, "medium"), (3, "close_up")]:
        scene = deepcopy(item["scenes"][0])
        scene["scene_id"] = scene_id
        scene["composition"] = {"shot": shot, "movement": "static"}
        item["scenes"].append(scene)
    return item


def test_character_identity_three_shots():
    report = evaluate_visual_bible(character_episode(), storyboard_scene_ids=[1, 2, 3])
    assert report["storyboard_coverage"]["complete"]
    assert len(report["character_bible"]) == 2
    for scene in report["scenes"]:
        assert [c["entity_id"] for c in scene["continuity"]["characters"]] == ["explorer", "robot"]
        assert all(c["identity_version"] == "1" for c in scene["continuity"]["characters"])
    assert report["publication_eligible"] is False


@pytest.mark.parametrize(("field", "value"), [
    ("entity_id", "unknown"),
    ("identity_version", "2"),
    ("wardrobe_version", "2"),
    ("identity_version", None),
])
def test_character_scene_identity_mismatch(field, value):
    item = character_episode()
    item["scenes"][1]["continuity"]["characters"][0][field] = value
    with pytest.raises(VisualBibleError, match=field):
        evaluate_visual_bible(item)


def test_legacy_report_does_not_add_character_bible():
    assert "character_bible" not in evaluate_visual_bible(bible())

import json
from scripts.benchmark_models import CASES, MODELS, evaluate, parse_json

def test_gemini_is_primary_fixed_model():
    assert MODELS["gemini"][:2] == ("gemini", "gemini-3.8-flash")

def test_three_fixed_benchmark_cases():
    assert [c["id"] for c in CASES] == ["evidence-bound-facts","documentary-narration","hybrid-storyboard"]

def test_valid_evidence_case_passes():
    c=CASES[0]
    raw=json.dumps({"summary":"Resumo","claims":["A descoberta ocorreu entre 1947 e 1956."],
      "evidence_ids":["E1"],"unsupported_claims":[],"uncertainties":[]})
    assert evaluate(c,raw)["schema_ok"]

def test_unknown_evidence_id_fails():
    c=CASES[0]
    raw=json.dumps({"summary":"x","claims":[],"evidence_ids":["E99"],"unsupported_claims":[],"uncertainties":[]})
    assert "invalid_evidence_ids" in evaluate(c,raw)["checks"]

def test_wrong_storyboard_count_fails():
    assert "wrong_scene_count" in evaluate(CASES[2],json.dumps({"scenes":[]}))["checks"]

def test_invalid_json_is_reported():
    assert evaluate(CASES[0],"not json")["valid_json"] is False

def test_fenced_json_parses():
    assert parse_json("json fence".replace("json fence",'\x60\x60\x60json\n{"ok":true}\n\x60\x60\x60')) == {"ok":True}

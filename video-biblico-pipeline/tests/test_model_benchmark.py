import json
from datetime import datetime, timedelta, timezone

import pytest

from scripts import benchmark_models as benchmark


# Keep synthetic quote timestamps valid for the entire test run. The stale-price
# tests override the expiry explicitly so they continue to exercise rejection.
NOW = datetime.now(timezone.utc)


def _price_manifest(tmp_path, *, amount=0.0, zero_basis="verified no-charge quota",
                    valid_until=None):
    verified_at = (NOW - timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    expiry = valid_until or (NOW + timedelta(days=1)).isoformat().replace("+00:00", "Z")
    quotes = {}
    for key, (provider, model, _env, _endpoint) in benchmark.MODELS.items():
        quotes[key] = {
            "provider": provider, "model": model, "currency": "BRL",
            "estimated_cost_brl_per_call": amount,
            "source": "https://provider.example/pricing",
            "verified_at": verified_at,
            "valid_until": expiry, "zero_cost_basis": zero_basis,
            "review": {
                "documentation_source": "https://provider.example/docs",
                "api_source": "https://provider.example/api",
                "model_license_source": "https://provider.example/license",
                "privacy_policy_source": "https://provider.example/privacy",
                "commercial_terms_source": "https://provider.example/terms",
                "data_handling": "Somente fixtures sintéticas; retenção revisada.",
                "commercial_use": True,
                "verified_at": verified_at,
                "valid_until": expiry,
            },
        }
    path = tmp_path / "prices.json"
    path.write_text(json.dumps({"schema_version": 1, "quotes": quotes}), encoding="utf-8")
    return path


def test_gemini_is_primary_fixed_model():
    assert benchmark.MODELS["gemini"][:2] == ("gemini", "gemini-3.8-flash")


def test_three_fixed_benchmark_cases():
    assert [case["id"] for case in benchmark.CASES] == [
        "evidence-bound-facts", "documentary-narration", "hybrid-storyboard"
    ]


def test_valid_evidence_case_passes():
    raw = json.dumps({
        "summary": "Resumo",
        "claims": [{"text": "A descoberta ocorreu entre 1947 e 1956.", "evidence_ids": ["E1"]}],
        "evidence_ids": ["E1"], "unsupported_claims": [], "uncertainties": [],
    })
    assert benchmark.evaluate(benchmark.CASES[0], raw)["schema_ok"]


def test_unknown_evidence_id_fails():
    raw = json.dumps({
        "summary": "x", "claims": [{"text": "x", "evidence_ids": ["E99"]}],
        "evidence_ids": ["E99"], "unsupported_claims": [], "uncertainties": [],
    })
    checks = benchmark.evaluate(benchmark.CASES[0], raw)["checks"]
    assert "invalid_claim_evidence:0" in checks
    assert "invalid_evidence_ids" in checks


def test_wrong_storyboard_count_fails():
    assert "wrong_scene_count" in benchmark.evaluate(
        benchmark.CASES[2], json.dumps({"scenes": []})
    )["checks"]


def test_storyboard_requires_factual_boundary_and_camera():
    raw = json.dumps({"scenes": [{
        "scene_id": "S01", "source_mode": "reconstruction", "visual_description": "Caverna estilizada",
    }]})
    checks = benchmark.evaluate(benchmark.CASES[2], raw)["checks"]
    assert "invalid_scene_field:camera" in checks
    assert "invalid_scene_field:factual_boundary" in checks


def test_narration_word_count_is_checked():
    raw = json.dumps({
        "narration": "Texto curto demais.", "factual_claims": [], "caveats": [], "sources_needed": [],
    })
    assert any(item.startswith("narration_word_count:") for item in benchmark.evaluate(benchmark.CASES[1], raw)["checks"])


def test_invalid_json_is_reported():
    assert benchmark.evaluate(benchmark.CASES[0], "not json")["valid_json"] is False


def test_fenced_json_parses():
    fence = chr(96) * 3
    assert benchmark.parse_json(f"{fence}json\n{{\"ok\":true}}\n{fence}") == {"ok": True}


def test_price_manifest_requires_exact_model_and_current_source(tmp_path):
    quotes = benchmark.load_price_quotes(_price_manifest(tmp_path), ["gemini"], now=NOW)
    assert quotes["gemini"]["model"] == benchmark.MODELS["gemini"][1]
    assert quotes["gemini"]["currency"] == "BRL"


def test_zero_price_requires_explicit_basis(tmp_path):
    with pytest.raises(ValueError, match="custo zero exige"):
        benchmark.load_price_quotes(_price_manifest(tmp_path, zero_basis=""), ["gemini"], now=NOW)


def test_stale_price_is_blocked(tmp_path):
    path = _price_manifest(tmp_path, valid_until="2026-12-17T11:59:59Z")
    with pytest.raises(ValueError, match="expirada"):
        benchmark.load_price_quotes(path, ["gemini"], now=NOW)


def test_price_model_mismatch_is_blocked(tmp_path):
    path = _price_manifest(tmp_path)
    data = json.loads(path.read_text())
    data["quotes"]["gemini"]["model"] = "another-model"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="não corresponde"):
        benchmark.load_price_quotes(path, ["gemini"], now=NOW)


def test_output_path_cannot_escape_pipeline_root():
    with pytest.raises(ValueError, match="não pode sair"):
        benchmark._safe_output_dir("../../outside")


def test_default_run_is_offline_even_with_credentials(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    monkeypatch.setattr(benchmark, "load_dotenv", lambda path: None)
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy")
    monkeypatch.setattr(benchmark.time, "sleep", lambda seconds: None)

    def forbidden(*args, **kwargs):
        raise AssertionError("network call must never occur without --execute")

    monkeypatch.setattr(benchmark, "call_model", forbidden)
    assert benchmark.main(["--output-dir", "reports"]) == 0
    report_path = next((tmp_path / "reports").glob("model-benchmark-*.json"))
    report = json.loads(report_path.read_text())
    assert report["execution_mode"] == "DRY_RUN"
    assert len(report["results"]) == 9
    assert all(row["status"] == "DRY_RUN" for row in report["results"])


def test_execute_requires_price_file(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    with pytest.raises(SystemExit):
        benchmark.main(["--execute", "--output-dir", "reports"])


def test_budget_reservation_happens_before_network_call(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    monkeypatch.setattr(benchmark, "load_dotenv", lambda path: None)
    monkeypatch.setattr(benchmark.time, "sleep", lambda seconds: None)
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")
    price_file = _price_manifest(tmp_path, amount=0.01)
    seen = []

    def fake_call(name, prompt, key, timeout):
        seen.append(name)
        return json.dumps({
            "summary": "Resumo",
            "claims": [{"text": "Fato", "evidence_ids": ["E1"]}],
            "evidence_ids": ["E1"], "unsupported_claims": [], "uncertainties": [],
        }), {"promptTokenCount": 10, "candidatesTokenCount": 20}

    monkeypatch.setattr(benchmark, "call_model", fake_call)
    result = benchmark.main([
        "--execute", "--models", "gemini", "--price-file", str(price_file),
        "--max-calls", "1", "--max-cost-brl", "0.01", "--output-dir", "reports",
    ])
    assert result == 0
    assert seen == ["gemini"]
    report_path = next((tmp_path / "reports").glob("model-benchmark-*.json"))
    report = json.loads(report_path.read_text())
    assert report["budget"]["used"]["llm_calls"] == 1
    assert sum(row["status"] == "BLOCKED_BUDGET" for row in report["results"]) == 1


def test_live_execution_is_bounded_by_zero_incremental_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    monkeypatch.setattr(benchmark, "load_dotenv", lambda path: None)
    monkeypatch.setattr(benchmark.time, "sleep", lambda seconds: None)
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")
    price_file = _price_manifest(tmp_path, amount=0.01)
    calls = []
    monkeypatch.setattr(benchmark, "call_model", lambda *args: calls.append(args) or ("{}", {}))
    result = benchmark.main([
        "--execute", "--models", "gemini", "--price-file", str(price_file),
        "--max-cost-brl", "0", "--output-dir", "reports",
    ])
    assert result == 0
    assert calls == []
    report_path = next((tmp_path / "reports").glob("model-benchmark-*.json"))
    report = json.loads(report_path.read_text())
    assert report["budget"]["used"]["llm_calls"] == 0
    assert report["results"][0]["status"] == "BLOCKED_BUDGET"


def test_max_call_hard_limit_is_enforced():
    with pytest.raises(SystemExit):
        benchmark.main(["--max-calls", "10"])


def test_duplicate_model_selection_is_rejected():
    with pytest.raises(SystemExit):
        benchmark.main(["--models", "gemini,gemini"])


def test_price_estimate_must_be_finite_and_non_negative(tmp_path):
    path = _price_manifest(tmp_path, amount=float("nan"))
    with pytest.raises(ValueError, match="finito"):
        benchmark.load_price_quotes(path, ["gemini"], now=NOW)



def test_provider_documentation_license_and_privacy_review_is_required(tmp_path):
    path = _price_manifest(tmp_path)
    data = json.loads(path.read_text())
    del data["quotes"]["gemini"]["review"]["privacy_policy_source"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="privacy_policy_source"):
        benchmark.load_price_quotes(path, ["gemini"], now=NOW)


def test_stale_provider_terms_review_is_blocked(tmp_path):
    path = _price_manifest(tmp_path)
    data = json.loads(path.read_text())
    data["quotes"]["gemini"]["review"]["valid_until"] = "2026-12-17T11:59:59Z"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="revisão de termos/licença expirada"):
        benchmark.load_price_quotes(path, ["gemini"], now=NOW)


def test_noncommercial_model_is_recorded_as_not_commercially_eligible(tmp_path):
    path = _price_manifest(tmp_path)
    data = json.loads(path.read_text())
    data["quotes"]["gemini"]["review"]["commercial_use"] = False
    path.write_text(json.dumps(data))
    quote = benchmark.load_price_quotes(path, ["gemini"], now=NOW)["gemini"]
    assert quote["provider_review"]["commercial_use"] is False


def test_task_candidates_are_consultative_and_fail_closed():
    case = benchmark.CASES[0]
    provider, model, _, _ = benchmark.MODELS["gemini"]
    row = dict(model_key="gemini", provider=provider, model=model,
               case_id=case["id"], status="COMPLETED",
               dataset_version=benchmark.DATASET_VERSION,
               prompt_sha256=benchmark._sha256(case["prompt"]),
               generation_parameters=benchmark.GENERATION_PARAMETERS,
               max_output_tokens=benchmark.MAX_OUTPUT_TOKENS_EST,
               estimated_cost_brl=0, latency_ms=10,
               price_quote={"provider_review": {"commercial_use": True}},
               raw_output=json.dumps(dict(summary="Resumo", claims=[
                   dict(text="Claim", evidence_ids=["E1"])], evidence_ids=["E1"],
                   unsupported_claims=[], uncertainties=[])))
    result = benchmark.summarize_task_candidates([row])
    assert result[case["id"]]["status"] == "CANDIDATES_FOR_REVIEW"
    assert result[case["id"]]["selected_model"] is None
    assert result["documentary-narration"]["status"] == "INSUFFICIENT_DATA"
    for rows in ([], [row, row], [dict(row, status="DRY_RUN")],
                 [dict(row, estimated_cost_brl=1)], [dict(row, raw_output="invalid")],
                 [dict(row, price_quote={})], [dict(row, price_quote="invalid")],
                 [dict(row, estimated_cost_brl=False)],
                 [dict(row, price_quote={"provider_review": "invalid"})]):
        assert benchmark.summarize_task_candidates(rows)[case["id"]]["status"] == "INSUFFICIENT_DATA"

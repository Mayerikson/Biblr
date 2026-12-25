import importlib.util
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mvp3_routes", ROOT / "scripts" / "mvp3_routes.py")
routes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(routes)
NOW = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)


def run(now=NOW, records=None, **options):
    return {row["tarefa"]: row for row in routes.plan(records or routes.load(), now=now, **options)}


def test_normal_route_uses_approved_style_and_waits_for_the_voice():
    rows = run()
    assert {k: v["opcao"] for k, v in rows.items() if v["status"] == "PASS"} == {
        "roteiro": "gemma-12b", "plano_cenas": "regras-cenas", "cena_animada": "atlas",
        "legenda": "legenda-por-cena", "som": "som-ambiente", "montagem": "ffmpeg"}
    assert rows["fatos"]["status"] == "BLOCKED"
    assert (rows["voz"]["status"], rows["voz"]["opcao"]) == ("NEEDS_APPROVAL", "charon")
    assert run(voice_authorized=True)["voz"]["status"] == "PASS"


@pytest.mark.parametrize("option,task", [("atlas", "cena_animada"), ("charon", "voz"), ("gemma-12b", "roteiro")])
def test_a_missing_option_stops_instead_of_falling_to_a_rejected_one(option, task):
    row = run(without=(option,), voice_authorized=True)[task] if option != "charon" else run(without=(option,))[task]
    assert (row["status"], row["opcao"]) == ("BLOCKED", None)


def test_publication_blocks_the_voice_without_commercial_rights():
    row = run(publish=True, voice_authorized=True)["voz"]
    assert row["status"] == "BLOCKED"
    assert row["recusadas"]["charon"] == "commercial_use_not_verified_or_stale"


def test_expired_price_and_exhausted_budget_block():
    later = run(now=datetime(2027, 1, 2, tzinfo=timezone.utc))
    assert later["voz"]["recusadas"]["charon"] == "price_stale_or_not_yet_valid"
    records = routes.load()
    records["orcamento"]["max_chamadas_llm"] = 1
    assert run(records=records)["roteiro"]["status"] == "BLOCKED"


def test_every_option_is_free_and_explains_its_score():
    records = routes.load()
    assert records["orcamento"]["max_custo_brl"] == 0
    for option in records["multimodal"]["providers"].values():
        assert option["price"]["estimated_cost"] == "0" and option["base_da_nota"]
    with pytest.raises(ValueError):
        run(without=("inexistente",))

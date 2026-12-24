"""Persistent TTS budget checks. All synthesis is simulated."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys
from threading import Barrier

import pytest

from vbp import media, voices
from vbp.obs import StageResult
from vbp.state import State


def _plan(state, key, episode="EP", status="RESERVED", cost=70, ceiling=100):
    return state.plan_tts(episode, "gemini", "observer", [("cena_001", key, cost)],
                          ceiling, status, None)


def test_concurrent_writers_share_one_episode_ceiling(tmp_path):
    path = tmp_path / "state.sqlite3"
    state = State(path)
    barrier = Barrier(2)

    def reserve(key):
        worker = State(path)
        barrier.wait(timeout=5)
        return _plan(worker, key)

    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(reserve, ("a", "b")))
    assert sorted(status for _, status, _ in results) == ["BLOCKED", "RESERVED"]
    with state.conn() as conn:
        assert conn.execute("SELECT SUM(estimated_microusd) FROM tts_jobs").fetchone()[0] == 70
    assert _plan(state, "b", episode="OTHER")[1] == "RESERVED"


def test_process_exit_keeps_uncertain_attempt_and_reservation(tmp_path):
    path = tmp_path / "state.sqlite3"
    result = subprocess.run([sys.executable, "-c", """
import os
import sys
from pathlib import Path
from vbp.state import State
state = State(Path(sys.argv[1]))
run_id, status, _ = state.plan_tts("EP", "gemini", None,
    [("cena_001", "a", 30), ("cena_002", "b", 30)], 100, "RESERVED", None)
assert status == "RESERVED"
state.mark_tts_job(run_id, "cena_001", "RESERVED", "STARTED")
os._exit(17)
""", str(path)], check=False)
    assert result.returncode == 17
    state = State(path)
    _, status, reason = _plan(state, "a", cost=30)
    assert status == "BLOCKED" and "interrompida" in reason
    with state.conn() as conn:
        assert [row[0] for row in conn.execute("SELECT status FROM tts_jobs ORDER BY scene")] == [
            "STARTED", "RESERVED",
        ]


@pytest.fixture
def narration(tmp_path, cfg, monkeypatch):
    cfg["narracao"].update(provedor="elevenlabs", voice_profile="sample", max_cost_usd=0.10)
    context = {
        "settings": {"model": "fake"}, "voice_id": "fake", "api_key": "fake",
        "reference_sha256": "a" * 64,
    }
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: context)
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda *args: 0.06)
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _: 1.0)
    monkeypatch.setattr(voices, "_http", lambda *args: pytest.fail("transporte remoto"))

    def run(*texts, live=True):
        board = {"cenas": [{"id": i, "texto": text} for i, text in enumerate(texts, 1)]}
        return media.make_narration(board, tmp_path / "EP", cfg, live, observer_run_id="obs-1")

    return run, State(cfg.workspace / "estado.sqlite3")


def test_dry_run_and_cache_do_not_consume_and_other_input_hits_cumulative_limit(narration, monkeypatch):
    run, state = narration
    calls = []
    monkeypatch.setattr(voices, "synthesize_selected_voice",
                        lambda text, _: (calls.append(text) or b"mp3", "audio/mpeg"))
    with pytest.raises(StageResult, match="--tts-live"):
        run("Primeira.", live=False)
    first = run("Primeira.")
    assert run("Primeira.")["reaproveitadas"] == 1
    with pytest.raises(StageResult, match="cumulativa"):
        run("Segunda.")
    assert calls == ["Primeira."]
    with state.conn() as conn:
        rows = conn.execute("SELECT * FROM tts_runs ORDER BY rowid").fetchall()
        assert [row["status"] for row in rows] == ["DRY_RUN", "PASS", "PASS", "BLOCKED"]
        assert [row["estimated_microusd"] for row in rows] == [60000, 60000, 0, 60000]
        assert rows[1]["id"] == first["tts_execution_id"]
        assert rows[1]["observer_run_id"] == "obs-1"


def test_ctrl_c_accounts_once_and_releases_unstarted_scenes(narration, cfg, monkeypatch):
    run, state = narration
    cfg["narracao"]["max_cost_usd"] = 0.20

    def interrupted(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(voices, "synthesize_selected_voice", interrupted)
    with pytest.raises(KeyboardInterrupt):
        run("Primeira.", "Segunda.")
    with pytest.raises(StageResult, match="tentativa anterior"):
        run("Primeira.")
    with state.conn() as conn:
        assert [row[0] for row in conn.execute("SELECT status FROM tts_jobs ORDER BY scene")] == [
            "STARTED", "RELEASED",
        ]
        assert conn.execute("SELECT status FROM tts_runs ORDER BY rowid").fetchone()[0] == "CANCELLED"


def test_local_transport_block_releases_reservation_for_safe_retry(narration, monkeypatch):
    run, state = narration

    def blocked(*args):
        raise voices.TTSProductionBlocked("transporte localmente bloqueado")

    monkeypatch.setattr(voices, "synthesize_selected_voice", blocked)
    for _ in range(2):
        with pytest.raises(StageResult, match="localmente bloqueado"):
            run("Primeira.")
    with state.conn() as conn:
        assert [row[0] for row in conn.execute("SELECT status FROM tts_jobs")] == ["RELEASED", "RELEASED"]


def test_cache_only_plan_blocks_concurrently_with_active_reservation(tmp_path):
    db = tmp_path / "state.sqlite3"
    state = State(db)
    reserved = Barrier(2)

    def writer():
        result = _plan(State(db), "new-audio")
        reserved.wait(timeout=5)
        return result

    def reader():
        reserved.wait(timeout=5)
        return State(db).plan_tts("EP", "gemini", "cache", [], 100, "PASS", None)

    with ThreadPoolExecutor(max_workers=2) as workers:
        owner = workers.submit(writer)
        cache = workers.submit(reader)
        run_id, status, _ = owner.result()
        assert status == "RESERVED"
        _, status, reason = cache.result()
    assert status == "BLOCKED"
    assert "reserva TTS ativa" in reason
    with state.conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM tts_jobs").fetchone()[0] == 1
    state.finish_tts(run_id, "CANCELLED", None)
    assert state.plan_tts("EP", "gemini", "cache", [], 100, "PASS", None)[1] == "PASS"


def test_pipeline_holds_episode_lock_until_run_finishes(cfg, monkeypatch):
    from threading import Event

    from vbp.pipeline import Pipeline

    active = Event()
    release = Event()
    first = Pipeline(cfg, echo=False)
    second = Pipeline(cfg, echo=False)

    def in_render(*args):
        active.set()
        assert release.wait(timeout=5)
        return {"status": "PASS"}

    monkeypatch.setattr(first, "_run_episode", in_render)
    monkeypatch.setattr(second, "_run_episode", lambda *args: pytest.fail("episode lock bypassed"))
    with ThreadPoolExecutor(1) as pool:
        run = pool.submit(first.run, "EP")
        try:
            assert active.wait(timeout=5)
            denied = second.run("EP")
            assert denied["status"] == "BLOCKED"
        finally:
            release.set()
        assert run.result(timeout=5)["status"] == "PASS"


def test_charon_free_zero_budget_requires_pinned_route(cfg, tmp_path, monkeypatch):
    import hashlib

    text = "Narração de teste."
    cfg["narracao"].update(provedor="gemini", voice_profile=voices.CHARON_PROFILE, max_cost_usd=0)
    context = {
        "provider": "gemini", "profile_id": voices.CHARON_PROFILE, "voice_name": "Charon",
        "settings": {"model": voices.CHARON_MODEL},
        "reference_sha256": "a" * 64,
        "charon_authorization": {"route": "developer-free",
                                 "text_sha256": frozenset({hashlib.sha256(text.encode()).hexdigest()})},
    }
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: context)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: pytest.fail("live call"))
    board = {"cenas": [{"id": 1, "texto": text}]}
    assert voices.estimate_selected_voice_cost(text, context) == 0
    with pytest.raises(StageResult, match="--tts-live"):
        media.make_narration(board, tmp_path / "EP", cfg, False)
    with State(cfg.workspace / "estado.sqlite3").conn() as conn:
        row = conn.execute("SELECT status, estimated_microusd, ceiling_microusd FROM tts_runs").fetchone()
        assert tuple(row) == ("DRY_RUN", 0, 0)
    context["charon_authorization"].pop("route")
    with pytest.raises(StageResult, match="zero exige"):
        media.make_narration(board, tmp_path / "EP", cfg, False)


def test_charon_free_tickets_bind_route_without_breaking_legacy_payload():
    from dataclasses import replace
    from vbp.voice_authority import CharonDispatch
    legacy = CharonDispatch("op", "a"*64, "owner", "gemini", "Charon",
                            voices.CHARON_MODEL, "b"*64, "episode_narration", "texto", "style")
    free = replace(legacy, route="developer-free")
    assert "route" not in legacy.payload()
    assert free.payload()["route"] == "developer-free"
    assert free.scope_sha256 != legacy.scope_sha256


def test_zero_cost_state_reservation_does_not_release_paid_history(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    run_id, status, _ = _plan(state, "free", cost=0, ceiling=0)
    assert status == "RESERVED"
    state.mark_tts_job(run_id, "cena_001", "RESERVED", "STARTED")
    state.mark_tts_job(run_id, "cena_001", "STARTED", "COMMITTED")
    state.finish_tts(run_id, "PASS", None)
    assert _plan(state, "paid", cost=1, ceiling=0)[1] == "BLOCKED"

def test_reviewed_charon_retry_preserves_original_and_is_single_use(tmp_path):
    from vbp.state import sha256_text
    state = State(tmp_path / "state.sqlite3")
    scene, key = "cena_001", "a" * 64
    model = "gemini-3.8-flash-tts"
    def plan(**kwargs):
        return state.plan_tts("DSS001", "gemini", None, [(scene, key, 0)], 0,
                              "RESERVED", None, model=model, **kwargs)
    old, status, _ = plan()
    assert status == "RESERVED"
    state.mark_tts_job(old, scene, "RESERVED", "STARTED")
    state.finish_tts(old, "FAIL", "uncertain")
    assert plan()[1] == "BLOCKED"
    original = sha256_text("DSS001", scene, key)
    child = sha256_text(original, "reviewed-retry-v1")
    assert plan(retry_reviewer="owner", retry_check=lambda _: None)[1] == "BLOCKED"
    retry, status, _ = plan(retry_reviewer="owner", retry_check=lambda op: "UNCERTAIN" if op == original else None)
    assert status == "RESERVED"
    state.mark_tts_job(retry, scene, "RESERVED", "STARTED")
    state.finish_tts(retry, "FAIL", "uncertain again")
    assert plan(retry_reviewer="owner", retry_check=lambda op: "UNCERTAIN" if op == original else None)[1] == "BLOCKED"
    with state.conn() as conn:
        assert conn.execute("SELECT status FROM tts_jobs WHERE run_id=?", (old,)).fetchone()[0] == "STARTED"
        assert tuple(conn.execute("SELECT original_run_id,retry_run_id,original_operation_id,retry_operation_id,reviewer FROM tts_reviewed_retries").fetchone()) == (old,retry,original,child,"owner")

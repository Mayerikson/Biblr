import pytest

from vbp import global_topic_intelligence as gti
from vbp.research_store import ResearchStore
from vbp.state import State


class FakeResearchStore(ResearchStore):
    def __init__(self, state, rows=None, sources=None):
        super().__init__(state)
        self.rows = rows or []
        self.sources = sources or {}
        self.calls = []

    def initialize(self):
        return None

    def search(self, query, **kwargs):
        self.calls.append((query, kwargs))
        assert kwargs["match"] == "all"
        return self.rows

    def get_source(self, source_id):
        return self.sources.get(source_id)


def test_fuses_trends_alerts_and_profile_scoped_research(tmp_path, monkeypatch):
    state = State(tmp_path / "state.sqlite")
    store = FakeResearchStore(
        state,
        rows=[{
            "evidence_id": "ev-1", "source_id": "src-1",
            "source_title": "Academic paper", "excerpt": "Historical evidence excerpt",
        }],
        sources={"src-1": {"verification_status": "UNVERIFIED"}},
    )
    monkeypatch.setattr(gti.trend_intelligence, "report", lambda *a, **kw: {
        "status": "ok", "candidates": [
            {"topic": "Dead Sea Scrolls", "score": 60, "score_type": "preliminary"}
        ]
    })
    monkeypatch.setattr(gti.alert_intelligence, "list_feeds", lambda state: [
        {"feed_id": "feed-1", "editorial_profile_id": "biblr-biblical"}
    ])
    monkeypatch.setattr(gti.alert_intelligence, "list_entries", lambda state, feed_id, limit: [
        {"entry_id": "alert-1", "title": "New Dead Sea Scrolls discovery",
         "article_url": "https://example.org/news", "first_seen_at": "2026-12-17",
         "research_source_id": None}
    ])
    result = gti.build_report(state, store)
    candidate = result["candidates"][0]
    assert candidate["triage_disposition"] == "prioritize_for_human_review"
    assert candidate["research_coverage"]["distinct_sources"] == 1
    assert candidate["research_coverage"]["verification_status_counts"] == {"UNVERIFIED": 1}
    assert candidate["alert_coverage"]["matching_entries"] == 1
    assert candidate["automated_approval"] is False
    assert store.calls[0][1]["editorial_profile_id"] == "biblr-biblical"


def test_does_not_mix_alerts_from_other_editorial_profiles(tmp_path, monkeypatch):
    state = State(tmp_path / "state.sqlite")
    store = FakeResearchStore(state)
    monkeypatch.setattr(gti.trend_intelligence, "report", lambda *a, **kw: {
        "status": "ok", "candidates": [{"topic": "Quantum computing", "score": 10}]
    })
    monkeypatch.setattr(gti.alert_intelligence, "list_feeds", lambda state: [
        {"feed_id": "biblical", "editorial_profile_id": "biblr-biblical"},
        {"feed_id": "history", "editorial_profile_id": "biblr-history"},
    ])
    requested = []
    def entries(state, feed_id, limit):
        requested.append(feed_id)
        return []
    monkeypatch.setattr(gti.alert_intelligence, "list_entries", entries)
    result = gti.build_report(state, store)
    assert requested == ["biblical"]
    assert result["coverage"]["monitored_feeds_for_profile"] == 1


def test_rejects_inactive_profile_and_invalid_limits(tmp_path):
    state = State(tmp_path / "state.sqlite")
    store = FakeResearchStore(state)
    with pytest.raises(gti.GlobalTopicIntelligenceError):
        gti.build_report(state, store, editorial_profile_id="biblr-history")
    with pytest.raises(gti.GlobalTopicIntelligenceError):
        gti.build_report(state, store, limit=0)
    with pytest.raises(gti.GlobalTopicIntelligenceError):
        gti.build_report(state, store, evidence_per_topic=11)


def test_title_match_does_not_accept_unrelated_alerts():
    assert gti._alert_matches("Dead Sea Scrolls", "New Dead Sea Scrolls study")
    assert not gti._alert_matches("Dead Sea Scrolls", "Quantum computing breakthrough")


def test_registry_report_keeps_legacy_triage_separate(tmp_path, monkeypatch, capsys):
    import json
    from types import SimpleNamespace
    from vbp import cli

    manifest = tmp_path / "registry.json"
    manifest.write_text('{"schema_version":1,"sources":[],"topics":[]}', encoding="utf-8")
    monkeypatch.setattr(cli, "_state", lambda cfg: object())
    monkeypatch.setattr(cli.research_cli, "ResearchStore", lambda state: object())
    legacy = {"status": "ok", "candidates": [{"topic": "unverified", "score": 100}]}
    monkeypatch.setattr(cli.global_topic_intelligence, "build_report", lambda *a, **kw: legacy)
    args = SimpleNamespace(profile="biblr-biblical", target_month="2027-01", limit=10,
                           evidence_per_topic=5, registry_manifest=manifest, registry_observations=None)
    assert cli.cmd_topics(None, args) == 4
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "NO_DATA"
    assert report["opportunity_score"] is None
    assert report["ranking_authorized"] is False
    assert report["legacy_triage_not_governed"] == legacy


def test_invalid_manifest_does_not_open_database(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from vbp import cli

    manifest = tmp_path / "invalid.json"
    manifest.write_text("{}", encoding="utf-8")
    def fail(cfg):
        pytest.fail("state opened before manifest validation")
    monkeypatch.setattr(cli, "_state", fail)
    assert cli.cmd_topics(None, SimpleNamespace(registry_manifest=manifest, registry_observations=None)) == 2

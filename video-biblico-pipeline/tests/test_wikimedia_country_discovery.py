import copy
import hashlib
import json
from datetime import date, datetime, timedelta, timezone

import pytest

from vbp import cli, wikimedia_country_discovery as geo
from vbp.intelligence_registry import Alias, CanonicalTopic, CanonicalTopicRegistry

AS_OF = date(2026, 12, 20)
DAY = date(2026, 12, 18)
STAMP = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
ARTICLES = [
    {"article": "Livro_de_Rute", "project": "pt.wikipedia", "rank": 2, "views_ceil": 4000},
    {"article": "Book_of_Ruth", "project": "en.wikipedia.org", "rank": 3, "views_ceil": 3800},
    {"article": "Livro_de_Rute", "project": "es.wikipedia", "rank": 4, "views_ceil": 2000},
    {"article": "Synthetic_Page", "project": "hi.wikipedia", "rank": 1, "views_ceil": 6000},
    {"article": "%E3%83%AB%E3%83%84%E8%A8%98", "project": "ja.wikipedia", "rank": 7, "views_ceil": 1500},
]


def doc(country="BR", articles=None):
    return {"items": [{"country": country, "access": "all-access", "year": "2026",
                       "month": "12", "day": "18",
                       "articles": copy.deepcopy(ARTICLES if articles is None else articles)}]}


def raw(value):
    return json.dumps(value, ensure_ascii=True).encode()


def snapshot(value=None, **kwargs):
    args = dict(country="BR", day=DAY, captured_at=STAMP)
    args.update(kwargs)
    return geo.convert(raw(doc() if value is None else value), **args)


def registry():
    return CanonicalTopicRegistry([
        CanonicalTopic("ruth", "Synthetic topic mapping", (
            Alias("pt-BR", "Livro de Rute"), Alias("en", "Book of Ruth"),
            Alias("ja", "ルツ記"),
        ), "synthetic"),
        CanonicalTopic("ambiguous", "Synthetic collision", (
            Alias("en", "Book of Ruth"),), "synthetic"),
    ])


def test_plan_two_same_day_countries_and_no_network_grant():
    packet = geo.plan(AS_OF)
    assert packet == geo.plan(AS_OF, ["BR", "US"])
    assert packet["planned_requests"] == 2
    assert [r["country"] for r in packet["requests"]] == ["BR", "US"]
    assert all(r["day"] == DAY.isoformat() for r in packet["requests"])
    assert packet["requests"][0]["url"] == (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country/BR/all-access/2026/12/18")
    assert packet["requests"][0]["request_sha256"] == hashlib.sha256(
        packet["requests"][0]["url"].encode()).hexdigest()
    assert not packet["live_authorized"] and not packet["ranking_authorized"]
    assert geo.plan(AS_OF, ("IN", "JP"))["plan_sha256"] != packet["plan_sha256"]


@pytest.mark.parametrize("countries", [[], ["BR", "US", "JP"], ["BR", "BR"],
                                       ["ZZ"], ["br"], ["../BR"], ["BR", None], "BR"])
def test_invalid_plan_countries(countries):
    with pytest.raises(ValueError):
        geo.plan(AS_OF, countries)


def test_country_and_edition_independent_and_provider_metrics_not_exact():
    s = snapshot()
    result = s.report()
    assert s.country == "BR" and result["payload_sha256"] == hashlib.sha256(raw(doc())).hexdigest()
    assert s.articles[0].project == "hi.wikipedia"
    assert s.articles[-1].title == "ルツ記"
    assert result["coverage"] == "censored_top_list"
    assert result["view_metric"] == "approximate_views_ceil"
    assert "observations" not in result and not result["ranking_authorized"]
    assert [r.provider_rank for r in s.articles] == [1, 2, 3, 4, 7]
    assert geo.page_membership(s, project="en.wikipedia", article="Book_of_Ruth") == {
        "status": "LISTED", "provider_rank": 3, "views_ceil": 3800}
    assert geo.page_membership(s, project="pt.wikipedia", article="Outro_tema") == {
        "status": "NOT_LISTED_UNKNOWN", "provider_rank": None, "views_ceil": None}


def test_topic_resolution_by_actual_edition_not_country_and_no_aggregation():
    matched = geo.match_topics(snapshot(), registry())
    assert matched["counts"] == {
        "MATCHED": 2, "AMBIGUOUS": 1, "UNRESOLVED": 1, "UNSUPPORTED_EDITION": 1}
    assert [r["edition_alias_locale"] for r in matched["matches"]] == ["pt-BR", "en", "ja"]
    assert matched["matches"][1]["identity"]["status"] == "AMBIGUOUS"
    assert matched["matches"][1]["identity"]["topic_id"] is None
    assert not matched["ranking_authorized"] and "score" not in matched


@pytest.mark.parametrize("value", [{"items": []}, doc(articles=[])])
def test_empty_list_means_unknown_not_zero(value):
    s = snapshot(value)
    assert s.report()["status"] == "NO_LIST_DATA_UNKNOWN"
    assert not s.articles
    assert geo.page_membership(s, project="pt.wikipedia", article="Livro_de_Rute")["views_ceil"] is None


@pytest.mark.parametrize("change", [
    lambda x: x["items"][0].update(country="US"),
    lambda x: x["items"][0].update(access="desktop"),
    lambda x: x["items"][0].update(year=2026),
    lambda x: x["items"][0].update(day="19"),
    lambda x: x["items"][0].update(month="11"),
    lambda x: x["items"].append(copy.deepcopy(x["items"][0])),
    lambda x: x["items"][0]["articles"].append(copy.deepcopy(ARTICLES[0])),
    lambda x: x["items"][0]["articles"].append({**ARTICLES[0], "rank": 10, "article":"Livro%20de%20Rute"}),
    lambda x: x["items"][0]["articles"][0].update(rank=True),
    lambda x: x["items"][0]["articles"][0].update(rank=1001),
    lambda x: x["items"][0]["articles"][0].update(views_ceil=1000),
    lambda x: x["items"][0]["articles"][0].update(views_ceil=True),
    lambda x: x["items"][0]["articles"][0].update(views_ceil=1001.2),
    lambda x: x["items"][0]["articles"][0].update(views_ceil=2**63),
    lambda x: x["items"][0]["articles"][0].update(article="%FF"),
    lambda x: x["items"][0]["articles"][0].update(article="%ZZ"),
    lambda x: x["items"][0]["articles"][0].update(article="%0A"),
    lambda x: x["items"][0]["articles"][0].update(project="https://example.org"),
    lambda x: x["items"][0]["articles"][0].update(project="en.org"),
    lambda x: x["items"][0]["articles"][0].update(views=4000),
    lambda x: x.update(other="unexpected"),
    lambda x: x["items"][0].update(articles=[ARTICLES[0]] * 1001),
])
def test_fail_closed_schema_and_provenance(change):
    value = doc()
    change(value)
    with pytest.raises(ValueError):
        snapshot(value)


@pytest.mark.parametrize("payload", [b"\xff", b'{"items":[],"items":[]}',
                                     b'{"items":[NaN]}', b"x" * (geo.MAX_BYTES + 1)])
def test_invalid_payload_bytes(payload):
    with pytest.raises(ValueError):
        geo.convert(payload, country="BR", day=DAY, captured_at=STAMP)


@pytest.mark.parametrize("stamp", [STAMP.replace(tzinfo=None), STAMP - timedelta(days=2)])
def test_capture_time(stamp):
    with pytest.raises(ValueError):
        snapshot(captured_at=stamp)


def test_full_1000_row_list_supported_without_silent_truncation():
    rows = [{"article": f"Synthetic_{i}", "project": "en.wikipedia",
             "rank": i, "views_ceil": 3000} for i in range(1, 1001)]
    s = snapshot(doc(articles=rows))
    assert len(s.articles) == 1000 and s.articles[-1].provider_rank == 1000


def test_replay_isolated_country_failure_no_zero_or_retry(tmp_path):
    packet = geo.plan(AS_OF)
    (tmp_path / packet["requests"][0]["fixture"]).write_bytes(raw(doc()))
    report = geo.replay(AS_OF, ("BR", "US"), tmp_path, captured_at=STAMP, registry=registry())
    assert report["status"] == "PARTIAL"
    assert report["results"][0]["status"] == "AVAILABLE"
    failure = report["results"][1]
    assert failure["country"] == "US" and failure["returned_articles"] is None
    assert failure["views_ceil"] is None and report["live_requests"] == 0


def test_candidate_matrix_keeps_page_identity_and_separate_markets(tmp_path):
    packet = geo.plan(AS_OF)
    (tmp_path / packet["requests"][0]["fixture"]).write_bytes(raw(doc()))
    us_rows = [{**ARTICLES[0], "project": "pt.wikipedia.org", "rank": 1, "views_ceil": 7000},
               {"article": "Entirely_New_Page", "project": "en.wikipedia", "rank": 2, "views_ceil": 5000}]
    (tmp_path / packet["requests"][1]["fixture"]).write_bytes(raw(doc("US", us_rows)))
    result = geo.replay(AS_OF, ("BR", "US"), tmp_path, captured_at=STAMP,
                        registry=registry(), registry_sha256="c" * 64, include_candidate_matrix=True)
    matrix = result["candidate_matrix"]
    assert matrix["candidate_count"] == 6 and matrix["registry_sha256"] == "c" * 64
    assert matrix["identity_counts"] == {"MATCHED": 2, "AMBIGUOUS": 1, "UNRESOLVED": 2,
                                         "UNSUPPORTED_EDITION": 1, "REGISTRY_NOT_PROVIDED": 0}
    rows = {(r["project"], r["title"]): r for r in matrix["candidates"]}
    assert list(rows) == sorted(rows)
    ruth = rows[("pt.wikipedia", "Livro de Rute")]
    assert ruth["country_evidence"] == [
        {"country": "BR", "status": "LISTED", "provider_rank": 2, "views_ceil": 4000},
        {"country": "US", "status": "LISTED", "provider_rank": 1, "views_ceil": 7000}]
    assert ruth["identity"]["topic_id"] == "ruth"
    assert rows[("es.wikipedia", "Livro de Rute")]["page_id"] != ruth["page_id"]
    new_page = rows[("en.wikipedia", "Entirely New Page")]
    assert new_page["identity"]["status"] == "UNRESOLVED" and new_page["editorial_state"] == "REVIEW_REQUIRED"
    assert new_page["country_evidence"][0]["status"] == "NOT_LISTED_UNKNOWN"
    assert new_page["country_evidence"][0]["views_ceil"] is None
    assert len({row["page_id"] for row in rows.values()}) == 6
    assert all(not matrix[key] for key in ("editorial_score_computed", "ranking_authorized", "source_homologated", "live_requests"))
    assert all(row["editorial_state"] == "REVIEW_REQUIRED" for row in rows.values())


@pytest.mark.parametrize("other", [None, {"items": []}, doc("US", [])])
def test_matrix_distinguishes_unavailable_list_from_absent_page(tmp_path, other):
    packet = geo.plan(AS_OF)
    (tmp_path / packet["requests"][0]["fixture"]).write_bytes(raw(doc()))
    if other is not None:
        (tmp_path / packet["requests"][1]["fixture"]).write_bytes(raw(other))
    result = geo.replay(AS_OF, ("BR", "US"), tmp_path, captured_at=STAMP, include_candidate_matrix=True)
    matrix = result["candidate_matrix"]
    assert result["status"] == "PARTIAL" and matrix["candidate_count"] == 5
    assert matrix["country_lists"][1]["status"] == (
        "FIXTURE_UNAVAILABLE_OR_INVALID" if other is None else "NO_LIST_DATA_UNKNOWN")
    assert matrix["identity_counts"]["REGISTRY_NOT_PROVIDED"] == 4
    for row in matrix["candidates"]:
        assert row["country_evidence"][1] == {"country": "US", "status": "COUNTRY_LIST_UNAVAILABLE_UNKNOWN",
                                               "provider_rank": None, "views_ceil": None}


def test_matrix_preserves_two_full_lists_without_truncation(tmp_path):
    packet = geo.plan(AS_OF)
    for req in packet["requests"]:
        rows = [{"article": f"Synthetic_{req['country']}_{i}", "project": "en.wikipedia",
                 "rank": i, "views_ceil": 3000} for i in range(1, 1001)]
        (tmp_path / req["fixture"]).write_bytes(raw(doc(req["country"], rows)))
    matrix = geo.replay(AS_OF, ("BR", "US"), tmp_path, captured_at=STAMP,
                        include_candidate_matrix=True)["candidate_matrix"]
    assert matrix["candidate_count"] == 2000 and len(matrix["candidates"]) == 2000
    assert len({row["page_id"] for row in matrix["candidates"]}) == 2000


def test_cli_plan_and_replay_before_runtime_config(tmp_path, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("offline geographic discovery touched runtime config/state")
    monkeypatch.setattr(cli, "load_config", forbidden)
    monkeypatch.setattr(cli, "_state", forbidden)
    args = ["sources", "country-discovery", "--as-of", AS_OF.isoformat()]
    assert cli.main(args) == 0
    packet = json.loads(capsys.readouterr().out)
    for req in packet["requests"]:
        (tmp_path / req["fixture"]).write_bytes(raw(doc(req["country"])))
    assert cli.main(args + ["--replay-dir", str(tmp_path)]) == 2
    capsys.readouterr()
    assert cli.main(args + ["--candidate-matrix"]) == 2
    capsys.readouterr()
    assert cli.main(args + ["--replay-dir", str(tmp_path), "--captured-at", STAMP.isoformat()]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "PASS" and result["live_requests"] == 0
    assert [r["country"] for r in result["results"]] == ["BR", "US"]
    assert "candidate_matrix" not in result
    assert cli.main(args + ["--replay-dir", str(tmp_path), "--captured-at", STAMP.isoformat(), "--candidate-matrix"]) == 0
    assert json.loads(capsys.readouterr().out)["candidate_matrix"]["candidate_count"] == 5
    with pytest.raises(SystemExit, match="2"):
        cli.main(args + ["--confirm-network"])


def test_real_provider_ties_and_bare_projects():
    rows = [{"article": "A", "project": "pt.wikipedia", "rank": 5, "views_ceil": 1200},
            {"article": "B", "project": "wikifunctions", "rank": 5, "views_ceil": 1200}]
    body = {"items": [{"country": "BR", "access": "all-access", "year": "2026", "month": "12", "day": "01", "articles": rows}]}
    stamp = datetime(2026, 12, 25, tzinfo=timezone.utc)
    snap = geo.convert(json.dumps(body).encode(), country="BR", day=date(2026, 12, 1), captured_at=stamp)
    assert [a.provider_rank for a in snap.articles] == [5, 5]
    rows[1]["views_ceil"] = 1100
    with pytest.raises(ValueError):
        geo.convert(json.dumps(body).encode(), country="BR", day=date(2026, 12, 1), captured_at=stamp)

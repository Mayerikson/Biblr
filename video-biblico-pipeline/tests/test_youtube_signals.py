import importlib.util
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("youtube_signals", ROOT / "scripts" / "youtube_signals.py")
yt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yt)
KEY = "chave-de-teste-nao-real"
ARGS = ["coletar", "--mercado", "br-youtube-horizontal", "--confirm-network", "--saida"]


class Fake:
    """Respostas sintéticas no formato da API."""

    def __init__(self, fail_at=None):
        self.urls, self.fail_at = [], fail_at

    def __call__(self, url, key):
        assert key == KEY and KEY not in url
        self.urls.append(url)
        if self.fail_at == len(self.urls):
            raise yt.Stop("HTTP 403: quotaExceeded")
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        kind = urlsplit(url).path.rsplit("/", 1)[1]
        if kind == "search":
            assert query["regionCode"] == "BR" and query["relevanceLanguage"] == "pt" and query["type"] == "video"
            items = [{"id": {"videoId": f"video{len(self.urls):03d}"}}, {"id": {"videoId": "comum0001"}}]
        elif kind == "videos":
            items = [{"id": i, "snippet": {"title": "<script>x</script>", "channelId": "c1", "channelTitle": "Canal", "publishedAt": "2026-01-02T00:00:00Z"},
                      "contentDetails": {"duration": "PT3M"}, "statistics": {"viewCount": "77"}} for i in query["id"].split(",")]
        else:
            items = [{"id": "c1", "snippet": {"title": "Canal"}, "statistics": {"hiddenSubscriberCount": True}}]
        return json.dumps({"items": items}).encode()


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", KEY)
    monkeypatch.setattr(yt, "inside_git", lambda folder: False)


def test_collection_stays_raw_within_limits_and_never_shows_the_key(tmp_path, capsys):
    fake, out = Fake(), tmp_path / "out"
    assert yt.main([*ARGS, str(out)], get=fake) == 0
    data = json.loads((out / "youtube.json").read_text(encoding="utf-8"))
    assert data["uso"] == {"buscas": 60, "unidades": 3, "buscas_previstas": 60, "parou_por": None}
    assert data["videos"]["comum0001"]["statistics"] == {"viewCount": "77"}  # como veio, sem conta própria
    page = (out / "youtube.html").read_text(encoding="utf-8")
    log = "".join(capsys.readouterr())
    assert "<script>" not in page and "não informado" in page and "Apague este arquivo" in page
    assert all(KEY not in text for text in (page, log, json.dumps(data)))
    assert "77" not in log and "comum0001" not in log
    assert yt.main([*ARGS, str(out)], get=fake) == 2  # não sobrescreve


def test_quota_refusal_stops_searching_and_keeps_what_arrived(tmp_path):
    fake = Fake(fail_at=3)
    assert yt.main([*ARGS, str(tmp_path / "o")], get=fake) == 3
    data = json.loads((tmp_path / "o" / "youtube.json").read_text(encoding="utf-8"))
    assert data["uso"]["parou_por"] == "HTTP 403: quotaExceeded" and len(data["listas"]) == 2
    assert sum("/search?" in u for u in fake.urls) == 3


def test_own_ceiling_is_checked_before_the_request():
    fake = Fake()
    api = yt.Api(KEY, 1, 1, fake)
    query = yt.searches(yt.load("br-youtube-horizontal"), yt.datetime.now(yt.timezone.utc))[0]["params"]
    api.call("search", **query)
    with pytest.raises(yt.Stop):
        api.call("search", **query)
    assert len(fake.urls) == 1
    with pytest.raises(ValueError):
        api.call("playlists")


def test_missing_key_and_git_folder_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(yt, "inside_git", lambda folder: True)
    assert yt.main([*ARGS, str(tmp_path / "a")], get=Fake()) == 2
    monkeypatch.setattr(yt, "inside_git", lambda folder: False)
    monkeypatch.delenv("YOUTUBE_API_KEY")
    assert yt.main([*ARGS, str(tmp_path / "b")], get=Fake()) == 2 and not (tmp_path / "b").exists()

import pytest
from vbp.alert_intelligence import AlertIntelligenceError,collect_feed,import_entry,list_entries,list_feeds,parse_feed,register_feed
from vbp.research_discovery import FetchResult
from vbp.research_store import ResearchStore
from vbp.state import State
RSS=b"""<rss version="2.0"><channel><item><title>Qumran update</title><link>https://example.org/qumran</link><guid>urn:q1</guid><description><![CDATA[<b>New</b> study]]></description></item></channel></rss>"""
ATOM=b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>urn:a1</id><title>Scrolls study</title><link href="https://example.org/scrolls"/><updated>2026-12-17T10:00:00Z</updated></entry></feed>"""
class FakeFetcher:
 def __init__(self,data=RSS,kind="application/rss+xml"):self.data=data;self.kind=kind
 def fetch(self,url):return FetchResult(url,self.kind,self.data)
def test_parse_rss_atom_and_markup():
 r=parse_feed(RSS,"https://alerts.example/feed","application/rss+xml")
 assert r[0]["title"]=="Qumran update" and r[0]["summary"]=="New study"
 a=parse_feed(ATOM,"https://alerts.example/feed","application/atom+xml")
 assert a[0]["url"]=="https://example.org/scrolls"
@pytest.mark.parametrize("payload,kind",[(b"","application/rss+xml"),(b"<rss>","application/rss+xml"),(b"<!DOCTYPE rss [<!ENTITY x 'a'>]><rss/>","application/rss+xml"),(b"<html/>","text/html"),(b"<rss><channel><item><title>x</title><link>file:///etc/passwd</link></item></channel></rss>","application/rss+xml")])
def test_parse_feed_rejects_bad_xml_and_unsafe_links(payload,kind):
 with pytest.raises(AlertIntelligenceError):parse_feed(payload,"https://alerts.example/feed",kind)
def test_register_feed_redacts_private_feed_url_and_is_idempotent(tmp_path):
 s=State(tmp_path/"state.sqlite");url="https://www.google.com/alerts/feeds/private-id/secret-id"
 a=register_feed(s,url,"Qumran");b=register_feed(s,url,"Qumran")
 assert a["feed_id"]==b["feed_id"] and a["registered"] and not b["registered"]
 assert "feed_url" not in list_feeds(s)[0] and url not in str(list_feeds(s))
def test_register_rejects_draft_profile_or_credentials(tmp_path):
 s=State(tmp_path/"state.sqlite")
 with pytest.raises(AlertIntelligenceError):register_feed(s,"https://example.org/feed","History",editorial_profile_id="biblr-history")
 with pytest.raises(AlertIntelligenceError):register_feed(s,"https://user:pass@example.org/feed","bad")
def test_collect_deduplicates_and_records_import_candidate(tmp_path):
 s=State(tmp_path/"state.sqlite");f=register_feed(s,"https://alerts.example/feed","Qumran")
 a=collect_feed(s,f["feed_id"],fetcher=FakeFetcher(),fetched_at="2026-12-17T12:00:00Z")
 b=collect_feed(s,f["feed_id"],fetcher=FakeFetcher(),fetched_at="2026-12-17T12:10:00Z")
 assert a["entries_new"]==1 and b["entries_new"]==0
 assert len(list_entries(s,f["feed_id"]))==1
def test_failed_collect_does_not_leak_url(tmp_path):
 s=State(tmp_path/"state.sqlite");url="https://alerts.example/private";f=register_feed(s,url,"private")
 class Broken:
  def fetch(self,url):raise OSError("secret "+url)
 result=collect_feed(s,f["feed_id"],fetcher=Broken())
 assert result["status"]=="error" and url not in str(result)
def test_import_entry_reuses_research_store_and_is_idempotent(tmp_path,monkeypatch):
 from vbp import alert_intelligence
 s=State(tmp_path/"state.sqlite");rs=ResearchStore(s);f=register_feed(s,"https://alerts.example/feed","Qumran")
 collect_feed(s,f["feed_id"],fetcher=FakeFetcher());entry=list_entries(s,f["feed_id"])[0];calls=[]
 def fake_ingest(store,url,title,**kw):calls.append(url);return {"source_id":"src-imported"}
 monkeypatch.setattr(alert_intelligence,"ingest_url",fake_ingest)
 a=import_entry(s,rs,entry["entry_id"]);b=import_entry(s,rs,entry["entry_id"])
 assert a["status"]=="imported" and a["verification_status"]=="UNVERIFIED"
 assert b["status"]=="already_imported" and len(calls)==1

"""Curated RSS/Atom alert intake; signals remain unverified until reviewed."""
from __future__ import annotations
import hashlib, json, re, sqlite3, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit
from .editorial_profiles import load_profile
from .research_discovery import SafeWebFetcher, ResearchDiscoveryError
from .research_store import ResearchStore
from .research_cli import ingest_url

MAX_BYTES=1_000_000
MAX_ENTRIES=500
ATOM="{http://www.w3.org/2005/Atom}"
XML_TYPES={"application/rss+xml","application/atom+xml","application/xml","text/xml"}
SCHEMA="""
CREATE TABLE IF NOT EXISTS alert_feeds(
 feed_id TEXT PRIMARY KEY, feed_url TEXT NOT NULL, label TEXT NOT NULL,
 editorial_profile_id TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS alert_runs(
 run_id TEXT PRIMARY KEY, feed_id TEXT NOT NULL, fetched_at TEXT NOT NULL,
 status TEXT NOT NULL, entries_seen INTEGER NOT NULL, entries_new INTEGER NOT NULL,
 payload_sha256 TEXT, error_code TEXT
);
CREATE TABLE IF NOT EXISTS alert_entries(
 entry_id TEXT PRIMARY KEY, feed_id TEXT NOT NULL, source_key_hash TEXT NOT NULL,
 title TEXT NOT NULL, article_url TEXT NOT NULL, published_at TEXT,
 summary TEXT NOT NULL, payload_sha256 TEXT NOT NULL, first_seen_at TEXT NOT NULL,
 UNIQUE(feed_id,source_key_hash)
);
CREATE TABLE IF NOT EXISTS alert_imports(
 entry_id TEXT PRIMARY KEY, research_source_id TEXT NOT NULL, imported_at TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS alert_runs_immutable_update BEFORE UPDATE ON alert_runs
BEGIN SELECT RAISE(ABORT,'alert runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS alert_runs_immutable_delete BEFORE DELETE ON alert_runs
BEGIN SELECT RAISE(ABORT,'alert runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS alert_entries_immutable_update BEFORE UPDATE ON alert_entries
BEGIN SELECT RAISE(ABORT,'alert entries are append-only'); END;
CREATE TRIGGER IF NOT EXISTS alert_entries_immutable_delete BEFORE DELETE ON alert_entries
BEGIN SELECT RAISE(ABORT,'alert entries are append-only'); END;
CREATE TRIGGER IF NOT EXISTS alert_imports_immutable_update BEFORE UPDATE ON alert_imports
BEGIN SELECT RAISE(ABORT,'alert imports are append-only'); END;
CREATE TRIGGER IF NOT EXISTS alert_imports_immutable_delete BEFORE DELETE ON alert_imports
BEGIN SELECT RAISE(ABORT,'alert imports are append-only'); END;
"""
class AlertIntelligenceError(ValueError): pass
class _Text(HTMLParser):
 def __init__(self): super().__init__(convert_charrefs=True); self.parts=[]
 def handle_data(self,data): self.parts.append(data)
 def clean(self,value,limit):
  if not value:return ""
  self.feed(value); self.close()
  return " ".join(" ".join(self.parts).split())[:limit]
def _now():
 return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def _txt(value,limit):
 p=_Text()
 try:return p.clean(value or "",limit)
 except Exception:return " ".join((value or "").split())[:limit]
def _url(value,base):
 target=urljoin(base,(value or "").strip()); p=urlsplit(target)
 if p.scheme not in {"http","https"} or not p.hostname or p.username or p.password or len(target)>2048:
  raise AlertIntelligenceError("URL de artigo inválida")
 return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path,p.query,""))
def parse_feed(payload,base_url,content_type):
 if not isinstance(payload,bytes) or not payload or len(payload)>MAX_BYTES: raise AlertIntelligenceError("feed vazio ou acima de 1 MB")
 if content_type not in XML_TYPES: raise AlertIntelligenceError("tipo de conteúdo não é RSS/Atom/XML")
 if b"<!DOCTYPE" in payload[:4096].upper() or b"<!ENTITY" in payload[:4096].upper(): raise AlertIntelligenceError("DTD/entities bloqueados")
 try:root=ET.fromstring(payload)
 except ET.ParseError as exc:raise AlertIntelligenceError("XML inválido") from exc
 rows=[]
 if root.tag==ATOM+"feed":
  for e in root.findall(ATOM+"entry")[:MAX_ENTRIES]:
   links=[x for x in e.findall(ATOM+"link") if x.attrib.get("rel","alternate") in {"","alternate"} and x.attrib.get("href")]
   title=_txt(e.findtext(ATOM+"title"),500)
   if title and links:
    rows.append({"title":title,"url":_url(links[0].attrib["href"],base_url),"key":_txt(e.findtext(ATOM+"id"),1000) or links[0].attrib["href"],"published":_txt(e.findtext(ATOM+"published") or e.findtext(ATOM+"updated"),100),"summary":_txt(e.findtext(ATOM+"summary") or e.findtext(ATOM+"content"),2000)})
 elif root.tag.lower()=="rss":
  ch=root.find("channel")
  if ch is None:raise AlertIntelligenceError("RSS sem channel")
  for e in ch.findall("item")[:MAX_ENTRIES]:
   title=_txt(e.findtext("title"),500); link=e.findtext("link") or ""
   if title and link:
    rows.append({"title":title,"url":_url(link,base_url),"key":_txt(e.findtext("guid"),1000) or link,"published":_txt(e.findtext("pubDate"),100),"summary":_txt(e.findtext("description"),2000)})
 else:raise AlertIntelligenceError("formato esperado: RSS 2.0 ou Atom")
 return rows
def initialize(state):
 with state.conn() as c:c.executescript(SCHEMA)
def register_feed(state,url,label,*,editorial_profile_id="biblr-biblical"):
 if not isinstance(url,str) or len(url)>2048:raise AlertIntelligenceError("URL inválida")
 p=urlsplit(url.strip())
 if p.scheme not in {"http","https"} or not p.hostname or p.username or p.password:raise AlertIntelligenceError("feed deve ser HTTP(S) sem credenciais")
 if not isinstance(label,str) or not label.strip() or len(label)>120:raise AlertIntelligenceError("label inválida")
 try:profile=load_profile(editorial_profile_id,require_active=True)
 except ValueError as exc:raise AlertIntelligenceError("perfil inexistente ou não ativo") from exc
 initialize(state); feed_id=hashlib.sha256((profile.profile_id+"\0"+url.strip()).encode()).hexdigest()[:24]; now=_now()
 with state.conn() as c:
  exists=c.execute("SELECT 1 FROM alert_feeds WHERE feed_id=?",(feed_id,)).fetchone()
  if not exists:c.execute("INSERT INTO alert_feeds VALUES(?,?,?,?,?)",(feed_id,url.strip(),label.strip(),profile.profile_id,now))
 return {"feed_id":feed_id,"label":label.strip(),"editorial_profile_id":profile.profile_id,"registered":not bool(exists),"feed_url_redacted":True}
def list_feeds(state):
 initialize(state)
 with state.conn() as c:rows=c.execute("""SELECT f.feed_id,f.label,f.editorial_profile_id,f.created_at,(SELECT COUNT(*) FROM alert_entries e WHERE e.feed_id=f.feed_id) entries,(SELECT MAX(fetched_at) FROM alert_runs r WHERE r.feed_id=f.feed_id) last_checked FROM alert_feeds f ORDER BY f.created_at""").fetchall()
 return [dict(x) for x in rows]
def collect_feed(state,feed_id,*,fetcher=None,fetched_at=None):
 initialize(state)
 with state.conn() as c:feed=c.execute("SELECT * FROM alert_feeds WHERE feed_id=?",(feed_id,)).fetchone()
 if not feed:raise AlertIntelligenceError("feed não encontrado")
 now=fetched_at or _now(); run_id=hashlib.sha256((feed_id+"|"+now).encode()).hexdigest()[:24]
 try:
  response=(fetcher or SafeWebFetcher(max_bytes=MAX_BYTES)).fetch(feed["feed_url"])
  rows=parse_feed(response.data,response.url,response.content_type); digest=hashlib.sha256(response.data).hexdigest(); added=0
  with state.conn() as c:
   c.execute("BEGIN IMMEDIATE")
   for row in rows:
    keyhash=hashlib.sha256(row["key"].encode()).hexdigest(); entry_id=hashlib.sha256((feed_id+"|"+keyhash).encode()).hexdigest()[:24]
    ph=hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    cur=c.execute("""INSERT OR IGNORE INTO alert_entries VALUES(?,?,?,?,?,?,?,?,?)""",(entry_id,feed_id,keyhash,row["title"],row["url"],row["published"],row["summary"],ph,now))
    added+=max(cur.rowcount,0)
   c.execute("INSERT INTO alert_runs VALUES(?,?,?,'ok',?,?,?,NULL)",(run_id,feed_id,now,len(rows),added,digest))
  return {"status":"ok","feed_id":feed_id,"label":feed["label"],"entries_seen":len(rows),"entries_new":added,"payload_sha256":digest,"fetched_at":now}
 except (AlertIntelligenceError,ResearchDiscoveryError,OSError,sqlite3.Error) as exc:
  code=type(exc).__name__
  with state.conn() as c:c.execute("INSERT INTO alert_runs VALUES(?,?,?,'error',0,0,NULL,?)",(run_id,feed_id,now,code))
  return {"status":"error","feed_id":feed_id,"label":feed["label"],"entries_seen":0,"entries_new":0,"error_code":code,"fetched_at":now}
def list_entries(state,feed_id=None,*,limit=50):
 initialize(state)
 if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:raise AlertIntelligenceError("limit deve estar entre 1 e 500")
 sql="""SELECT e.entry_id,e.feed_id,f.label,e.title,e.article_url,e.published_at,e.summary,e.first_seen_at,i.research_source_id FROM alert_entries e JOIN alert_feeds f ON f.feed_id=e.feed_id LEFT JOIN alert_imports i ON i.entry_id=e.entry_id"""
 args=[]
 if feed_id:sql+=" WHERE e.feed_id=?";args.append(feed_id)
 sql+=" ORDER BY e.first_seen_at DESC,e.entry_id LIMIT ?";args.append(limit)
 with state.conn() as c:rows=c.execute(sql,args).fetchall()
 return [dict(x) for x in rows]
def import_entry(state,research_store,entry_id,*,fetcher=None):
 initialize(state)
 if not isinstance(research_store,ResearchStore):raise TypeError("research_store deve ser ResearchStore")
 with state.conn() as c:
  old=c.execute("SELECT research_source_id FROM alert_imports WHERE entry_id=?",(entry_id,)).fetchone()
  row=c.execute("SELECT e.title,e.article_url,f.editorial_profile_id FROM alert_entries e JOIN alert_feeds f ON f.feed_id=e.feed_id WHERE e.entry_id=?",(entry_id,)).fetchone()
 if not row:raise AlertIntelligenceError("entrada não encontrada")
 if old:return {"status":"already_imported","entry_id":entry_id,"research_source_id":old["research_source_id"]}
 result=ingest_url(research_store,row["article_url"],row["title"],editorial_profile_id=row["editorial_profile_id"],fetcher=fetcher)
 with state.conn() as c:c.execute("INSERT INTO alert_imports VALUES(?,?,?)",(entry_id,result["source_id"],_now()))
 return {"status":"imported","entry_id":entry_id,"research_source_id":result["source_id"],"verification_status":"UNVERIFIED","human_review_required":True}

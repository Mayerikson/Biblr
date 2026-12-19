"""Bounded RSS/Atom parser shared by legacy intake and offline observations."""
from __future__ import annotations
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit

MAX_BYTES=1_000_000
MAX_ENTRIES=500
ATOM="{http://www.w3.org/2005/Atom}"
XML_TYPES={"application/rss+xml","application/atom+xml","application/xml","text/xml"}

class AlertIntelligenceError(ValueError): pass
class _Text(HTMLParser):
 def __init__(self): super().__init__(convert_charrefs=True); self.parts=[]
 def handle_data(self,data): self.parts.append(data)
 def clean(self,value,limit):
  if not value:return ""
  self.feed(value); self.close()
  return " ".join(" ".join(self.parts).split())[:limit]
def _txt(value,limit):
 p=_Text()
 try:return p.clean(value or "",limit)
 except Exception:return " ".join((value or "").split())[:limit]
def _url(value,base):
 try:
  target=urljoin(base,(value or "").strip()); p=urlsplit(target)
  if p.scheme not in {"http","https"} or not p.hostname or p.username or p.password or len(target)>2048:
   raise ValueError("invalid article URL")
  return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path,p.query,""))
 except ValueError as exc:
  raise AlertIntelligenceError("URL de artigo inválida") from exc
class _NoDTD(ET.TreeBuilder):
 def doctype(self,name,pubid,system):
  raise AlertIntelligenceError("DTD/entities bloqueados")
def parse_feed(payload,base_url,content_type):
 if not isinstance(payload,bytes) or not payload or len(payload)>MAX_BYTES: raise AlertIntelligenceError("feed vazio ou acima de 1 MB")
 if content_type not in XML_TYPES: raise AlertIntelligenceError("tipo de conteúdo não é RSS/Atom/XML")
 try:root=ET.fromstring(payload,parser=ET.XMLParser(target=_NoDTD()))
 except (ET.ParseError,ValueError,LookupError) as exc:raise AlertIntelligenceError("XML inválido ou DTD bloqueado") from exc
 rows=[]
 if root.tag==ATOM+"feed":
  entries=root.findall(ATOM+"entry")
  if len(entries)>MAX_ENTRIES:raise AlertIntelligenceError("feed excede limite de entradas")
  for e in entries:
   links=[x for x in e.findall(ATOM+"link") if x.attrib.get("rel","alternate") in {"","alternate"} and x.attrib.get("href")]
   title=_txt(e.findtext(ATOM+"title"),500)
   if title and links:
    rows.append({"title":title,"url":_url(links[0].attrib["href"],base_url),"key":_txt(e.findtext(ATOM+"id"),1000) or links[0].attrib["href"],"published":_txt(e.findtext(ATOM+"published") or e.findtext(ATOM+"updated"),100),"summary":_txt(e.findtext(ATOM+"summary") or e.findtext(ATOM+"content"),2000)})
 elif root.tag.lower()=="rss":
  ch=root.find("channel")
  if ch is None:raise AlertIntelligenceError("RSS sem channel")
  entries=ch.findall("item")
  if len(entries)>MAX_ENTRIES:raise AlertIntelligenceError("feed excede limite de entradas")
  for e in entries:
   title=_txt(e.findtext("title"),500); link=e.findtext("link") or ""
   if title and link:
    rows.append({"title":title,"url":_url(link,base_url),"key":_txt(e.findtext("guid"),1000) or link,"published":_txt(e.findtext("pubDate"),100),"summary":_txt(e.findtext("description"),2000)})
 else:raise AlertIntelligenceError("formato esperado: RSS 2.0 ou Atom")
 return rows

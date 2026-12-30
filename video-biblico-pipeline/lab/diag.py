import sys,json,urllib.parse
sys.path.insert(0,'.')
from vbp.motor.texto import get_json
for q in ("elephant","cat","octopus","humpback whale","lion"):
  for f in (" haslicense:unrestricted"," haslicense:attribution",""):
    for prop in ("videoinfo&viprop=url|size|mime|extmetadata|derivatives&viurlwidth=960","videoinfo&viprop=url|size|mime|extmetadata&viurlwidth=960"):
      u="https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=30&gsrsearch=%s&prop=%s"%(urllib.parse.quote(q+" filetype:video"+f),prop)
      try: r=get_json(u)
      except Exception as e: print(q,f,'ERR',e); continue
      ps=list((r.get("query") or {}).get("pages",{}).values()); vi=[p for p in ps if p.get("videoinfo")]
      print(q,f or 'sem filtro','deriv' if 'deriv' in prop else 'simples','paginas',len(ps),'com info',len(vi),'continue',list((r.get('continue') or {}).keys()),'aviso',str(r.get('warnings',''))[:120], [ (p['videoinfo'][0].get('width'),p['videoinfo'][0].get('height'),round(p['videoinfo'][0].get('duration') or 0),(p['videoinfo'][0].get('extmetadata') or {}).get('LicenseShortName',{}).get('value'),len(p['videoinfo'][0].get('derivatives',[]))) for p in vi[:6]])

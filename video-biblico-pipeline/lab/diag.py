import sys,time,urllib.parse
sys.path.insert(0,'.')
from vbp.motor.texto import get_json
def go(q,wait,lag=''):
    u="https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=30&gsrsearch=%s&prop=videoinfo&viprop=url|size|mime|extmetadata|derivatives&viurlwidth=960%s"%(urllib.parse.quote(q),lag)
    t=time.time()
    try: r=get_json(u)
    except Exception as e: r={'EXC':repr(e)}
    print('TESTE',wait,q,'paginas',len((r.get('query') or {}).get('pages',{})),'chaves',list(r),str(r.get('error') or r.get('EXC') or '')[:300],round(time.time()-t,1),flush=True); time.sleep(wait)
for w in (0,2,6):
    for q in ("elephant","cat","lion","owl","octopus","penguin"):
        go(q+" filetype:video haslicense:attribution",w); go(q+" filetype:video haslicense:unrestricted",w)

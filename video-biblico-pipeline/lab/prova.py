import json,sys,subprocess;from pathlib import Path
sys.path.insert(0,'.');from vbp.motor import cenas,firme,revisor
P=Path('pasta');S=json.loads((P/'roteiro.json').read_text());O=json.loads((P/'candidatas.json').read_text());out=Path('saida');out.mkdir();sc=[]
for n,(t,o) in enumerate(zip(S['trechos'],O)):
    for r in o:
        f=cenas.download(r,out/f'{n:02d}',3.0)
        if not f: print(n+1,'nao baixou',r['titulo']);continue
        r['firmeza']=firme.estabilizar(f)
        if r['firmeza']['depois']>firme.MAX_TREMIDO: print(n+1,'tremida',r['titulo'],r['firmeza'],flush=True);continue
        print(n+1,t['mostrar'],'|',r['titulo'],r['em'],r['pelagem'],r['firmeza'],flush=True);sc.append(r|{'origem':'acervo','arquivo':f.name,'olhadas':[]});break
    else: sc.append({'origem':'gerar','tipo':'image'})
v=revisor.revisar(S,sc,[3.0]*len(sc),out);print('REVISOR',v['aprovado'],v['motivos'])
for i in range(len(sc)):
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'saida/{i:02d}.mp4','-vf','fps=4/3,scale=320:-1,tile=4x1','-frames:v','1',f'saida/s{i}.jpg'])
subprocess.run('cd saida && ffmpeg -v error -y -start_number 0 -i s%d.jpg -vf tile=1x9 -frames:v 1 folha.jpg; rm -f *.mp4 s?.jpg',shell=True)

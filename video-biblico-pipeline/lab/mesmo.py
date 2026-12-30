"""A IA separa um gato dos outros da mesma casa? Gabarito feito a olho em 30/12/2026."""
import subprocess, json, torch
from pathlib import Path
from PIL import Image
from transformers import AutoModel, AutoProcessor, AutoImageProcessor
L={"cinza":"13 19 21 28 29 31 32 34 36 43 44 46 47 48 59 60 61 62 64 65 66 68 76 77 78 79 82 83 84 85 86 87 89 107 116 117 118 120 121 122 124 132 149 150 156 157 159 182 183",
"preto":"37 40 51 56 57 58 63 75 102 103 104 105 106 115 125 126 162 165 166 170 172","marrom":"20 23 35 41 42 50 52 53 55 67 71 80 88 98 101 108 123 152 153 154 155 160 168 171 178 181"}
Path("f").mkdir(exist_ok=True); F=[]
for lab,s in L.items():
    for n in map(int,s.split()):
        v=f"v/{n:03d}.webm"; d=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",v],capture_output=True,text=True).stdout or 0)
        for k in range(6):
            o=f"f/{n}-{k}.jpg"; subprocess.run(["ffmpeg","-v","error","-y","-ss",str(d*(k+.5)/6),"-i",v,"-frames:v","1",o])
            if Path(o).is_file(): F.append((lab,n,o))
print(len(F),"quadros")
def unit(x): x=getattr(x,"pooler_output",x); return x/x.norm(dim=-1,keepdim=True)
def auc(a,b): return sum((x>y)+.5*(x==y) for x in a for y in b)/max(1,len(a)*len(b))
def judge(name,score):
    by={}
    for (lab,n,_),s in zip(F,score): by.setdefault((lab,n),[]).append(float(s))
    for how in ("media","max"):
        c={k:(sum(v)/len(v) if how=="media" else max(v)) for k,v in by.items()}
        g={l:[v for (a,n),v in c.items() if a==l and n not in REF] for l in L}
        t=sorted(g["cinza"],reverse=True); bad=sorted(g["preto"]+g["marrom"],reverse=True)
        print(name,how,"acerto(auc) vs preto %.3f vs marrom %.3f"%(auc(g["cinza"],g["preto"]),auc(g["cinza"],g["marrom"])),"| cinzas acima de todo intruso: %d/%d"%(sum(x>bad[0] for x in t),len(t)),flush=True)
REF={48,31}
def batches(f):
    out=[]
    for i in range(0,len(F),24): out.append(f([Image.open(x[2]).convert("RGB") for x in F[i:i+24]]))
    return torch.cat(out)
with torch.no_grad():
    N="google/siglip2-base-patch16-224"; m,p=AutoModel.from_pretrained(N).eval(),AutoProcessor.from_pretrained(N)
    E=batches(lambda im: unit(m.get_image_features(**p(images=im,return_tensors="pt"))))
    T=unit(m.get_text_features(**p(text=["a silver grey tabby cat with dark marbled stripes","a brown tabby cat with narrow stripes","a black cat"],padding="max_length",max_length=64,return_tensors="pt")))
    S=E@T.T
    judge("siglip texto pelagem",S[:,0]-S[:,1:].max(1).values)
    r=[i for i,x in enumerate(F) if x[1] in REF]; judge("siglip foto referencia",(E@E[r].T).max(1).values)
    N="facebook/dinov2-base"; m,p=AutoModel.from_pretrained(N).eval(),AutoImageProcessor.from_pretrained(N)
    D=batches(lambda im: unit(m(**p(images=im,return_tensors="pt")).last_hidden_state[:,0]))
    judge("dinov2 foto referencia",(D@D[r].T).max(1).values)
    a=S[:,0]-S[:,1:].max(1).values; b=(D@D[r].T).max(1).values; c=(E@E[r].T).max(1).values; z=lambda x:(x-x.mean())/x.std()
    judge("texto+siglip foto",z(a)+z(c)); judge("tudo",z(a)+z(b)+z(c))
    by={}
    for (lab,n,_),s in zip(F,a): by.setdefault((lab,n),[]).append(float(s))
    print(json.dumps({f"{l}{n}":round(sum(v)/len(v),3) for (l,n),v in by.items()}))

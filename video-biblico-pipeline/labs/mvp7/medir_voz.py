import sys, glob, os, difflib, re, unicodedata, soundfile as sf, numpy as np, parselmouth as p
os.chdir('/home/claude/etapa1'); exec(open('vozes.py').read().split("G={}")[0])
src=open('/home/claude/mayerikson/biblr/video-biblico-pipeline/labs/mvp7/vozes2.py').read(); ns={}; exec(src[src.index('TEXT ='):src.index('CLEAN =')],ns)
nrm=lambda t: re.sub(r'[^a-z0-9 ]','',unicodedata.normalize('NFD',t.lower().replace('4 cm','quatro centimetros').replace('4 cent','quatro cent')).encode('ascii','ignore').decode()).split()
for f in sorted(glob.glob('/home/claude/hib/v3/*.wav')):
    a,r=sf.read(f); a=a if a.ndim==1 else a.mean(1)
    s=p.Sound(a,r); h=s.to_harmonicity_cc().values; h=h[h!=-200]
    pp=p.praat.call(s,"To PointProcess (periodic, cc)",70,400); j=p.praat.call(pp,"Get jitter (local)",0,0,.0001,.02,1.3)*100
    x=s.to_pitch(pitch_floor=70,pitch_ceiling=400).selected_array['frequency']; x=x[x>0]; st=12*np.log2(x/np.median(x))
    d=len(a)/r; cut=int(min(range(int(d*.4*r),int(d*.6*r),int(.05*r)),key=lambda i:(a[i:i+int(.1*r)]**2).sum()))
    t=asr(a[:cut],r)+' '+asr(a[cut:],r); acc=difflib.SequenceMatcher(None,nrm(ns['TEXT']),nrm(t)).ratio()
    print(f"{os.path.basename(f)[:-4]:26} {d:5.1f}s HNR {h.mean():4.1f} jit {j:.2f} f0 {np.median(x):3.0f} vida {np.percentile(st,90)-np.percentile(st,10):4.1f} comp {acc*100:3.0f}% {'' if acc>.99 else t}",flush=True)

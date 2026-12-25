import sys,json,subprocess,numpy as np,cv2,os
from base import surf,over,text
from pint import W,H,CUT,E
CAP=json.load(open('out/cap.json'));k=sys.argv[1];FPS=30
if k=='pintura':import pint
else:import atlas
def cap(im,T):
    r,c,b=surf(W,H);dr=False
    for i,(s,a,e) in enumerate(CAP):
        nx=CAP[i+1][1] if i+1<len(CAP) else 99
        if a<=T<min(e+.15,nx):
            q=E(-.02,.12,T-a);text(c,s,W/2,H-86+6*(1-q),'f/ale.ttf',76,(1,.98,.92,q),0,0,.5,(.06,.04,.05,.88*q));dr=True
    if T>13.85:
        q=E(13.85,14.35,T);text(c,"A travessia do mar",W/2,150,'f/fellsc.ttf',100,(1,.96,.84,q),3,0,.5,(.13,.07,.05,.85*q));text(c,"Êxodo 14:21-22",W/2,226,'f/fellit.ttf',56,(1,.96,.84,q),2,0,.5,(.13,.07,.05,.85*q));dr=True
    return over(im,b) if dr else im
_c={}
_p=[None,-1]
def blend(f,s):
    q=f.astype(np.float32)
    if _p[1]==s:q=_p[0]*.45+q*.55
    _p[0],_p[1]=q,s;return (q+.5).astype(np.uint8)
def fr(i):
    T=i/FPS
    if k=='atlas':im=atlas.final(T)
    else:
        s=max(j for j in range(6) if T>=CUT[j]-1e-6);j=i
        if j not in _c:_c.clear();_c[j]=blend(pint.frame(j/FPS+1e-4,1),s)
        u=(T-CUT[s])/(CUT[s+1]-CUT[s]);z=[1+.05*u,1.02+.02*u,1+.05*u,1.06-.05*u,1+.04*u,1+.03*u][s];dx=0;cy=[.47,.6,.45,.7,.4,.45][s]*H
        im=cv2.warpAffine(_c[j],np.float32([[z,0,W/2*(1-z)+dx],[0,z,cy*(1-z)]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    im=cap(im,T)
    f=min(1,(T+.10)/.2,(16-T)/.45);return im if f>=1 else (im*max(0,f)).astype(np.uint8)
if len(sys.argv)>2:
    R=[cv2.resize(fr(int(float(q)*FPS)),(960,540),interpolation=cv2.INTER_AREA) for q in sys.argv[2:]];cv2.imwrite(f'out/c_{k}.jpg',np.vstack(R)[...,::-1])
else:
    tmp=f'out/{k}.part.mp4';p=subprocess.Popen(f'ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {FPS} -i - -i out/mix.wav -map 0:v -map 1:a -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset veryfast -crf 19 -maxrate 12M -bufsize 24M -c:a aac -b:a 192k -movflags +faststart -t 16 {tmp}'.split(),stdin=subprocess.PIPE)
    for i in range(480):p.stdin.write(fr(i).tobytes())
    p.stdin.close();assert p.wait()==0;os.rename(tmp,f'out/Mar-Vermelho-{k}.mp4');print(k,'ok')

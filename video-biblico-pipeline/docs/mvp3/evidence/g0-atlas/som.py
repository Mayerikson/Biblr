import numpy as np,soundfile as sf,json
SR=48000;D=16.0;N=int(SR*D);t=np.arange(N)/SR;rg=np.random.default_rng(1)
OLD=[0,1.65,3.95,5.82,8.75,10.65,15.0];NEW=[0,2.25,4.75,6.5,9.4,11.15,16.0]
R=lambda x:float(np.interp(x,OLD,NEW))
def filt(x,lo,hi):
    X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);return np.fft.irfft(X*(1/(1+(lo/np.maximum(f,1))**4))*(1/(1+(f/hi)**4)),len(x))
x,s=sf.read('out/voz_m.wav');off=-.2;y=np.concatenate([x[int(.2*SR):],np.zeros(SR*4)])[:N];vo=y.copy()
cap=[["O mar,",.35,.95],["na frente.",.95,1.85],["O exército do faraó,",2.4,3.42],["atrás.",3.42,4.2],["Moisés estende a mão,",5.04,6.42],["e um vento forte",6.62,7.27],["sopra a noite inteira.",7.33,9.2],["As águas se abrem.",9.82,11.05],["E o povo passa,",11.28,12.35],["em terra seca.",12.46,13.6]]
json.dump(cap,open('out/cap.json','w'))
vo*=10**(-17/20)/np.sqrt(np.mean(vo[np.abs(vo)>.01]**2))
def ev(*p):return np.interp(t,[R(q[0]) for q in p],[q[1] for q in p])
mu=np.zeros(N)
def add(x,a,g=1):
    k=int(R(a)*SR);n=min(len(x),N-k);mu[k:k+n]+=x[:n]*g
def oud(f,d=2.2,b=.45):
    n=int(SR/f);buf=filt(rg.uniform(-1,1,n*8),60,3800)[:n];o=np.zeros(int(SR*d));o[:n]=buf
    for i in range(n,len(o),n):
        m=min(n,len(o)-i);prev=o[i-n:i];o[i:i+m]=(.5*(prev+np.roll(prev,1))*.994)[:m]
    return o/np.max(np.abs(o))
def drum(f=62,d=1.3):
    q=np.arange(int(SR*d))/SR;return np.sin(2*np.pi*(f*q+18*(1-np.exp(-q*22))/22*2))*np.exp(-q*4.2)+filt(rg.normal(size=len(q)),90,1400)*np.exp(-q*30)*.7
def n(m):return 440*2**((m-69)/12)
for m,g in((38,.30),(45,.17),(50,.10)): # drone
    for dt in(-.06,.07):mu+=g*.32*sum(np.sin(2*np.pi*n(m+dt)*h*t+h)/h**1.5 for h in(1,2,3,4,5))*ev((0,.4),(4,.7),(8.7,1),(10.6,.75),(13.8,.7),(15,0))
for a,m in((0.0,62),(.42,63),(.84,66),(1.65,62),(2.1,63),(2.4,62),(2.85,58),(3.95,57),(4.6,62),(5.2,63),(5.82,66),(6.5,67),(7.1,69),(7.7,70),(8.2,69)):add(oud(n(m)),a,.22)
q=np.arange(int(SR*5.6))/SR # open choir-like chord for the crossing
for m in(50,57,62,66,69,74):
    v=np.zeros(len(q))
    for dt in(-.09,0,.08):
        v+=sum(np.sin(2*np.pi*n(m+dt)*h*q+.35*np.sin(2*np.pi*4.8*q+m)+h*m)/h**1.7 for h in(1,2,3,4))
    add(v*np.interp(q,[0,1.0,3.6,5.5],[0,1,.9,0]),9.35,.045)
for a,m in((10.65,69),(11.4,74),(12.2,78),(13.0,76),(13.8,74)):add(oud(n(m),2.6),a,.16)
for a,g in((0,1),(1.65,1),(2.25,.6),(2.55,.6),(2.85,.7),(3.15,.55),(3.45,.8),(3.95,1),(5.82,.8),(7.3,.5),(7.8,.6),(8.2,.75),(8.5,.9),(8.75,1.5),(10.65,.9),(13.8,1)):add(drum(),a,.55*g)
wn=filt(rg.normal(size=N),180,1500);wn/=wn.std();lf=np.interp(t,np.linspace(0,D,40),rg.uniform(.6,1.3,40));wind=wn*lf*ev((0,.10),(3.9,.12),(5.6,.25),(7,1),(8.6,1),(9.2,.4),(11,.12),(15,0))*.055
rn=filt(rg.normal(size=N),45,700);rn/=rn.std();roar=rn*ev((0,.22),(1.6,.1),(8.6,.15),(8.95,1.6),(10.3,1),(11.5,.35),(14,.25),(15,0))*.085
gal=np.zeros(N)
for a in np.arange(1.7,3.95,.29):
    for o in(0,.085,.16):
        k=int((R(a)+o)*SR);z=filt(rg.normal(size=4000),120,900)*np.exp(-np.arange(4000)/700);gal[k:k+4000]+=z/np.max(np.abs(z))*.10
env=np.convolve(np.abs(vo),np.ones(9600)/9600,'same');duck=1-.55*np.clip(env/.06,0,1)
bed=np.tanh((mu*.42)*1.1)*.55*duck+(wind+roar+gal)*(.35+.65*duck)
def st(x,d):r=np.zeros_like(x);k=int(d*SR);r[k:]=x[:-k];return r
rv=sum(g*st(mu*.4,d) for d,g in((.037,.22),(.061,.18),(.093,.14),(.151,.10),(.23,.07)))
Lc=vo+bed+(rv+st(wind+roar,.013)*.5)*duck*.6;Rc=vo+bed+(st(rv,.011)+st(wind+roar,.021)*.5)*duck*.6
o=np.stack([Lc,Rc],1)*np.interp(t,[0,.02,15.4,16],[0,1,1,0])[:,None];o=np.tanh(o/ .9)*.9;sf.write('out/mix.wav',o,SR);

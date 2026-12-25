import numpy as np,cv2,math,time
from base import FAR,NEAR,surf,over,text,INK
import pint as P
from pint import E,CUT,W,H
SC='f/fellsc.ttf';IT='f/fellit.ttf'
D={n:np.load(f'geo/{n}.npz') for n in('far','near')};TX={n:(D[n]['a'],D[n]['b'],D[n]['l']) for n in D};MP={'far':FAR,'near':NEAR}
class Cam:
    def __init__(s,m,lo,la,w,tilt,rot=0,oy=.5):
        s.m=MP[m];s.n=m;cx,cy=s.m.p(lo,la);w=w*(2400/2900 if m=='near' else 800/900);ct,st=math.cos(tilt),math.sin(tilt);cr_,sr=math.cos(rot),math.sin(rot);d=1.7;f=d*W
        A=np.array([[cr_/w,-sr/w,-(cr_*cx-sr*cy)/w],[sr/w,cr_/w,-(sr*cx+cr_*cy)/w],[0,0,1]])
        B=np.array([[f,-W/2*st,W/2*d],[0,f*ct-H*oy*st,H*oy*d],[0,-st,d]]);s.M=B@A
    def px(s,x,y):
        q=s.M@np.array([x,y,1.]);return q[0]/q[2],q[1]/q[2],1.7/q[2]
    def ll(s,lo,la):return s.px(*s.m.p(lo,la))
def cat(pts,n=30):
    p=np.array([pts[0]]+pts+[pts[-1]],float);o=[]
    for i in range(1,len(p)-2):
        for u in np.linspace(0,1,n,endpoint=False):
            a,b,c,d=p[i-1:i+3];o.append(.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u**3))
    return np.array(o+[p[-2]])
RT=cat([(31.83,30.80),(32.10,30.56),(32.36,30.22),(32.20,29.98),(32.365,29.725)]);AR=cat([(31.25,30.08),(31.62,30.22),(32.0,30.10),(32.20,29.93),(32.33,29.78)])
WX,EX,CY=32.372,32.692,29.722
def line(c,cam,pts,u,col,wd,dash=True):
    n=max(2,int(len(pts)*u));q=[cam.ll(*p) for p in pts[:n]];c.set_line_cap(1);c.set_line_join(1);wd*=q[-1][2]**.5
    for w,k in((wd*1.9,(.98,.93,.80,.85)),(wd,col)):
        c.new_path();[c.line_to(a,b) for a,b,_ in q];c.set_source_rgba(*k);c.set_line_width(w);c.set_dash([wd*2.2,wd*2.4] if dash and w==wd else []);c.stroke()
    c.set_dash([]);return q[-1]
def place(c,cam,lo,la,s,a,dx=0,side=1,sz=44):
    x,y,k=cam.ll(lo,la)
    c.set_source_rgba(.98,.93,.80,a);c.arc(x,y,15,0,7);c.fill();c.set_source_rgba(.66,.16,.10,a);c.arc(x,y,9.5,0,7);c.fill()
    text(c,s,x+24*side,y+dx,SC,sz,INK+(a,),2,0,0 if side>0 else 1,(.96,.88,.70,.85*a))
def cut(im,b,bd=6):
    """paper cut-out: cream border and soft shadow under the figures"""
    al=b[...,3];ys,xs=np.where(al[::4,::4]>0)
    if len(ys)==0:return im
    y0,y1,x0,x1=max(0,ys.min()*4-60),min(H,ys.max()*4+70),max(0,xs.min()*4-60),min(W,xs.max()*4+80)
    a=al[y0:y1,x0:x1];dl=cv2.GaussianBlur(cv2.dilate(a,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*bd+1,)*2)),(0,0),1.0)
    sh=cv2.warpAffine(dl,np.float32([[1,0,18],[0,1,20]]),(a.shape[1],a.shape[0]));sh=cv2.GaussianBlur(sh,(0,0),11)[...,None].astype(np.float32)/255*.55
    r=im[y0:y1,x0:x1].astype(np.float32)*(1-sh);d=dl[...,None].astype(np.float32)/255;r=r*(1-d)+np.array([247,236,208],np.float32)*d
    im=im.copy();im[y0:y1,x0:x1]=over(r.astype(np.uint8),b[y0:y1,x0:x1]);return im
def edge(u,sg,T,o):
    """half width of the opening, in map pixels, at position u (0 west,1 east)"""
    fr=np.clip((o*1.55-u)/.5,0,1);fr=fr*fr*(3-2*fr);sp=np.sin(np.clip(u,0,1)*np.pi)**.35
    return .8276*(132*fr*(.80+.2*sp)+fr*(9*np.sin(u*17+sg*2+T*2.2)+6*np.sin(u*39-T*3.1+sg)))
def frame(T):
    s=max(i for i in range(6) if T>=CUT[i]);t=T-CUT[s];d=CUT[s+1]-CUT[s];u=t/d
    if s==0:cam=Cam('far',32.45-.03*u,30.13+.04*(1-u),2720-340*E(-.3,1.2,u),.46,-.05+.03*u,.50)
    elif s==1:cam=Cam('far',32.22+.06*u,30.09-.02*u,2380-130*u,.62,.05-.04*u,.50)
    elif s==2:cam=Cam('near',32.49+.012*u,29.862,1900-150*u,.72,-.06+.03*u,.50)
    elif s==3:cam=Cam('near',32.55-.02*u,29.79,2350-190*u,.62,.05-.03*u,.50)
    elif s==4:cam=Cam('near',32.53,29.77,2150-230*E(0,1,u),.74,-.02+.03*u,.50)
    else:
        z=E(1.0,4.6,t);cam=Cam('near',32.50+.05*E(0,3.0,t),29.765+.03*z,1330+1150*z,.80-.28*z,.05-.07*E(0,4.4,t),.50)
    A,B,Lm=TX[cam.n];im=cv2.resize(cv2.warpPerspective(A,np.diag([2.,2,1])@cam.M,(2*W,2*H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT),(W,H),interpolation=cv2.INTER_AREA)
    sea=cv2.warpPerspective((1-Lm)*255,cam.M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    # moving engraved waves on the sea
    r,c,b=surf(W,H);m=cam.m;rg=np.random.default_rng(8);wind=1 if s==3 else .5 if s==2 else 0;sc=2.6 if cam.n=='near' else 1
    c.set_line_cap(1);lo=rg.uniform(32.2,34.6,900) if sc==1 else rg.uniform(32.3,33.0,420);la=rg.uniform(27.8,32,900) if sc==1 else rg.uniform(29.3,30.0,420);ph=rg.random(900)
    for i in range(len(lo)):
        p=(ph[i]+T*(.45+.35*wind))%1;x,y=m.p(lo[i],la[i]);x-=(p-.5)*(60+80*wind)*sc*.45;X,Y,k=cam.px(x,y)
        if not(-50<X<W+50 and -50<Y<H+50):continue
        q=k*(15+8*wind)*sc*.55*(.95 if sc>1 else .9);al=math.sin(p*math.pi)*(.75+.2*wind)
        c.set_source_rgba(.95,.93,.80,al);c.set_line_width(3.2);c.move_to(X-q,Y);c.curve_to(X-q*.6,Y-q*.42,X-q*.3,Y-q*.34,X,Y);c.curve_to(X+q*.3,Y+q*.30,X+q*.6,Y+q*.16,X+q,Y-q*.16);c.stroke()
    b=(b.astype(np.uint16)*sea[...,None]//255).astype(np.uint8);im=over(im,b)
    if s>=4: # the sea opens
        o=E(-.1,1.65,t) if s==4 else 1;x0,yc=m.p(WX-.02,CY);x1,_=m.p(EX+.02,CY);U=np.linspace(0,1,90)
        N=[cam.px(x0+(x1-x0)*q,yc-edge(q,1,T,o)) for q in U];S=[cam.px(x0+(x1-x0)*q,yc+edge(q,-1,T,o)) for q in U]
        ply=np.array([(a,b_) for a,b_,_ in N]+[(a,b_) for a,b_,_ in S[::-1]]);mk=np.zeros((H,W),np.uint8);cv2.fillPoly(mk,[(ply*16).astype(np.int32)],255,cv2.LINE_AA,4)
        bed=cv2.warpPerspective(B,cam.M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        inv=255-mk;sh=cv2.GaussianBlur(cv2.warpAffine(inv,np.float32([[1,0,10],[0,1,34]]),(W,H),borderValue=255),(0,0),16)[...,None].astype(np.float32)/255;bed*=(1-.62*sh)
        g=(mk&sea)[...,None].astype(np.float32)/255;im=(im*(1-g)+bed*g).astype(np.uint8)
        r,c,b=surf(W,H);op=[edge(q,1,T,o)/109 for q in U]
        # wall of water facing the camera
        hh=[58*n[2]*min(1,q) for n,q in zip(N,op)]
        if s==5:k5=1920/(1330+1150*E(1.0,4.6,t));hh=[60*n[2]*k5*min(1,q) for n,q in zip(N,op)]
        c.move_to(*N[0][:2]);[c.line_to(a,b_) for a,b_,_ in N];[c.line_to(a,b_+h) for (a,b_,_),h in zip(N[::-1],hh[::-1])];c.close_path();c.set_source_rgba(.06,.27,.33,1);c.fill()
        for i in range(0,88):
            a,b_,_=N[i];h=hh[i];
            for j in range(3):
                e=((i*7+j*31)%13)/13;c.set_source_rgba(.55,.80,.74,.25+.5*e);c.set_line_width(2.4);xx=a+(N[i+1][0]-a)*j/3;p=(T*1.4+e*3)%1;c.move_to(xx,b_+h*p*.7);c.line_to(xx+1,b_+h*min(1,p*.7+.35));c.stroke()
        for Q,w in((N,9),(S,11)):
            c.new_path();[c.line_to(a,b_) for (a,b_,_),q in zip(Q,op) if q>.02];c.set_source_rgba(.98,.96,.86,1);c.set_line_width(w);c.stroke()
            for i,(a,b_,k) in enumerate(Q):
                if i%2 or op[i]<.1:continue
                e=((i*37)%11)/11;q=(9+10*e)*(1+.25*math.sin(T*6+i))*min(1,op[i]);c.set_source_rgba(.98,.96,.86,1);c.arc(a,b_-(q*.45 if Q is N else -q*.15),q,0,7);c.fill()
                c.set_source_rgba(.14,.42,.47,.9);c.set_line_width(2.6);c.arc(a,b_-(q*.45 if Q is N else -q*.15),q*.55,3.3,6.0);c.stroke()
        b=(b.astype(np.uint16)*np.maximum(sea,0)[...,None]//255).astype(np.uint8);im=over(im,b)
    # routes and names
    r,c,b=surf(W,H);RED=(.70,.17,.10,1);GO=(.80,.50,.08,1)
    if s==0:
        line(c,cam,RT,E(0,1.35,t)*.98+.02,GO,13);place(c,cam,31.83,30.80,"Ramessés",1,-26,1,50);place(c,cam,32.10,30.56,"Sucote",E(.2,.5,t),0,-1,44);place(c,cam,32.36,30.22,"Etã",E(.5,.8,t),6,1,44)
    if s==1:
        line(c,cam,RT,1,GO,11);e=E(-.6,2.7,t)*.86+.04;line(c,cam,AR,e,RED,13);place(c,cam,31.25,30.08,"Mênfis",1,0,-1,46) if False else None
        for i in range(7):
            q=e-.035-i*.105
            if q<0:continue
            lo_,la_=AR[int(q*(len(AR)-1))];X,Y,k=cam.ll(lo_,la_)
    if s>=4 or s in(2,3):
        line(c,cam,RT,1,GO,13)
    if s==5:
        n=60;pp=[(WX+(EX+.16-WX)*q/n,CY+.004*math.sin(q*.5)) for q in range(n+1)];line(c,cam,pp,E(-.8,4.6,t)*.93+.05,GO,12)
    if s==2:
        X,Y,k=cam.ll(WX-.01,CY)
        for i in range(3):
            p=(t*.7+i/3)%1;c.save();c.translate(X,Y+4);c.scale(1,.55);c.arc(0,0,40+p*240,0,7);c.restore();c.set_source_rgba(.98,.90,.62,(1-p)*.9);c.set_line_width(7);c.stroke()
    im=over(im,b)
    if s==3: # wind from the east
        r,c,b=surf(W,H);rg=np.random.default_rng(3);c.set_line_cap(1)
        for i in range(38):
            y=rg.uniform(60,980);p=(rg.random()+t*rg.uniform(.42,.7))%1;ln=rg.uniform(300,420);x=W+500-p*(W+1500);am=rg.uniform(10,34);a=min(1,t*2.2)*(.5+.5*rg.random());curl=i%3==0
            for w,col in((13,(.10,.22,.26,a*.35)),(6.5,(.99,.96,.86,a))):
                c.new_path();o_=6 if w>10 else 0
                for q in range(41):
                    v=q/40;c.line_to(x+ln*(1-v)+o_,y+am*math.sin(v*5+i+t*1.5)+o_)
                if curl:
                    xx,yy=x,y+am*math.sin(5+i+t*1.5)
                    for q in range(26):
                        v=q/25;R=46*(1-v*.75);an=math.pi/2+v*5.6;c.line_to(xx+R*math.cos(an)+o_,yy-46+R*math.sin(an)+o_)
                c.set_source_rgba(*col);c.set_line_width(w);c.stroke()
        im=over(im,b)
    # standing paper figures
    r,c,b=surf(W,H);bd=6
    if s==1:
        lst=[]
        for i in range(6):
            q=e-.01-i*.15
            if q<.0:continue
            lo_,la_=AR[int(q*(len(AR)-1))];X,Y,k=cam.ll(lo_,la_);lst.append((Y,X,k,i))
        for Y,X,k,i in sorted(lst):c.save();c.translate(X,Y);c.scale(-1,1);P.chariot(c,0,0,104*k,T,i*1.3);c.restore()
        X,Y,k=cam.ll(*RT[-1]);
        for i in range(7):P.person(c,X-34+(i%4)*27-(i//4)*14,Y-16+(i//4)*18,62*k,P.FR[i][3],T,P.FR[i][2],(1,.8,.5,.5),pid=i)
    if s in(2,3):
        X,Y,k=cam.ll(WX-(.012 if s==2 else .02),CY)
        for i in range(9 if s==2 else 7):
            a,b_,z=cam.ll(WX-.075-.018*(i%5)-.012*(i//5),CY-.02+.030*(i//5)+.006*(i%2));P.person(c,a,b_,(235 if s==2 else 125)*z,P.FR[i+3][3],T*.5,P.FR[i+3][2],(1,.8,.5,.5),pid=i)
        P.moses(c,X,Y,(560 if s==2 else 300)*k,T,E(.0,1.2,t) if s==2 else 1);bd=8
    if s==4:
        X,Y,k=cam.ll(WX-.035,CY-.005);P.moses(c,X,Y,290*k,T,1)
    if s==5:
        zf=1330/(1330+1150*E(1.0,4.6,t));lst=[]
        for i in range(48):
            q=.42+.135*t-i*.036;lo_=WX+(EX-WX)*q
            if lo_<WX-.34 or lo_>EX+.2:continue
            lst.append((*cam.ll(lo_,CY-.012+.024*P.WK[i][4]*(i%3)/1.2-.004),i))
        for X,Y,k,i in sorted(lst,key=lambda q:q[1]):P.person(c,X,Y+1.2*math.sin(T*3.6+i),128*k*max(zf,.50)*P.WK[i][4],P.WK[i][3],T*1.2,P.WK[i][2],(1,.8,.5,.5),pid=i)
        X,Y,k=cam.ll(WX+(EX-WX)*(.42+.135*t)+.035,CY);P.moses(c,X,Y,215*k*max(zf,.55),T,0);bd=max(3,int(6*zf))
    im=cut(im,b,bd)
    if s<=1:
        r,c,b=surf(W,H);text(c,"Rota tradicional. O local exato é debatido.",W-40,H-34,IT,34,(.98,.94,.82,.95),0,0,1,(.15,.09,.06,.75));im=over(im,b)
    return im
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);VG=(1-.62*np.clip(((xx/W-.5)**2*1.1+(yy/H-.5)**2)*1.7,0,1)**1.25);VG=(VG*256).astype(np.uint16)[...,None]
def final(T):return ((frame(T).astype(np.uint16)*VG)>>8).astype(np.uint8)
if __name__=='__main__':
    R=[cv2.resize(final(q),(960,540),interpolation=cv2.INTER_AREA) for q in(1.5,4.2,6.1,8.5,10.7,12.4,14.6)]
    cv2.imwrite('out/as.jpg',cv2.cvtColor(np.vstack([np.hstack(R[i:i+2]) for i in(0,2,4)]+[np.hstack([R[6],R[6]*0])]),cv2.COLOR_RGB2BGR))

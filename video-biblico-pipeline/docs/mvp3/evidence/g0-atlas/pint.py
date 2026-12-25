import ctypes as C,numpy as np,cv2,cairocffi as cr,math,random,sys,time
W,H=1920,1080
L=C.CDLL('./p.so');F=C.POINTER(C.c_float);U=C.POINTER(C.c_uint8)
def ptr(a,t):return a.ctypes.data_as(t)
CUT=[0,2.25,4.75,6.5,9.4,11.15,16.0]
def E(a,b,x):x=min(1,max(0,(x-a)/(b-a)));return x*x*(3-2*x)
def lg(c,x0,y0,x1,y1,*st):
    g=cr.LinearGradient(x0,y0,x1,y1)
    for q in st:g.add_color_stop_rgba(*q)
    c.set_source(g)
def mu(col,k,a=1):return tuple(min(1,q*k) for q in col[:3])+(a,)
def fold(c,x0,y0,x1,y1,w,bend=0):
    c.move_to(x0,y0);c.curve_to(x0+bend,y0+(y1-y0)*.35,x1-bend*.5,y0+(y1-y0)*.7,x1+w,y1);c.line_to(x1-w,y1);c.curve_to(x1-w-bend*.5,y0+(y1-y0)*.7,x0+bend,y0+(y1-y0)*.35,x0,y0);c.fill()
def person(c,x,y,h,col,t=0,kind=0,rim=None,sway=0,pid=None):
    pid=x if pid is None else pid*1.7+.4;c.save();c.translate(x,y);c.scale(h,h);w=.15+.035*(kind%3);st=math.sin(t*2.6+pid);s=.010*st;R=rim or(0,0,0,0)
    lean=.02*math.sin(pid*3.7);sh=.142+.02*math.sin(pid*1.3)
    if kind==1:
        c.set_source_rgb(.13,.08,.05);c.set_line_width(.018);c.move_to(.23,-1.08);c.line_to(.26+s,0);c.stroke()
    sw=.135+.018*math.sin(pid*1.3);el=.03*(1+math.sin(pid*2.1));L_=lean
    c.move_to(-.03+L_,-.83);c.curve_to(-.05+L_,-.79,-sw+.02,-.785,-sw,-.72);c.curve_to(-sw-el,-.60,-sw-el-.01,-.50,-sw+.01,-.42);c.curve_to(-w*.95,-.25,-w-.01,-.12,-w+s,-.015)
    c.curve_to(-w*.4,.02,w*.4,.02,w+s,-.015);c.curve_to(w+.01,-.12,w*.95,-.25,sw-.01,-.42);c.curve_to(sw+el*.6,-.50,sw+el*.6,-.60,sw,-.72);c.curve_to(sw-.02,-.785,.05+L_,-.79,.03+L_,-.83);c.close_path()
    lg(c,-.18,0,.18,0,(0,)+mu(col,1.25),(.35,)+mu(col,.6),(.65,)+mu(col,.75),(1,)+mu(col,1.8));c.fill_preserve()
    lg(c,0,-.84,0,0,(0,)+R[:3]+(R[3]*.4,),(.22,)+R[:3]+(0,),(.7,.02,.02,.04,0),(1,.02,.02,.04,.5));c.fill()
    c.set_source_rgba(.02,.01,.03,.42);fold(c,-.06,-.62,-.09+s,-.01,.016,.02);fold(c,.02,-.55,.02+s,-.01,.02,-.02);fold(c,.07,-.58,.10+s,-.02,.014,.01)
    c.set_source_rgba(*mu(col,2.1,.4));fold(c,-.02,-.55,-.04+s,-.02,.010,.015);fold(c,.05,-.52,.065+s,-.02,.009,0)
    if kind%2==0:
        c.set_source_rgba(*mu(col,.35,.9));c.set_line_width(.022);c.move_to(-sw+.012,-.45);c.curve_to(-.04,-.43,.04,-.43,sw-.012,-.45);c.stroke()
    # round head, veil opening over the shoulders and falling on the back
    c2=mu(col,[2.1,1.5,2.5,1.7,1.3][kind%5]);vl=[.60,.52,.66,.62,.56][kind%5]
    c.move_to(-.062+L_,-.90);c.curve_to(-.064+L_,-1.02,.064+L_,-1.02,.062+L_,-.90);c.curve_to(.064+L_,-.855,.072+L_,-.83,.125,-.765);c.curve_to(.118,-.70,.10,-.66,.085+s,-vl)
    c.curve_to(.03,-vl+.03,-.03,-vl+.03,-.085+s,-vl);c.curve_to(-.10,-.66,-.118,-.70,-.125,-.765);c.curve_to(-.072+L_,-.83,-.064+L_,-.855,-.062+L_,-.90);c.close_path()
    lg(c,-.12,0,.12,0,(0,)+c2,(.4,)+mu(c2,.55),(.65,)+mu(c2,.7),(1,)+mu(c2,1.2));c.fill_preserve()
    lg(c,0,-1,0,-.55,(0,)+R[:3]+(R[3]*.75,),(.20,)+R[:3]+(0,),(.36,.02,.02,.04,.30),(.5,.02,.02,.04,0),(1,.02,.02,.04,.35));c.fill()
    c.set_source_rgba(.03,.02,.04,.35);fold(c,-.03+L_,-.84,-.05,-vl+.02,.010,-.01);fold(c,.02+L_,-.84,.03,-vl+.02,.010,.01)
    c.set_source_rgba(*mu(col,.45,.9));c.set_line_width(.016);c.move_to(-.064+L_,-.925);c.curve_to(-.03+L_,-.91,.03+L_,-.91,.064+L_,-.925);c.stroke()
    if kind==2:
        c.save();c.translate(-.01,-.60);c.scale(1,.85);g=cr.RadialGradient(.04,-.06,.01,0,0,.15);g.add_color_stop_rgb(0,.55,.36,.20);g.add_color_stop_rgb(1,.17,.10,.07);c.set_source(g);c.arc(0,0,.145,0,7);c.fill();c.restore()
        c.set_source_rgba(.1,.05,.03,.8);c.set_line_width(.012);c.move_to(-.15,-.62);c.curve_to(-.05,-.56,.05,-.56,.13,-.62);c.stroke()
    if kind==4:
        g=cr.RadialGradient(.03,-1.10,.01,0,-1.06,.12);g.add_color_stop_rgb(0,.62,.45,.28);g.add_color_stop_rgb(1,.20,.13,.09);c.set_source(g);c.save();c.translate(0,-1.05);c.scale(1.25,.8);c.arc(0,0,.10,0,7);c.restore();c.fill()
        c.set_source_rgba(*mu(col,.9));c.set_line_width(.055);c.move_to(.12,-.72);c.line_to(.16,-.88);c.line_to(.10,-1.02);c.stroke()
    c.restore()
def chariot(c,x,y,s,t,ph):
    c.save();c.translate(x,y);c.scale(s,s);K=(.09,.03,.03);c.set_source_rgb(*K)
    g=t*11+ph;bob=.02*math.sin(g);c.translate(0,bob)
    # horse, running left
    for off,sh in((.10,.7),(0,1)):
        c.save();c.translate(off,-off*.25);c.set_source_rgb(*[k*(1 if sh==1 else 1.6) for k in K])
        c.move_to(.30,-.60);c.curve_to(.10,-.70,-.10,-.62,-.24,-.68);c.curve_to(-.32,-.80,-.38,-.96,-.46,-1.02);c.line_to(-.47,-1.09);c.line_to(-.51,-1.03)
        c.curve_to(-.58,-.98,-.66,-.88,-.72,-.82);c.curve_to(-.73,-.76,-.67,-.74,-.62,-.78);c.curve_to(-.56,-.80,-.52,-.80,-.48,-.80);c.curve_to(-.44,-.66,-.42,-.50,-.32,-.42)
        c.curve_to(-.10,-.33,.05,-.36,.16,-.38);c.curve_to(.34,-.30,.42,-.48,.30,-.60);c.fill()
        c.set_line_cap(1);c.set_line_join(1)
        for bx,q in((-.28,0),(-.20,1.0),(.20,2.6),(.28,3.6)):
            a=.75*math.sin(g+q);k=.55*math.cos(g+q)
            x1=bx+math.sin(a)*.22;y1=-.42+math.cos(a)*.22;b=a+(.5+k if bx>0 else -.4+k)
            c.set_line_width(.075);c.move_to(bx,-.44);c.line_to(x1,y1);c.stroke();c.set_line_width(.045);c.move_to(x1,y1);c.line_to(x1+math.sin(b)*.22,y1+math.cos(b)*.2);c.stroke()
        c.set_line_width(.06);c.move_to(.30,-.55);c.curve_to(.42,-.62,.48,-.50+.05*math.sin(g),.60,-.48+.06*math.sin(g));c.stroke()
        c.set_line_width(.05);c.move_to(-.46,-1.05);c.curve_to(-.36,-1.04,-.30,-.9,-.18,-.74);c.stroke();c.restore()
    c.set_source_rgb(*K);c.set_line_width(.04);c.move_to(-.1,-.5);c.line_to(.85,-.34);c.stroke()
    c.set_line_width(.05);c.arc(.98,-.24,.23,0,7);c.stroke();c.set_line_width(.025)
    for k in range(6):
        a=-g*.5+k*math.pi/3;c.move_to(.98,-.24);c.line_to(.98+.22*math.cos(a),-.24+.22*math.sin(a));c.stroke()
    c.move_to(.70,-.30);c.curve_to(.68,-.55,.72,-.66,.80,-.70);c.line_to(1.22,-.34);c.line_to(1.2,-.28);c.close_path();c.fill()
    c.move_to(.80,-.36);c.curve_to(.78,-.8,.82,-1.0,.90,-1.02);c.curve_to(1.0,-1.0,1.06,-.7,1.06,-.36);c.close_path();c.fill()
    c.arc(.90,-1.12,.075,0,7);c.fill();c.set_line_width(.05);c.move_to(.90,-.92);c.line_to(.62,-.80);c.stroke()
    c.set_line_width(.022);c.move_to(1.10,-.55);c.line_to(1.02,-1.62);c.stroke();c.move_to(1.0,-1.6);c.line_to(1.015,-1.78);c.line_to(1.05,-1.6);c.close_path();c.fill()
    c.restore()
def moses(c,x,y,h,t,up):
    c.save();c.translate(x,y);c.scale(h,h);w=t*3;f=lambda k,a:.030*a*math.sin(w+k)
    ang=-.10-.90*up;ex=.075+math.cos(ang)*.17;ey=-.775+math.sin(ang)*.17;b=ang-.10;hx=ex+math.cos(b)*.17;hy=ey+math.sin(b)*.17
    c.set_line_cap(1);c.set_line_join(1)
    # mantle in the wind
    def mantle():
        c.move_to(.05,-.835);c.curve_to(-.07,-.85,-.14,-.78,-.22,-.74+f(0,1));c.curve_to(-.34,-.70+f(1,1.8),-.42,-.74+f(1.7,2.4),-.60,-.63+f(2.6,3))
        c.curve_to(-.54,-.56+f(3,2.6),-.58,-.50+f(3.4,2.6),-.50,-.41+f(3.8,2.4));c.curve_to(-.44,-.38+f(4.2,2),-.46,-.29+f(4.4,2),-.37,-.22+f(4.8,1.6));c.curve_to(-.28,-.18,-.24,-.08,-.15,-.03);c.line_to(-.02,-.2);c.close_path()
    mantle();lg(c,-.6,-.4,.05,-.6,(0,.62,.17,.11,1),(.35,.44,.10,.09,1),(.75,.22,.05,.07,1),(1,.36,.10,.08,1));c.fill()
    for k in range(6):
        y0=-.80+k*.075;y1=-.64+k*.075;c.set_source_rgba(.10,.01,.04,.5);
        c.move_to(-.03,y0);c.curve_to(-.18,y0+.05+f(k,1),-.30,y1+.02+f(k+.7,1.8),-.54+k*.045,y1+.04+f(k+1.6,2.6));c.line_to(-.52+k*.045,y1+.07+f(k+1.6,2.6));c.curve_to(-.30,y1+.055+f(k+.7,1.8),-.18,y0+.075+f(k,1),-.03,y0);c.fill()
        c.set_source_rgba(.92,.42,.24,.55);c.set_line_width(.007);c.move_to(-.08,y0+.01);c.curve_to(-.18,y0+.035+f(k,1),-.30,y1+f(k+.7,1.8),-.54+k*.045,y1+.022+f(k+1.6,2.6));c.stroke()
    # robe
    c.move_to(-.055,-.835);c.curve_to(-.12,-.80,-.12,-.66,-.095,-.50);c.curve_to(-.13,-.30,-.17+f(5,.5),-.14,-.20+f(5,1),-.005);c.curve_to(-.10,.02,.05,.02,.135+f(6,.4),-.005);c.curve_to(.125,-.2,.085,-.35,.085,-.50);c.curve_to(.12,-.62,.13,-.74,.085,-.82);c.close_path()
    lg(c,-.18,0,.14,0,(0,.12,.11,.13,1),(.45,.27,.23,.21,1),(.8,.50,.42,.33,1),(1,.92,.72,.46,1));c.fill_preserve()
    lg(c,0,-.5,0,0,(0,0,0,0,0),(1,.03,.03,.06,.6));c.fill()
    c.set_source_rgba(.05,.03,.06,.5);fold(c,-.04,-.46,-.13+f(5,.8),-.01,.018,-.01);fold(c,.0,-.46,-.05+f(5,.6),-.01,.020,.02);fold(c,.04,-.46,.04,-.01,.018,.01);fold(c,-.02,-.78,-.05,-.50,.012,.03);fold(c,.06,-.76,.02,-.50,.012,.02)
    c.set_source_rgba(.85,.70,.48,.45);fold(c,.02,-.46,-.005+f(5,.5),-.02,.010,.01);fold(c,.065,-.46,.09,-.02,.010,0);fold(c,-.06,-.46,-.10+f(5,.8),-.04,.008,0)
    c.set_source_rgb(.17,.08,.05);c.set_line_width(.032);c.move_to(-.095,-.505);c.curve_to(-.03,-.49,.03,-.49,.085,-.505);c.stroke();c.set_line_width(.018);c.move_to(.03,-.49);c.curve_to(.01,-.42,-.02+f(1,1),-.38,-.03+f(2,1),-.33);c.stroke()
    # mantle over the shoulder
    c.move_to(-.055,-.845);c.curve_to(.0,-.80,.05,-.80,.09,-.835);c.curve_to(.12,-.78,.05,-.72,-.02,-.66);c.curve_to(-.08,-.60,-.12,-.62,-.13,-.70);c.close_path();lg(c,-.12,0,.1,0,(0,.25,.06,.07,1),(1,.72,.24,.15,1));c.fill()
    # staff behind the hand
    q=b-1.05;c.set_source_rgb(.20,.12,.07);c.set_line_width(.018);c.move_to(hx-math.cos(q)*.34,hy-math.sin(q)*.34);c.curve_to(hx-math.cos(q)*.1+.006,hy-math.sin(q)*.1,hx+math.cos(q)*.1-.006,hy+math.sin(q)*.1,hx+math.cos(q)*.26,hy+math.sin(q)*.26);c.stroke()
    c.set_source_rgba(.95,.72,.42,.7);c.set_line_width(.005);c.move_to(hx-math.cos(q)*.33+.006,hy-math.sin(q)*.33);c.line_to(hx+math.cos(q)*.25+.006,hy+math.sin(q)*.25);c.stroke()
    # arm: forearm, hand, wide sleeve hanging
    c.set_source_rgb(.50,.31,.21);c.set_line_width(.036);c.move_to(ex,ey);c.line_to(hx,hy);c.stroke();c.arc(hx,hy,.023,0,7);c.fill()
    mxx,myy=ex+(hx-ex)*.45,ey+(hy-ey)*.45
    c.move_to(.03,-.825);c.curve_to(.07,-.83,ex-.05,ey-.055,mxx-.012,myy-.030);c.line_to(mxx+.030,myy+.022);c.curve_to(ex+.03-f(2,.8),ey+.12,ex-.06-f(3,1),ey+.17,.07,-.62);c.close_path()
    lg(c,.02,-.83,.18,-.66,(0,.88,.68,.44,1),(.35,.50,.41,.33,1),(1,.18,.15,.16,1));c.fill()
    c.set_source_rgba(.05,.03,.06,.45);c.move_to(.08,-.76);c.curve_to(ex-.02,ey,ex,ey+.05,ex-.01,ey+.11);c.curve_to(ex-.03,ey+.07,.12,-.74,.08,-.76);c.fill()
    # head in profile looking right and slightly up
    c.save();c.translate(.025,-.905);c.rotate(-.12*up)
    c.set_source_rgb(.38,.23,.16);c.rectangle(-.022,.02,.05,.07);c.fill()
    c.move_to(-.045,-.045);c.curve_to(-.02,-.075,.035,-.072,.046,-.035);c.line_to(.047,-.018);c.line_to(.066,.008);c.line_to(.050,.014);c.line_to(.050,.045);c.line_to(0,.05);c.line_to(-.045,.02);c.close_path()
    lg(c,-.05,0,.065,0,(0,.25,.14,.11,1),(.55,.47,.29,.20,1),(1,.88,.62,.40,1));c.fill()
    c.set_source_rgba(.10,.05,.04,.8);c.set_line_width(.007);c.move_to(.026,-.018);c.line_to(.044,-.020);c.stroke()
    # hair and beard, grey, blown left
    c.move_to(.044,-.040);c.curve_to(.02,-.095,-.055,-.085,-.062,-.03);c.curve_to(-.10,-.02+f(1,.6),-.14,-.01+f(2,1),-.19,.0+f(3,1.6));c.curve_to(-.15,.025+f(3,1.4),-.13,.035+f(2.4,1),-.15,.06+f(3.3,1.3));c.curve_to(-.09,.055,-.06,.075,-.035,.05);c.curve_to(-.022,.02,-.03,-.01,-.012,-.03);c.curve_to(.01,-.045,.03,-.045,.044,-.040);c.close_path()
    lg(c,-.18,0,.05,0,(0,.30,.32,.36,1),(.6,.50,.50,.50,1),(1,.93,.84,.68,1));c.fill()
    c.move_to(.052,.018);c.curve_to(.075,.06,.045,.10,.02+f(1,.5),.135);c.curve_to(.0+f(1.5,.8),.17,-.03+f(2,1),.165,-.055+f(2.4,1.2),.175);c.curve_to(-.03,.12,-.04,.08,-.030,.035);c.curve_to(0,.045,.025,.03,.052,.018);c.close_path()
    lg(c,-.05,0,.06,0,(0,.36,.37,.40,1),(1,.95,.87,.72,1));c.fill()
    c.set_source_rgba(.25,.25,.30,.6);c.set_line_width(.005)
    for k in range(4):c.move_to(.03-k*.018,.045);c.curve_to(.03-k*.02,.09,.0-k*.01,.12,-.01-k*.012+f(2,1),.15);c.stroke()
    c.restore();c.restore()
random.seed(5)
FR=[(random.random(),random.random(),random.choice([0,0,1,2,0,4,3]),random.choice([(.20,.13,.10),(.28,.12,.09),(.14,.15,.18),(.30,.22,.13),(.17,.09,.10)])) for _ in range(60)]
WK=[(random.uniform(-1.0,1.0),-1.6+i*.30+random.random()*.3,random.choice([0,1,2,0,4,3]),random.choice([(.20,.13,.10),(.32,.12,.09),(.13,.16,.20),(.34,.24,.13),(.17,.09,.10)]),random.uniform(.72,1.05)) for i in range(74)]
def frame(T,seed):
    s=max(i for i in range(6) if T>=CUT[i]);t=T-CUT[s];d=CUT[s+1]-CUT[s];u=t/d
    P=np.zeros(8,np.float32);w,h=W//2,H//2
    if s==0:sh=0;P[4]=.44
    elif s==1:sh=1;P[4]=.60
    elif s==2:sh=2;P[4]=.70;P[5]=.15
    elif s==3:sh=2;P[4]=.60;P[5]=.35+.65*E(0,1.2,t)
    elif s==4:sh=3;o=E(.0,1.7,t);P[:6]=[.02+1.45*o,3.1-.5*u,1.7,t*.6,.34,.35+.65*o]
    else:sh=3;P[:6]=[1.75,.98+.22*E(0,4.8,t),2.75,1+t*.42,.42,1]
    im=np.empty((h,w,3),np.uint8);an=np.empty((h,w),np.float32)
    L.scene(sh,C.c_float(T if s<4 else T),ptr(P,F),w,h,ptr(im,U),ptr(an,F))
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
    raw=bytearray(W*H*4);buf=np.frombuffer(raw,np.uint8).reshape(H,W,4);sf=cr.ImageSurface.create_for_data(raw,cr.FORMAT_ARGB32,W,H);c=cr.Context(sf)
    if s==0:
        for i,(a,b,k,col) in enumerate(FR[:45]):
            row=i//15;hh=[205,262,335][row]*(.85+.3*b)*(.62 if k==3 else 1)
            person(c,30+(i%15)*132+a*70-row*30,[985,1062,1175][row]+b*14+2*math.sin(T*1.6+i),hh,[q*[1.5,1.15,.8][row] for q in col],T,k,(1,.74,.42,.9))
    if s==1:
        rs=[(-t*130+1900-i*330,668+(i%2)*18,132,i*1.7) for i in range(-1,7)]
        for q in rs:chariot(c,q[0],q[1],q[2],T,q[3])
        for i in range(-1,4):chariot(c,1900-t*300-i*690,925+(i%2)*26,262,T,i*2.1+.5)
    if s in(2,3):
        if s==2:X,Y,S=700,1012,735
        else:X,Y,S=470,900,430
        c.set_source_rgb(.09,.08,.09);c.move_to(-10,H);k=S/1120*1.15
        for px,py in((-500,60),(-420,-10),(-250,14),(-200,-8),(190,-6),(250,40),(330,70),(420,190),(520,420),(560,900)):c.line_to(X+px*k*1.1,Y+py*k)
        c.line_to(X-10,H+900);c.line_to(-900,H+900);c.close_path();c.fill()
        c.set_source_rgba(.75,.62,.42,.5);c.set_line_width(7*k+2);c.move_to(X+190*k,Y);c.line_to(X+280*k,Y+46*k);c.line_to(X+365*k,Y+74*k);c.line_to(X+465*k,Y+200*k);c.stroke()
        moses(c,X,Y,S,T,E(0,1.3,t) if s==2 else 1)
    if s==5:
        z0=P[3];vals=[]
        for x0,z,k,col,hs in WK:
            zz=z+3.2-t*.12
            if z+2.62>1.3 and not(abs(x0)<.30 and zz<2.6):vals.append((zz,x0*1.45,k,col,hs))
        for zz,x0,k,col,hs in sorted(vals,reverse=True):
            fy=P[4]*H+P[1]/zz*H;fx=W/2+x0/zz*H;hp=.62*hs*(.65 if k==3 else 1)/zz*H
            f=1-math.exp(-zz*zz*.0035*1.6);cc=[q*(1-f)+g*f for q,g in zip(col,(1,.86,.56))]
            person(c,fx,fy+hp*.006*math.sin(T*3.6+x0*9),hp,cc,T*1.2,k,(1,.82,.5,.9*(1-f)),pid=x0*13)
    al=buf[...,3:4].astype(np.uint16);fg=buf[...,2::-1].astype(np.uint16)
    im=np.minimum(255,fg+im*(255-al)//255).astype(np.uint8)
    if s==1: # dust over the legs
        yy=np.arange(H)[:,None];
        n=cv2.resize(cv2.GaussianBlur(np.random.default_rng(3).random((40,60)).astype(np.float32),(0,0),1.6),(W*2,H),interpolation=cv2.INTER_CUBIC);n=(n-n.min())/(n.max()-n.min())
        n=np.hstack([n,n[:,::-1]]);o=int(T*260);n=n[:,o%W:o%W+W];b=np.exp(-((yy-930)/95.)**2)*.92+np.exp(-((yy-690)/36.)**2)*.5
        a=np.clip(b*n*1.15,0,.92)[...,None].astype(np.float32);im=(im*(1-a)+np.array([226,130,62],np.float32)*a).astype(np.uint8)
    im=np.ascontiguousarray(im);out=np.empty_like(im);L.paint(W,H,ptr(im,U),ptr(an,F),seed,ptr(out,U));return out
if __name__=='__main__':
    R=[cv2.resize(frame(q,1),(960,540),interpolation=cv2.INTER_AREA) for q in(1.2,3.6,6,8.5,10.6,14)]
    cv2.imwrite('out/ps.jpg',cv2.cvtColor(np.vstack([np.hstack(R[i:i+2]) for i in(0,2,4)]),cv2.COLOR_RGB2BGR))

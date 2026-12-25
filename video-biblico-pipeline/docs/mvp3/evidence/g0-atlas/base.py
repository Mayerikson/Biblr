import json,numpy as np,cv2,cairocffi as cr,math,ctypes,ctypes.util
CO=math.cos(math.radians(30))
class M:
    def __init__(s,l0,l1,b0,b1,K):s.l0,s.b1,s.K=l0,b1,K;s.W=int((l1-l0)*CO*K);s.H=int((b1-b0)*K)
    def p(s,lo,la):return ((lo-s.l0)*CO*s.K,(s.b1-la)*s.K)
FAR=M(29.6,35.4,27.4,33.2,800);NEAR=M(31.6,33.6,29.0,31.3,2400)
def noise(h,w,g,seed,o=4):
    r=np.random.default_rng(seed);a=np.zeros((h,w),np.float32);k=1.
    for i in range(o):
        a+=k*cv2.resize(r.random((max(2,int(h/g)+2),max(2,int(w/g)+2))).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC);k*=.5;g/=2
    return (a-a.min())/(a.max()-a.min())
_ft={}
def font(c,path,size):
    # freetype via cairo
    if path not in _ft:
        from cairocffi import ffi;ft=ctypes.CDLL(ctypes.util.find_library('freetype') or 'libfreetype.so.6');cl=ctypes.CDLL('libcairo.so.2')
        global _lib
        if '_lib' not in globals():_lib=ctypes.c_void_p();ft.FT_Init_FreeType(ctypes.byref(_lib))
        f=ctypes.c_void_p();assert ft.FT_New_Face(_lib,path.encode(),0,ctypes.byref(f))==0
        cl.cairo_ft_font_face_create_for_ft_face.restype=ctypes.c_void_p;q=cl.cairo_ft_font_face_create_for_ft_face(f,0);_ft[path]=(cr.FontFace._from_pointer(ffi.cast('cairo_font_face_t *',q),True),f)
    o=cr.FontOptions();o.set_hint_style(cr.HINT_STYLE_NONE);o.set_hint_metrics(cr.HINT_METRICS_OFF);c.set_font_options(o)
    c.set_font_face(_ft[path][0]);c.set_font_size(size)
def surf(w,h):
    st=cr.ImageSurface.format_stride_for_width(cr.FORMAT_ARGB32,w);raw=bytearray(st*h);return raw,cr.Context(cr.ImageSurface.create_for_data(raw,cr.FORMAT_ARGB32,w,h)),np.frombuffer(raw,np.uint8).reshape(h,w,4)
def over(im,b):
    a=b[...,3:4].astype(np.uint16);return np.minimum(255,b[...,2::-1]+(im.astype(np.uint16)*(255-a)//255)).astype(np.uint8)
def text(c,s,x,y,path,size,col,track=0,rot=0,anchor=.5,halo=None):
    font(c,path,size);adv=[c.text_extents(q)[4]*(1.55 if q==' ' and 'ale' in path else 1)+track for q in s];w=sum(adv)-track;c.save();c.translate(x,y);c.rotate(rot);x0=-w*anchor
    for pas in(0,1):
        xx=x0
        for q,a in zip(s,adv):
            c.move_to(xx,0);c.text_path(q);xx+=a
        if pas==0:
            if halo:c.set_source_rgba(*halo);c.set_line_width(size*.16);c.set_line_join(1);c.stroke()
            else:c.new_path()
        else:c.set_source_rgba(*col);c.fill()
    c.restore();return w
def geo(n):return json.load(open(f'geo/{n}.json'))['features']
def rings(g):
    t=g['type'];co=g['coordinates'];P=[co] if t=='Polygon' else co if t=='MultiPolygon' else []
    for p in P:yield from p
INK=(.24,.13,.08)
def build(m):
    W,H,K=m.W,m.H,m.K;k=K/900
    land=np.zeros((H,W),np.uint8)
    for f in geo('ne_10m_land'):
        for r in rings(f['geometry']):
            a=np.array(r,float)[:,:2]
            if a[:,0].max()<m.l0-1 or a[:,0].min()>40 or a[:,1].min()>m.b1+2:continue
            q=np.stack([(a[:,0]-m.l0)*CO*K,(m.b1-a[:,1])*K],1);cv2.fillPoly(land,[np.clip(q,-30000,30000).astype(np.int32)],255)
    for f in geo('ne_10m_lakes'):
        for r in rings(f['geometry']):
            a=np.array(r,float)[:,:2]
            if a[:,0].min()<30.5 or a[:,0].max()>36 or a[:,1].min()<27 or a[:,1].max()>32.5:continue
            if 'Bitter' in str(f['properties'].get('name')) or True:
                q=np.stack([(a[:,0]-m.l0)*CO*K,(m.b1-a[:,1])*K],1);cv2.fillPoly(land,[q.astype(np.int32)],0)
    land=cv2.GaussianBlur(land,(0,0),7*k);nz=(noise(H,W,46*k,4,3)-.5)*70;land=((land.astype(np.float32)+nz*((land>12)&(land<243)))>127).astype(np.uint8)
    n1=noise(H,W,420,1,6)[...,None];n2=noise(H,W,9,2,2)[...,None]
    sand=np.array([226,200,150],np.float32)*(.86+.22*n1)*(.965+.07*n2)
    dl=cv2.distanceTransform(land,2,5)/k;ds=cv2.distanceTransform(1-land,2,5)/k
    sand-=(np.exp(-dl/16)[...,None]*np.array([26,42,52],np.float32))
    wob=ds+(noise(H,W,60*k,9,3)-.5)*5
    sea=np.array([38,92,104],np.float32)*(.80+.42*n1)*(.96+.08*n2);sea+=np.exp(-ds/22)[...,None]*np.array([74,84,62],np.float32)
    sp=6+wob*.055;ph=np.abs(((wob/sp)%1)-.5);ln=np.clip((ph-.36)*9,0,1)*np.clip(1-wob/170,0,1)*(wob>3);sea=sea*(1-.55*ln[...,None])+np.array([206,214,186],np.float32)*.55*ln[...,None]
    raw,c,b=surf(W,H);rnd=np.random.default_rng(12)
    c.set_line_cap(1);c.set_line_join(1)
    def L(lo,la):
        x,y=m.p(lo,la);return 0<=x<W and 0<=y<H and land[int(y),int(x)]==1
    # rivers
    for f in geo('ne_10m_rivers_lake_centerlines'):
        g=f['geometry']
        if not g:continue
        for ls in([g['coordinates']] if g['type']=='LineString' else g['coordinates']):
            a=np.array(ls)[:,:2]
            if a[:,0].max()<29.6 or a[:,0].min()>33.2 or a[:,1].max()<27 or a[:,1].min()>33 or 'Canal' in str(f['properties'].get('name')):continue
            for w,col in((13*k,INK+(.8,)),(9*k,(.20,.42,.45,1)),(2*k,(.75,.82,.72,.7))):
                c.new_path()
                for lo,la in a:c.line_to(*m.p(lo,la))
                c.set_source_rgba(*col);c.set_line_width(w);c.stroke()
    pts=[]
    def scat(n,l0,l1,b0,b1,ax,kind,s,sl=0):
        for _ in range(n):
            la=rnd.uniform(b0,b1);lo=rnd.uniform(l0,l1)+sl*(la-b0)
            if L(lo,la) and dl[int(m.p(lo,la)[1]),int(m.p(lo,la)[0])]>34:pts.append((la,lo,kind,s*rnd.uniform(.7,1.25)))
    scat(150,32.2,33.1,27.6,29.62,0,'m',40,-.32);scat(110,33.35,34.3,27.9,29.0,0,'m',50);scat(46,33.2,34.4,29.1,29.75,0,'m',28);scat(26,31.5,32.15,29.3,29.95,0,'m',25)
    scat(70,32.6,34.2,30.3,31.0,0,'d',30);scat(30,30.3,31.0,29.0,30.0,0,'d',30);scat(70,30.6,31.9,30.3,31.3,0,'p',17);scat(16,30.9,31.3,28.5,30.0,0,'p',15)
    if m is NEAR:scat(26,32.55,33.1,29.75,30.3,0,'d',15);scat(20,32.0,32.38,29.95,30.3,0,'d',15)
    pts.sort(reverse=True)
    for la,lo,kd,s in pts:
        x,y=m.p(lo,la);s*=k*(.62 if m is NEAR else 1);sd=rnd.random()
        if kd=='m':
            j=[rnd.uniform(-.09,.09) for _ in range(8)];w=s*1.25
            R=[(-1,0),(-.72,-.26+j[0]),(-.55,-.30+j[1]),(-.34,-.72+j[2]),(-.20,-.66+j[3]),(-.02,-1.0+j[4]),(.14,-.80+j[5]),(.27,-.84+j[6]),(.50,-.42+j[7]),(.66,-.40),(1.05,0)]
            Q=[(x+u*w,y+v*s*.95) for u,v in R]
            c.move_to(*Q[0])
            for q0,q1 in zip(Q,Q[1:]):c.curve_to(q0[0]+(q1[0]-q0[0])*.5,q0[1]+(q1[1]-q0[1])*.25,q0[0]+(q1[0]-q0[0])*.6,q0[1]+(q1[1]-q0[1])*.85,*q1)
            c.curve_to(x+w*.4,y+s*.10,x-w*.4,y+s*.10,*Q[0]);c.close_path();c.set_source_rgba(.73,.60,.42,1);c.fill_preserve();c.set_source_rgba(*INK,.9);c.set_line_width(2.2*k);c.stroke()
            for (pu,pv),ln in (((-.34,R[3][1]),.5),((-.02,R[5][1]),.85),((.27,R[7][1]),.6)):
                for q in range(6):
                    u=q/6;c.set_source_rgba(.33,.20,.14,.75);c.set_line_width(1.9*k);X=x+(pu+u*.26)*w;Y=y+(pv+u*.42+.04)*s*.95;c.move_to(X,Y);c.curve_to(X+w*.02,Y+s*ln*.2,X+w*.05,Y+s*ln*.3,X+w*.07,min(y,Y+s*ln*(.62-u*.4)));c.stroke()
        elif kd=='d':
            c.set_source_rgba(*INK,.45);c.set_line_width(1.8*k);c.move_to(x-s,y);c.curve_to(x-s*.4,y-s*.42,x+s*.2,y-s*.42,x+s,y);c.stroke()
            for q in range(5):c.arc(x+(q-2)*s*.3,y+s*.16,1.2*k,0,7);c.fill()
        else:
            c.set_source_rgba(.20,.25,.12,.85);c.set_line_width(2.*k);c.move_to(x,y);c.curve_to(x+s*.1,y-s*.5,x,y-s*.9,x+s*.1,y-s*1.4);c.stroke()
            for q in range(6):
                a=math.pi*(1+q/5);c.move_to(x+s*.1,y-s*1.4);c.curve_to(x+s*.1+math.cos(a)*s*.4,y-s*1.4+math.sin(a)*s*.5,x+s*.1+math.cos(a)*s*.7,y-s*1.4+math.sin(a)*s*.35,x+s*.1+math.cos(a)*s*.85,y-s*1.1+math.sin(a)*s*.1);c.stroke()
    cs,_=cv2.findContours(land,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    for q in cs:
        if len(q)<60:continue
        c.new_path()
        on=False
        for x,y in np.vstack([q[::3,0],q[:1,0]]):
            if 6<x<W-7 and 6<y<H-7:(c.line_to if on else c.move_to)(x,y);on=True
            else:on=False
        c.set_source_rgba(*INK,1);c.set_line_width(4.2*k);c.stroke()
    lab=c;SC='f/fellsc.ttf';IT='f/fellit.ttf';hl=(.90,.80,.60,.75)
    if m is FAR:
        for s,lo,la,sz,tr,ro in(("Egito",31.47,29.60,104,30,0),("Sinai",33.32,30.02,120,46,0),("Deserto de Etã",33.05,30.42,56,5,0)):text(c,s,*m.p(lo,la),SC,sz,INK+(.95,),tr,ro,.5,hl)
        text(c,"Mar Grande",*m.p(33.1,31.68),SC,84,(.93,.90,.76,.95),26,0,.5);text(c,"Rio Nilo",*m.p(31.12,29.2),IT,38,INK+(.9,),4,1.35,.5,hl)
        text(c,"Mar Vermelho",*m.p(32.585,29.60),SC,37,(.95,.92,.78,1),3,1.22,.5)
        # compass
        X,Y=m.p(34.45,31.35)
        c.set_source_rgba(.93,.90,.76,.8);c.set_line_width(2)
        for r in(60,66):c.arc(X,Y,r,0,7);c.stroke()
        for q in range(16):
            a=q*math.pi/8;r=[105,40,70,40][q%4];c.move_to(X,Y);c.line_to(X+math.sin(a-.2)*18,Y-math.cos(a-.2)*18);c.line_to(X+math.sin(a)*r,Y-math.cos(a)*r);c.line_to(X+math.sin(a+.2)*18,Y-math.cos(a+.2)*18);c.close_path();c.set_source_rgba(*((.93,.90,.76,.95) if q%2==0 else (.70,.24,.14,.95)));c.fill()
        text(c,"N",X,Y-116,SC,40,(.93,.90,.76,1))
    mk=land[...,None]>0;full=np.clip(np.where(mk,sand,sea),0,255).astype(np.uint8);full=over(full,b)
    bed=np.array([206,164,104],np.float32)*(.72+.42*noise(H,W,120,21,6)[...,None])*(.93+.14*n2)
    rp=np.sin((np.arange(H)[:,None]+noise(H,W,200,22,4)*420)/9.);bed*=1+.055*rp[...,None];bed=np.clip(bed,0,255).astype(np.uint8)
    return full,bed,land
if __name__=='__main__':
    for n,m in(('far',FAR),('near',NEAR)):
        a,b,l=build(m);np.savez(f'geo/{n}.npz',a=a,b=b,l=l);print(n,a.shape);cv2.imwrite(f'out/{n}.jpg',cv2.resize(a,None,fx=1000/a.shape[1],fy=1000/a.shape[1],interpolation=cv2.INTER_AREA)[...,::-1])

#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;
static inline float fr(float x){return x-floorf(x);}
static inline float cl(float x){return x<0?0:x>1?1:x;}
static inline float mx(float a,float b,float t){return a+(b-a)*t;}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float h2(int x,int y){unsigned n=x*374761393u+y*668265263u;n=(n^(n>>13))*1274126177u;return ((n^(n>>16))&0xffffff)/16777216.f;}
static float ns(float x,float y){int i=floorf(x),j=floorf(y);float a=x-i,b=y-j;a=a*a*(3-2*a);b=b*b*(3-2*b);
 return mx(mx(h2(i,j),h2(i+1,j),a),mx(h2(i,j+1),h2(i+1,j+1),a),b);}
static float fb(float x,float y,int o){float s=0,a=.5;for(int i=0;i<o;i++){s+=a*ns(x,y);float t=x*1.6f+y*1.2f;y=-x*1.2f+y*1.6f+7.3f;x=t+3.1f;a*=.5f;}return s;}
typedef struct{float r,g,b;}V;
static V v(float r,float g,float b){V q={r,g,b};return q;}
static V m(V a,V b,float t){t=cl(t);return v(mx(a.r,b.r,t),mx(a.g,b.g,t),mx(a.b,b.b,t));}
static V ad(V a,V b,float t){return v(a.r+b.r*t,a.g+b.g*t,a.b+b.b*t);}
/* sky with swirling cloud; mood 0 dusk 1 fire 2 storm */
static V sky(float x,float y,float t,int mood,float hy,float*an){
 float qx=fb(x*2.2f+t*.05f,y*3.f,4),qy=fb(x*2.2f+5.2f,y*3.f-t*.04f,4);
 float f=fb(x*2.f+2.6f*qx+t*.10f,y*3.2f+2.6f*qy,5);
 *an=(qx-.47f)*5.f+(qy-.47f)*3.f;
 float d=cl((hy-y)/hy);V c;
 if(mood==0){c=m(v(.93,.66,.34),v(.20,.33,.42),ss(0,.42,d));c=m(c,v(.07,.12,.20),ss(.35,1,d));
  c=m(c,v(.10,.14,.21),ss(.42,.62,f)*ss(.02,.3,d));c=m(c,v(.96,.74,.45),ss(.56,.40,f)*.35f*ss(.6,.05,d));}
 else if(mood==1){c=m(v(1,.72,.30),v(.72,.24,.10),ss(0,.5,d));c=m(c,v(.20,.07,.08),ss(.35,1,d));
  c=m(c,v(.28,.10,.08),ss(.42,.64,f)*.85f);c=m(c,v(1,.66,.28),ss(.5,.34,f)*.5f);
  float s=hypotf(x+.12f,(y-hy+.17f));c=m(c,v(1,.93,.70),ss(.092,.080,s));c=ad(c,v(1,.5,.15),.45f*expf(-s*5));}
 else {c=m(v(.55,.68,.66),v(.13,.24,.32),ss(0,.5,d));c=m(c,v(.04,.07,.13),ss(.3,1,d));
  c=m(c,v(.05,.08,.14),ss(.44,.6,f));c=m(c,v(.50,.62,.62),ss(.47,.30,f)*.42f);
  c=ad(c,v(.95,.75,.42),.55f*expf(-hypotf(x-.16f,(y-hy*.62f))*4.5f)*ss(.62,.36,f));}
 return c;}
static V sea(float X,float Z,float t,V lit,float rough,float*an){ /* world plane */
 float w=fb(X*1.3f+t*.15f,Z*2.4f-t*.55f,4)+.35f*sinf(Z*3.1f+X*.7f-t*1.8f+3*fb(X*.6f,Z*.6f,2));
 float w2=fb(X*5.f,Z*8.f-t*1.2f,3);
 V c=m(v(.02,.09,.14),v(.05,.30,.34),ss(.15,.75,w));c=m(c,lit,ss(.55,.95,w)*.75f);
 c=m(c,v(.86,.90,.84),ss(.72,.95,w*.72f+w2*.5f)*rough);*an=.15f*sinf(X*2+t);return c;}
/* p: [0]=open w,[1]=cam height c,[2]=wall H,[3]=dolly z,[4]=horizon y,[5]=light */
void scene(int sh,float t,const float*p,int W,int H,u8*o,float*ang){
#pragma omp parallel for schedule(dynamic,8)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
  float x=(i+.5f-W*.5f)/H,y=(j+.5f)/H,a=0;V c;float hy=p[4];
  if(sh==0){
   if(y<hy)c=sky(x,y,t,0,hy,&a);
   else{float z=.16f/(y-hy+.004f);c=sea(x*z*4.5f,z*3.2f,t,v(.90,.62,.34),.7f,&a);c=m(c,sea(x*z*9.f,z*7.f+3,t*1.3f,v(.88,.66,.42),.5f,&a),.45f);
    c=m(c,v(.86,.62,.36),ss(1.5f,14,z)*.8f);
    c=m(c,v(1,.80,.50),.55f*ss(.13f,0,fabsf(x+.05f)*(1+0*z))*ss(.55,.8,fb(x*24,z*9-t*2,3)));
    float sh1=.86f+.012f*sinf(x*9+t)+.03f*(fb(x*4,t*.4f,3)-.5f);float s=ss(sh1-.004f,sh1+.004f,y);
    c=m(c,v(.90,.86,.74),ss(.03,0,fabsf(y-sh1))*.8f);c=m(c,m(v(.30,.20,.13),v(.16,.10,.08),ss(.86,1,y)),s);}
  }else if(sh==1){
   if(y<hy)c=sky(x,y,t,1,hy,&a);else{float f=fb(x*4+t*.6f,y*9,4);c=m(v(.70,.33,.13),v(.12,.05,.05),ss(hy,1,y));c=m(c,v(.90,.50,.20),ss(.5,.8,f)*.4f);a=.1f;}
   float d=fb(x*3.f-t*.55f,y*4.f+t*.15f,5);float b=ss(.26,0,fabsf(y-hy-.02f));c=m(c,v(.95,.58,.26),b*ss(.32,.68,d)*.85f);
  }else if(sh==2){ c=sky(x,y,t,2,hy,&a);
   if(y>hy){float z=.13f/(y-hy+.004f);float a2;V s=sea(x*z*4.6f,z*3.f,t*1.7f,v(.62,.74,.70),1,&a2);c=m(s,v(.42,.55,.55),ss(1.2f,9,z)*.8f);a=a2;}
   /* wind streaks, coming from the right */
   float s=fb(x*2.2f+t*2.6f,y*26.f+2*fb(x*3+t*1.5f,y*4,2),3);c=m(c,v(.85,.88,.80),ss(.56,.80,s)*p[5]*ss(1,.45,y));
   if(p[5]>.3f)a=a*(1-p[5]*.6f)+.12f*sinf(x*6+t*3);
  }else{
   float cw=p[0],ch=p[1],hh=p[2],dz=p[3];float dx=x,dy=y-hy;float ax=fabsf(dx)+1e-4f;
   float wob=.10f*(fb(7+(dx>0)*9.f,t*.6f,2)-.4f);int hit=0;V fog=v(1,.86,.56);
   float a2=0;c=v(0,0,0);float z=99;
   if(dy>1e-4f&&ch>hh){float z1=(ch-hh)/dy;float X=dx*z1;float e=cw*(1+.5f*(fb(z1*1.6f+dz+(dx>0)*9,t*.9f,3)-.45f)*1.6f);
     if(fabsf(X)>e){hit=1;z=z1;c=sea(X*1.5f,z1+dz,t*1.3f,v(.82,.72,.48),.8f,&a2);c=m(c,v(.93,.95,.88),ss(.5f,0,(fabsf(X)-e))*(.45f+.6f*fb(X*4,z1*3-t*2,3)));a=a2+.4f*(dx>0?1:-1)*ss(.7,0,fabsf(X)-e);}}
   if(!hit){float zw=cw*(1+wob)/ax,zf=dy>1e-4f?ch/dy:1e9;
     if(zf<zw){z=zf;float X=dx*z,Z=z+dz;float f=fb(X*3,Z*2.2f,5);c=m(v(.36,.25,.15),v(.70,.52,.31),f*1.3f);
       float wet=ss(.45,.72,fb(X*1.7f+4,Z*.9f,3)+.25f*fabsf(X)/cw);c=m(c,v(.92,.76,.48),wet*.6f);
       c=m(c,v(.86,.92,.86),ss(.82,1.0,fabsf(X)/cw+.12f*(fb(Z*3,t*1.5f,3)-.4f))*.8f);a=.05f;}
     else{z=zw;float Y=ch-dy*z,Z=z+dz;float top=hh*(1+.16f*(fb(Z*1.1f+(dx>0)*5,t*.5f,3)-.45f)*2);
       if(Y<top){hit=2;float u=Y/top;float f=fb(Z*2.6f+(dx>0)*31,Y*1.1f+t*.9f,5),g=fb(Z*7.f,Y*2.f+t*1.8f,3);
        c=m(v(.01,.10,.16),v(.04,.40,.42),ss(.25,.72,f));c=m(c,v(.45,.80,.66),ss(.5,.95,u)*.45f+ss(.62,.85,f)*.4f);
        c=m(c,v(.93,.96,.88),ss(.86,1,u+.22f*(g-.45f))+ss(.13,0,u+.12f*(g-.5f))*.75f+ss(.66,.82,g)*.35f);
        a=1.35f*(dx>0?1:-1)+.9f*(f-.47f);}
       else if(dy>0&&ch>hh){c=sea(dx*z*1.5f,Z,t*1.3f,v(.82,.72,.48),.8f,&a);c=m(c,v(.93,.95,.88),.55f);}
       else{c=sky(x,y,t,2,hy,&a);z=0;c=m(c,v(1,.80,.46),.75f*expf(-hypotf(x,(y-hy)*.8f)*3.4f));}}}
   if(z>0)c=m(c,fog,1-expf(-z*z*.0035f*p[5]*1.6f));
   float gl=hypotf(x,(y-hy)*.75f);c=ad(c,v(1,.74,.38),p[5]*.55f*expf(-gl*8.f));
  }
  u8*q=o+3*(j*W+i);q[0]=cl(c.r)*255;q[1]=cl(c.g)*255;q[2]=cl(c.b)*255;ang[j*W+i]=a;}
}
/* stroke painter. src WxH rgb, ang at half res */
void paint(int W,int H,const u8*src,const float*ang,int seed,u8*out){
 float*C=malloc(sizeof(float)*W*H*4);
 #pragma omp parallel for
 for(int i=0;i<W*H;i++){C[4*i]=src[3*i]*.8f;C[4*i+1]=src[3*i+1]*.8f;C[4*i+2]=src[3*i+2]*.8f;C[4*i+3]=0;}
 int gr[4]={17,10,6,4};float L[4]={62,34,19,10},wd[4]={13,7.5,4.2,2.5},th[4]={-1,16,24,30};
 for(int l=0;l<4;l++){int g=gr[l];int ny=H/g+1,nx=W/g+1;
  /* two bands of rows in parallel, gap safe */
  int band=(int)(2*L[l]/g)+2;int nb=ny/band+1;
  for(int par=0;par<2;par++)
  #pragma omp parallel for schedule(dynamic,1)
  for(int b=par;b<nb;b+=2)for(int k=0;k<band*nx;k++){int kk=(k*(long)7919+b*31)%(band*nx);int gy=b*band+kk/nx,gx=kk%nx;if(gy>=ny)continue;
   float r1=h2(gx+l*999,gy+7),r2=h2(gx+55,gy+l*333),r3=h2(gx+9+seed*131,gy+3+l);
   int cx=(gx+r1)*g+(r3-.5f)*3,cy=(gy+r2)*g;if(cx<1||cy<1||cx>=W-1||cy>=H-1)continue;
   const u8*s=src+3*(cy*W+cx);float*cv=C+4*(cy*W+cx);
   float df=fabsf(cv[0]-s[0])+fabsf(cv[1]-s[1])+fabsf(cv[2]-s[2]);if(df<th[l]*.75f)continue;float wk=th[l]<0?1:ss(th[l]*.75f,th[l]*1.9f,df);
   float a=ang[(cy/2)*(W/2)+cx/2]+(r3-.5f)*.35f+(r1-.5f)*.5f;
   if(l>=2){int e=3;const u8*xa=s+3*(cx+e<W?e:0),*xb=s-3*(cx>=e?e:0),*ya=src+3*((cy+e<H?cy+e:cy)*W+cx),*yb=src+3*((cy>=e?cy-e:cy)*W+cx);
     float gxx=(xa[0]+xa[1]+xa[2])-(xb[0]+xb[1]+xb[2]),gyy=(ya[0]+ya[1]+ya[2])-(yb[0]+yb[1]+yb[2]);float gm=ss(25,130,fabsf(gxx)+fabsf(gyy)),b2=atan2f(gxx,-gyy);float vx=(1-gm)*cosf(2*a)+gm*cosf(2*b2),vy=(1-gm)*sinf(2*a)+gm*sinf(2*b2);a=.5f*atan2f(vy,vx);}
   float ca=cosf(a),sa=sinf(a),hl=L[l]*(.7f+.6f*r2)*.5f,hw=wd[l]*(.7f+.6f*r1)*.5f+.6f;
   float jt=(r1-.5f)*20*(l<2?1:.6f),jw=(r2-.5f)*9;float cr=s[0]+jt+jw,cg=s[1]+jt,cb=s[2]+jt-jw;
   int R=hl*fabsf(ca)+hw*fabsf(sa)+2,Q=hl*fabsf(sa)+hw*fabsf(ca)+2;int sd=gx*17+gy*131+l;
   for(int y=cy-Q;y<=cy+Q;y++){if(y<0||y>=H)continue;for(int x=cx-R;x<=cx+R;x++){if(x<0||x>=W)continue;
     float dx=x-cx,dy=y-cy;float u=(dx*ca+dy*sa)/hl,vv=(-dx*sa+dy*ca)/hw;vv+=.25f*u*u*(r1-.5f)*2;
     if(fabsf(u)>=1||fabsf(vv)>=1)continue;
     float br=h2((int)((vv+1)*hw*1.1f),sd);float al=cl((1-fabsf(vv))*hw*.9f)*cl((1-fabsf(u))*3.2f-br*.9f*(u>0?1:.4f));
     if(al<=0)continue;al*=.93f*wk;float*d=C+4*(y*W+x);float sh=(br-.5f)*13;
     d[0]+=(cr+sh-d[0])*al;d[1]+=(cg+sh-d[1])*al;d[2]+=(cb+sh-d[2])*al;d[3]+=((br*.8f+(1-vv*vv)*.7f)-d[3])*al;}}
  }}
 #pragma omp parallel for
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){float*d=C+4*(y*W+x);int x2=x?x-1:0,y2=y?y-1:0;
  float e=(d[3]-C[4*(y2*W+x2)+3])*17+(h2(x/2,y)-.5f)*4;
  float vx=(x-W*.5f)/W,vy=(y-H*.5f)/H;float vg=1-.55f*powf(vx*vx+vy*vy,1.2f)*1.4f;
  for(int c=0;c<3;c++){float q=(d[c]+e)*vg;out[3*(y*W+x)+c]=q<0?0:q>255?255:q;}}
 free(C);}

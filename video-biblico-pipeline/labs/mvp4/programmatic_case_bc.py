"""One private, bounded B/C continuation of existing P2. No voice dispatch or retry."""
from __future__ import annotations
import argparse, math, time, json, subprocess, shutil, socket
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from labs.mvp4 import programmatic_case_a as p1, programmatic_case_a_p2 as p2
from vbp.character_rigging import solve_two_segment_joint
from vbp.character_motion import planar_gait_sample
W,H,FPS,N=p1.WIDTH,p1.HEIGHT,p1.FPS,p1.FRAMES
BASE=p2.scene_state(N-1)
P2_SHA256='2ea44b22d462077d5090d153f88237adb2ae5a18242049d428867b710db44aef'
SWITCH=(1116.5,467.5)
TARGET_X=1004
WALK_START,WALK_END,RECOVERY_END=12,84,96
PRESS_START,CONTACT,RELEASE=98,120,144
LIGHT_START,LIGHT_END=124,154
B_CUES=[(28,79,'Leo: A luz está pronta?','leo'),(113,173,'Maya: Agora vamos ligar.','maya')]
assert len(B_CUES)==2
def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)
def lerp(a,b,u):
    return tuple(x+(y-x)*u for x,y in zip(a,b))
def envelope(f,a,b,c,d):
    if f<a or f>d:return 0.
    if f<b:return ease((f-a)/(b-a))
    if f<=c:return 1.
    return 1-ease((f-c)/(d-c))
def arm(root,hip,grip):
    shoulder=(root+7,404+hip-501)
    elbow=solve_two_segment_joint(shoulder,grip,p2.ARM_LENGTH,-1)
    return shoulder,elbow
def case_b(f):
    s=dict(BASE,frame=f)
    # P2 remains stationary; only a small response gesture and mouth previs.
    u=envelope(f,103,118,158,185)
    grip=lerp(BASE['grip'],(843.,463.),u)
    shoulder,elbow=arm(s['maya_x'],s['hip_y'],grip)
    active=next((q[3] for q in B_CUES if q[0]<=f<=q[1]),None)
    return dict(s,grip=grip,shoulder=shoulder,elbow=elbow,speaker=active,
        leo_dir=1 if f>=12 else -1,maya_dir=-1 if 18<=f<202 else 1,
        lamp_intensity=0.,camera='wide')
def feet_at(f):
    if f<WALK_START:return BASE['maya_x'],BASE['feet']
    t=min(f-WALK_START,WALK_END-WALK_START)
    vals=[planar_gait_sample(BASE['maya_x'],TARGET_X,t,right,
           duration=WALK_END-WALK_START,interval=9,lane=19,lift=12) for right in (False,True)]
    root=vals[0][0]
    feet=[(v[1],p1.FLOOR-v[2]) for v in vals]
    if f>=WALK_END:
        u=ease((f-WALK_END)/(RECOVERY_END-WALK_END))
        feet=[(x+(TARGET_X+(-19 if i==0 else 19)-x)*u,
                  p1.FLOOR-(10*math.sin(math.pi*u) if i==0 else 0)) for i,(x,y) in enumerate(feet)]
    return root,tuple(feet)
@lru_cache(None)
def hips():
    vv=[]
    for f in range(N):
        root,feet=feet_at(f)
        needed=[p2.REST_HIP_Y]
        for dx,foot in zip((-17,17),feet):
            horizontal=foot[0]-root-dx
            if abs(horizontal)>=p2.REACH: raise ValueError('C foot unreachable')
            needed.append(foot[1]-math.sqrt(p2.REACH*p2.REACH-horizontal*horizontal))
        vv.append(max(needed))
    return tuple(max(v-p2.HIP_SLEW*abs(i-j) for j,v in enumerate(vv)) for i in range(N))
def case_c(f):
    root,feet=feet_at(f)
    hip=hips()[f]
    knees=tuple(solve_two_segment_joint((root+dx,hip),ft,p2.LEG_LENGTH,1)
                for dx,ft in zip((-17,17),feet))
    neutral=(root+35.,505.+(hip-p2.REST_HIP_Y))
    # Touch switch after the foot settles. Exactly one activation.
    u=envelope(f,PRESS_START,CONTACT,RELEASE,172)
    grip=lerp(neutral,SWITCH,u)
    shoulder,elbow=arm(root,hip,grip)
    intensity=ease((f-LIGHT_START)/(LIGHT_END-LIGHT_START))
    return dict(BASE,frame=f,maya_x=root,feet=feet,knees=knees,hip_y=hip,
        shoulder=shoulder,elbow=elbow,grip=grip,speaker=None,leo_dir=1,
        maya_dir=1 if f<173 else -1,lamp_on=f>=LIGHT_START,lamp_intensity=intensity,
        camera='detail' if 124<=f<192 else 'wide')
def validate():
    p2.validate_plan()
    b=[case_b(f) for f in range(N)];c=[case_c(f) for f in range(N)]
    for s in b+c:
        assert s['pot']==BASE['pot'] and s['pot_count']==1 and s['attachment']=='right_table' and s['leo_x']==644
        assert all(abs(math.dist(o,j)-p2.ARM_LENGTH)<1e-5 for o,j in [(s['shoulder'],s['elbow']),(s['elbow'],s['grip'])])
        for dx,kn,ft in zip((-17,17),s['knees'],s['feet']):
            assert abs(math.dist((s['maya_x']+dx,s['hip_y']),kn)-p2.LEG_LENGTH)<1e-5
            assert abs(math.dist(kn,ft)-p2.LEG_LENGTH)<1e-5
    assert b[0]['grip']==BASE['grip']==b[-1]['grip']==c[0]['grip']
    assert b[-1]['maya_x']==c[0]['maya_x']
    assert all(s['lamp_intensity']==0 for s in b)
    assert all(c[i]['lamp_intensity']<=c[i+1]['lamp_intensity'] for i in range(N-1))
    assert c[CONTACT]['grip']==SWITCH and c[LIGHT_START]['grip']==SWITCH
    assert not c[LIGHT_START-1]['lamp_on'] and c[LIGHT_START]['lamp_on']
    assert c[-1]['lamp_intensity']==1 and c[-1]['camera']=='wide' and c[-1]['maya_dir']==-1 and c[-1]['leo_dir']==1
    assert all(c[i+1]['maya_x']>=c[i]['maya_x'] for i in range(N-1))
    assert max(abs(c[i+1]['hip_y']-c[i]['hip_y']) for i in range(N-1))<=p2.HIP_SLEW+1e-5
    assert {s['speaker'] for s in b}=={None,'leo','maya'}
    assert all(b[f]['speaker']==who for a,z,_,who in B_CUES for f in range(a,z+1))
    return {'frames_planned':480,'pot_count':1,'pot_world_position':BASE['pot'],'switch_contact_frame':CONTACT,'lamp_activation_frame':LIGHT_START,'lamp_full_frame':LIGHT_END,'camera_cuts_c':[124,192],'speaker_windows':[{'speaker':who,'start_frame':a,'end_frame_inclusive':z,'text':text} for a,z,text,who in B_CUES],'quality_scope':'geometric/semantic plan only; actual lip sync NOT_RUN','max_c_hip_slew':max(abs(c[i+1]['hip_y']-c[i]['hip_y']) for i in range(N-1))}
def head(p,x,y,skin,hair,direction,opening):
    p1.face(p,x,y,skin,hair,direction)
    if opening>0.1:
        cx=x+16*direction; cy=y+17.7
        h=2+4*opening
        p.ellipse((cx-5,cy-h,cx+5,cy+h),'#713e36')
        if opening>.6:p.line([(cx-3,cy+1),(cx+3,cy+1)],'#e4af9b',1)
def mouth_open(f,active):
    # Visual anticipation only. Actual phonemes must be retimed to Charon WAV.
    return 0.18+0.82*max(0.,math.sin((f%7)*math.pi/6)) if active else 0.
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def caption(im,text):
    draw=ImageDraw.Draw(im,'RGBA'); font=ImageFont.truetype(FONT,30)
    box=draw.textbbox((0,0),text,font=font);tw=box[2]-box[0];th=box[3]-box[1]
    x=(W-tw)//2;y=H-58
    draw.rounded_rectangle((x-20,y-8,x+tw+20,y+th+11),radius=12,fill=(20,31,28,225))
    draw.text((x,y-box[1]),text,font=font,fill='white')
def lit_bg(bg):
    light=Image.new('RGBA',bg.size,(0,0,0,0));d=ImageDraw.Draw(light)
    scale=p1.SCALE
    d.polygon([(1038*scale,401*scale),(875*scale,525*scale),(1090*scale,548*scale)],fill=(255,225,141,86))
    d.ellipse((875*scale,397*scale,1115*scale,570*scale),fill=(255,231,151,35))
    light=light.filter(ImageFilter.GaussianBlur(19*scale))
    return Image.alpha_composite(bg.convert('RGBA'),light).convert('RGB')
def draw_lamp(p,intensity,on):
    # Redraw existing foreground lamp on the table, matching the P1 design.
    p.ellipse((1053,471,1103,481),'#3a5550')
    p.line([(1078,474),(1078,412),(1044,387)],'#3d5752',7)
    p.polygon([(1021,380),(1055,380),(1068,402),(1010,402)],'#426c60')
    t=intensity
    col=tuple(round(a+(b-a)*t) for a,b in zip((208,183,128),(255,243,188)))
    p.line([(1012,402),(1066,402)],col,4)
    p.rect((1107,461,1126,474),'#d3bd86',radius=2)
    p.rect((1110,463,1122,471),'#7b9c60' if on else '#796f55',radius=2)
def frame(bg,lit,s,case):
    f=s['frame']; t=s['lamp_intensity']
    im=Image.blend(bg,lit,t) if t>0 else bg.copy()
    p=p1.Painter(im);p1.leo(p);p2.draw_maya(p,s);p1.draw_pot(p,s['pot'])
    # Redraw the original faces at their identical anchors, with gaze and planned dialogue mouths.
    if s['leo_dir']!=-1 or s['speaker']=='leo':
        head(p,644,320,'#b58668','#34443b',s['leo_dir'],mouth_open(f,s['speaker']=='leo'))
    if s['maya_dir']!=1 or s['speaker']=='maya':
        head(p,s['maya_x'],330+s['hip_y']-501,'#e1ad85','#563934',s['maya_dir'],mouth_open(f,s['speaker']=='maya'))
    if case=='C' and f>=WALK_START:
        draw_lamp(p,t,s['lamp_on'])
        if math.dist(s['grip'],SWITCH)<16:
            x,y=s['grip'];p.ellipse((x-7,y-7,x+7,y+7),'#e1ad85','#9e7158',1)
    if s['camera']=='detail':
        im=im.crop(tuple(round(v*p1.SCALE) for v in (810,296,1258,548)))
    im=im.resize((W,H),Image.Resampling.LANCZOS)
    if case=='B':
        for a,z,text,_ in B_CUES:
            if a<=f<=z:caption(im,text)
    return im
def probe(path,n):
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(path)],timeout=50))
    vs=[s for s in data['streams'] if s['codec_type']=='video'];au=[s for s in data['streams'] if s['codec_type']=='audio']
    assert len(vs)==1 and not au
    s=vs[0]
    assert s['codec_name']=='h264' and s['width']==W and s['height']==H and s['avg_frame_rate']=='24/1' and int(s['nb_read_frames'])==n
    assert abs(float(data['format']['duration'])-n/FPS)<=1/FPS
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-map','0:v:0','-f','null','-'],check=True,timeout=60)
    return {'sha256':p1.file_sha(path),'frames':n,'duration_seconds':float(data['format']['duration']),'codec':'h264','width':W,'height':H,'fps':24,'audio_streams':0,'bytes':path.stat().st_size}
def render_scene(out,case,bg,lb,started):
    output=out/f'M4-05-{case}.mp4'
    fn={'B':case_b,'C':case_c}[case]
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-n','-protocol_whitelist','pipe,file','-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-threads','2','-filter_threads','1','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    t=time.monotonic()
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for f in range(N):
            if time.monotonic()-started>780:raise TimeoutError('bounded attempt deadline')
            proc.stdin.write(frame(bg,lb,fn(f),case).tobytes())
        proc.stdin.close()
        if proc.wait(timeout=40):raise RuntimeError('encoder failed')
    finally:
        if proc.poll() is None:proc.kill();proc.wait(timeout=15)
        if proc.stdin and not proc.stdin.closed:proc.stdin.close()
    result=probe(output,N)
    result['render_elapsed_seconds']=round(time.monotonic()-t,3)
    print(case,result,flush=True)
    return result
def main():
    if not __debug__:
        raise RuntimeError('optimized Python disables experimental validation')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight',action='store_true')
    parser.add_argument('--execute-once',action='store_true')
    parser.add_argument('--input-a',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    plan=validate()
    if args.preflight:
        if args.execute_once or args.input_a or args.output:
            parser.error('preflight is read-only and exclusive')
        print(json.dumps(plan,ensure_ascii=False,indent=2));return
    if not args.execute_once or args.input_a is None or args.output is None:
        parser.error('explicit one-attempt flag, exact input A and new output are required')
    a=args.input_a
    if not a.is_file() or a.is_symlink() or p1.file_sha(a)!=P2_SHA256:
        raise ValueError('input A must be exact preserved P2')
    if not Path(FONT).is_file() or not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        raise RuntimeError('missing local dependency; no installation')
    out=args.output.resolve()
    if not out.parent.is_dir() or shutil.disk_usage(out.parent).free<2*p1.MAX_FILE_BYTES:
        raise RuntimeError('invalid output parent or insufficient free disk')
    out.mkdir(exist_ok=False)
    started=time.monotonic()
    limits=p1.enforce_local_limits()
    # Block Python outbound connections; FFmpeg input is local pipe/file only.
    def offline(*args,**kwargs):raise RuntimeError('external calls forbidden')
    socket.socket.connect=offline
    socket.create_connection=offline
    (out/'attempt.json').write_text(json.dumps({'status':'STARTED','scope':'B,C one attempt each; A reused','limits':limits,'no_voice_calls':True,'plan':plan},ensure_ascii=False,indent=2))
    staged=out/'M4-05-A-P2-pilot.mp4'
    shutil.copyfile(a,staged)
    if p1.file_sha(staged)!=P2_SHA256:
        raise ValueError('staged P2 digest mismatch')
    bg=p1.greenhouse();lb=lit_bg(bg)
    results={'A':probe(out/'M4-05-A-P2-pilot.mp4',N),'B':render_scene(out,'B',bg,lb,started),'C':render_scene(out,'C',bg,lb,started)}
    (out/'concat.txt').write_text("file 'M4-05-A-P2-pilot.mp4'\nfile 'M4-05-B.mp4'\nfile 'M4-05-C.mp4'\n")
    output=out/'Biblr-MVP4-sequencia-visual-30s.mp4'
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-n','-protocol_whitelist','file,concat','-f','concat','-safe','1','-i',str(out/'concat.txt'),'-map','0:v:0','-c','copy','-movflags','+faststart',str(output)],check=True,timeout=90)
    result=probe(output,3*N)
    # Verify exact decoded A pixels retained after assembly, no new encoding of A.
    def framehash(p,n):
        s=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-map','0:v:0','-frames:v',str(n),'-f','framemd5','-'],timeout=50).decode()
        return [x.split(',')[-1].strip() for x in s.splitlines() if x and not x.startswith('#')]
    assert framehash(staged,N)==framehash(output,N)
    # Captions were rasterized only into B according to the official protocol; not ASR-aligned.
    receipt={'status':'VISUAL_ASSEMBLY_PASS','case_results':results,'sequence':result,'A_decoded_frame_hashes_preserved':True,'plan':plan,'audio':'BLOCKED - original Charon WAV for exact dialogue unavailable; no provider call','lip_sync':'NOT_RUN','artistic_acceptance':'PENDING_HUMAN_REVIEW','publication_eligible':False,'incremental_cash_brl':0,'external_calls':0,'new_renders':2,'total_elapsed_seconds':round(time.monotonic()-started,3),'limits':limits,'source_sha':'06aec32db4a6f76488ce09107635036b01b133ec'}
    (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
    print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()

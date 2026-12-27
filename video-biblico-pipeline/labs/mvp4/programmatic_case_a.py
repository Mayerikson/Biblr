"""Original, fixed 10-second MVP4 Case A CPU-only laboratory pilot.

No provider, model, audio, asset download, pipeline integration or automatic
acceptance. The caller must independently authorize exactly one attempt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import shutil
import subprocess
import time

from PIL import Image, ImageDraw
from vbp.character_motion import interpolate_transform, planar_gait_sample
from vbp.character_rigging import solve_two_segment_joint

WIDTH, HEIGHT, FPS, FRAMES = 1280, 720, 24, 240
PICK, WALK_START, WALK_END, PLACE, RELEASE = 36, 60, 180, 207, 208
ROOT_LEFT, ROOT_RIGHT = 350, 797
LEFT_POT, RIGHT_POT = (245, 454), (916, 454)
HAND_TO_POT = (18, 0)
FLOOR = 636
SCALE = 2
MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_AS_BYTES = 2 * 1024**3
WALK = dict(duration=WALK_END-WALK_START, interval=10, lane=19, lift=14)


def _keys(points):
    return [dict(frame=f, x=x, y=y, scale=1, rotation=0) for f, x, y in points]


HAND = _keys([(0, -18, 495), (15, -18, 495), (PICK, LEFT_POT[0]-HAND_TO_POT[0]-ROOT_LEFT, LEFT_POT[1]),
              (WALK_START, 74, 425), (WALK_END, 74, 425),
              (PLACE, RIGHT_POT[0]-HAND_TO_POT[0]-ROOT_RIGHT, RIGHT_POT[1]),
              (RELEASE, RIGHT_POT[0]-HAND_TO_POT[0]-ROOT_RIGHT, RIGHT_POT[1]),
              (225, 35, 505), (FRAMES-1, 35, 505)])


def scene_state(frame):
    """One prop, explicit attachment state and position on a fixed shot clock."""
    if type(frame) is not int or not 0 <= frame < FRAMES:
        raise ValueError("frame outside fixed case")
    t = max(0, min(WALK_END-WALK_START, frame-WALK_START))
    root, _, _, _ = planar_gait_sample(ROOT_LEFT, ROOT_RIGHT, t, False, **WALK)
    feet = []
    for right in (False, True):
        _, x, lift, _ = planar_gait_sample(ROOT_LEFT, ROOT_RIGHT, t, right, **WALK)
        if frame >= WALK_END:
            rest = min(1, (frame-WALK_END)/12)
            rest = rest*rest*(3-2*rest)
            x += (ROOT_RIGHT + (19 if right else -19) - x)*rest
        feet.append((x, FLOOR-lift))
    h = interpolate_transform(HAND, FRAMES, frame)
    grip = (root+h["x"], h["y"])
    if frame < PICK:
        pos, attachment = LEFT_POT, "left_shelf"
    elif frame < RELEASE:
        pos, attachment = (grip[0]+HAND_TO_POT[0], grip[1]+HAND_TO_POT[1]), "maya_hand"
    else:
        pos, attachment = RIGHT_POT, "right_table"
    shoulder = (root+7, 404)
    elbow = solve_two_segment_joint(shoulder, grip, 76, 1)
    knees = [solve_two_segment_joint((root+dx, 501), foot, 80, -1)
             for dx, foot in zip((-17,17), feet)]
    return dict(frame=frame, maya_x=root, leo_x=644, feet=feet, knees=knees,
                shoulder=shoulder, elbow=elbow, grip=grip, pot=pos,
                attachment=attachment, pot_count=1, lamp_on=False)


def validate_plan():
    previous = None
    for frame in range(FRAMES):
        s = scene_state(frame)
        if s["pot_count"] != 1 or s["leo_x"] != 644 or s["lamp_on"]:
            raise ValueError("fixed object or coactor invariant")
        if s["attachment"] == "maya_hand" and math.dist(s["pot"], (s["grip"][0]+18,s["grip"][1])) > 1e-6:
            raise ValueError("hand attachment drift")
        if previous and (s["maya_x"] < previous["maya_x"]-1e-8 or math.dist(s["pot"],previous["pot"]) > 24):
            raise ValueError("motion direction or object discontinuity")
        if any(not 0 <= val <= limit for point in (s["pot"],s["grip"],*s["feet"]) for val,limit in zip(point,(WIDTH,HEIGHT))):
            raise ValueError("position outside canvas")
        previous = s
    if scene_state(PICK)["pot"] != LEFT_POT or scene_state(PLACE)["pot"] != RIGHT_POT:
        raise ValueError("pick/place discontinuity")


class Painter:
    """Coordinates are authored at delivery scale, rasterized at 2x."""
    def __init__(self, image):
        self.d = ImageDraw.Draw(image)
    @staticmethod
    def xy(p):
        return tuple(round(c*SCALE) for c in p)
    def rect(self, box, fill, outline=None, width=1, radius=0):
        if radius:
            self.d.rounded_rectangle(self.xy(box), radius=round(radius*SCALE), fill=fill,
                                     outline=outline, width=max(1,round(width*SCALE)))
        else:
            self.d.rectangle(self.xy(box), fill=fill, outline=outline, width=max(1,round(width*SCALE)))
    def ellipse(self, box, fill, outline=None, width=1):
        self.d.ellipse(self.xy(box),fill=fill,outline=outline,width=max(1,round(width*SCALE)))
    def line(self, points, fill, width=1):
        self.d.line([self.xy(q) for q in points], fill=fill, width=max(1,round(width*SCALE)),joint="curve")
    def polygon(self, points, fill, outline=None):
        self.d.polygon([self.xy(q) for q in points],fill=fill,outline=outline)


def foliage(p,x,y,scale=1,palette=("#507e68","#729b6b","#3d6b58")):
    for i,(dx,dy,rx,ry) in enumerate([(-25,-57,22,9),(-12,-91,14,20),(22,-68,22,10),(12,-114,12,22),(-43,-33,23,10),(36,-40,22,11)]):
        a,b=x+dx*scale,y+dy*scale
        p.line([(x,y),(a,b)],"#557554",max(1,2*scale))
        p.ellipse((a-rx*scale,b-ry*scale,a+rx*scale,b+ry*scale),palette[i%len(palette)])


def greenhouse():
    im=Image.new("RGB",(WIDTH*SCALE,HEIGHT*SCALE))
    p=Painter(im)
    # Dawn glass, muted plants and architectural drawing; entirely procedural.
    for y in range(HEIGHT):
        a=min(1,y/480)
        c=tuple(round(u+(v-u)*a) for u,v in zip((221,237,219),(169,202,180))) if y<480 else           tuple(round(u+(v-u)*(y-480)/240) for u,v in zip((209,204,178),(183,174,142)))
        p.rect((0,y,WIDTH,y+1),c)
    p.ellipse((720,34,1000,314),"#f5ecc4")
    for x in range(-120,1500,160):
        p.line([(x,0),(x+140,130)],"#8ba492",4)
    for x in (55,260,465,670,875,1080,1240):
        p.line([(x,135),(x,469)],"#769789",6)
        p.line([(x+5,135),(x+5,469)],"#cce0ce",2)
    for y in (136,255,375,466):
        p.line([(0,y),(1280,y)],"#759484",5)
    p.polygon([(26,0),(1254,0),(1210,143),(70,143)],"#dde6ce")
    p.line([(0,146),(1280,146)],"#668b79",8)
    p.line([(0,475),(1280,475)],"#6c8878",8)
    for i,x in enumerate((88,166,472,540,596,728,1052,1164,1228)):
        base=463
        foliage(p,x,base,0.75+(i%3)*.10,("#769a75","#8ab084","#5d886e"))
        p.polygon([(x-27,base-20),(x+27,base-20),(x+20,base+2),(x-20,base+2)],"#9b9c78")
    # Fixed warm floor. Perspective lines converge outside the action area.
    for x in (-320,-70,180,430,680,930,1180,1430,1680):
        p.line([(640+(x-640)*.14,474),(x,719)],"#a9aa91",2)
    for y in (526,597,695):
        p.line([(0,y),(1280,y)],"#acaa96",2)
    p.polygon([(720,474),(972,474),(1268,707),(1005,707)],"#d6cda9")
    # Left shelf and right table: top plane at pot's fixed base y=482.
    for x1,x2 in ((115,293),(857,1134)):
        p.ellipse((x1-14,628,x2+24,661),"#aaa48b")
        p.rect((x1+17,486,x1+34,636),"#655c48",radius=5)
        p.rect((x2-34,486,x2-17,636),"#655c48",radius=5)
        p.rect((x1+17,583,x2-17,595),"#88775b",radius=4)
        p.polygon([(x1,482),(x2,482),(x2-10,473),(x1+10,473)],"#b9a17a")
        p.rect((x1,482,x2,498),"#806b50",radius=3)
        p.line([(x1+4,484),(x2-4,484)],"#dfc79b",2)
    # Lamp stays OFF; no light state mutation in Case A.
    p.ellipse((1053,471,1103,481),"#3a5550")
    p.line([(1078,474),(1078,412),(1044,387)],"#3d5752",7)
    p.polygon([(1021,380),(1055,380),(1068,402),(1010,402)],"#426c60")
    p.line([(1012,402),(1066,402)],"#d0b780",3)
    p.rect((1107,461,1126,474),"#d3bd86",radius=2)
    return im


def limb(p, points, color, width, highlight=None):
    p.line(points,"#303e39",width+5)
    p.line(points,color,width)
    r=width/2
    for x,y in points:
        p.ellipse((x-r,y-r,x+r,y+r),color)
    if highlight:
        p.line([(x-2,y-2) for x,y in points],highlight,max(2,width*.14))


def face(p,x,y,skin,hair,side=1):
    p.ellipse((x-34,y-39,x+34,y+36),hair)
    p.ellipse((x-28,y-27,x+32,y+36),skin)
    p.polygon([(x-32,y-26),(x-22,y-41),(x+12,y-39),(x+27,y-20),(x+16,y-21),
               (x-2,y-31),(x-24,y-12)],hair)
    p.ellipse((x+13*side-2,y-3,x+13*side+4,y+3),"#283d38")
    p.polygon([(x+22*side,y+4),(x+32*side,y+9),(x+21*side,y+12)],skin)
    p.line([(x+10*side,y+18),(x+22*side,y+17)],"#934d46",2)
    p.ellipse((x-25,y+3,x-16,y+17),"#d89f7d")


def leo(p):
    # Stationary adult in the background, blue apron, distinct skin and hair.
    x,y=644,510
    p.ellipse((x-48,y+10,x+48,y+25),"#b5b699")
    p.line([(x-24,y-66),(x-25,y+3)],"#4b5d66",19)
    p.line([(x+23,y-66),(x+27,y+3)],"#4b5d66",19)
    p.ellipse((x-37,y,x-9,y+13),"#39443e"); p.ellipse((x+14,y,x+41,y+13),"#39443e")
    p.rect((x-44,y-151,x+44,y-59),"#d7ded4",radius=20)
    p.polygon([(x-26,y-148),(x+26,y-148),(x+34,y-61),(x-34,y-61)],"#456f9d")
    p.rect((x-17,y-110,x+17,y-92),"#6396b0",radius=4)
    for sign in (-1,1):
        limb(p,[(x+sign*40,y-137),(x+sign*49,y-106),(x+sign*40,y-85)],"#b58668",13)
    p.rect((x-12,y-174,x+12,y-145),"#b58668",radius=9)
    face(p,x,y-190,"#b58668","#34443b",-1)


def draw_maya(p,s):
    x=s["maya_x"]
    p.ellipse((x-75,627,x+83,651),"#9b9c82")
    for i,(k,foot) in enumerate(zip(s["knees"],s["feet"])):
        origin=(x+(-17,17)[i],501)
        limb(p,[origin,k,foot],"#425b58" if i==0 else "#5b7772",26, "#78918a" if i else None)
        fx,fy=foot
        p.rect((fx-16,fy-6,fx+29,fy+9),"#314744",radius=7)
        p.line([(fx-13,fy+6),(fx+26,fy+6)],"#82928a",2)
    # Rear sleeve and non-gripping arm; front hand is drawn over the vessel.
    limb(p,[(x-33,404),(x-55,453),(x-40,485)],"#d6a17d",18)
    p.rect((x-48,382,x+44,506),"#dbd9c5",radius=23)
    p.polygon([(x-30,390),(x+28,390),(x+38,520),(x-34,520)],"#347b60")
    p.line([(x-20,394),(x-23,441)],"#9fc5a6",4)
    p.line([(x+20,394),(x+22,441)],"#9fc5a6",4)
    p.rect((x-21,467,x+22,490),"#4d9677",radius=5)
    p.line([(x-30,516),(x+30,516)],"#255f4c",3)
    p.rect((x-11,353,x+13,386),"#e1ad85",radius=8)
    p.ellipse((x-43,301,x-10,334),"#563934")
    face(p,x,330,"#e1ad85","#563934",1)
    limb(p,[s["shoulder"],s["elbow"],s["grip"]],"#e1ad85",21,"#f5c69d")


def draw_pot(p,pos):
    x,y=pos
    # Single terracotta vessel with stable silhouettes and original leaf shapes.
    p.ellipse((x-22,y-48,x+23,y-32),"#678b5e")
    for dx,dy,rx,ry in ((-12,-44,11,7),(8,-58,9,16),(18,-43,13,7)):
        p.line([(x,y-20),(x+dx,y+dy)],"#3c7453",2)
        p.ellipse((x+dx-rx,y+dy-ry,x+dx+rx,y+dy+ry),"#4e8d57")
    p.polygon([(x-24,y-19),(x+24,y-19),(x+17,y+28),(x-17,y+28)],"#c46f48","#804c37")
    p.rect((x-27,y-22,x+27,y-12),"#df8b58",outline="#804c37",radius=4)
    p.line([(x-15,y-7),(x-10,y+21)],"#e49566",3)
    p.line([(x+14,y+21),(x+17,y-7)],"#995135",2)


def render_frame(bg, state):
    im=bg.copy()
    p=Painter(im)
    leo(p)
    draw_maya(p,state)
    draw_pot(p,state["pot"])
    if state["attachment"]=="maya_hand":
        x,y=state["grip"]
        p.ellipse((x-7,y-8,x+9,y+9),"#e1ad85","#9e7158",1)
    return im.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)


def _limit(kind, value):
    _, hard = resource.getrlimit(kind)
    target = value if hard == resource.RLIM_INFINITY else min(hard,value)
    resource.setrlimit(kind,(target,hard))
    return target


def enforce_local_limits():
    cpus=sorted(os.sched_getaffinity(0))[:4]
    if not cpus:
        raise RuntimeError("no usable CPU")
    os.sched_setaffinity(0,cpus)
    return {"affinity_cpu_count":len(cpus),
            "per_process_address_space_bytes":_limit(resource.RLIMIT_AS,MAX_AS_BYTES),
            "per_file_bytes":_limit(resource.RLIMIT_FSIZE,MAX_FILE_BYTES),
            "wall_timeout_seconds":900}


def file_sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def render_once(output):
    validate_plan()
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RuntimeError("missing local dependency; no install")
    limits=enforce_local_limits()
    output=Path(output)
    if shutil.disk_usage(output.parent).free < 2*MAX_FILE_BYTES:
        raise RuntimeError("insufficient free disk")
    output.mkdir(exist_ok=False)
    # Sentinel makes a second attempt using the same output directory impossible.
    (output/"attempt.json").write_text(json.dumps({"case":"M4-05-A","method":"P","attempt":1,
        "audio":False,"limits":limits,"status":"STARTED"},indent=2)+"\n")
    start=time.monotonic()
    bg=greenhouse()
    path=output/"M4-05-A-pilot.mp4"
    proc=subprocess.Popen(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-n",
        "-protocol_whitelist","pipe,file","-f","rawvideo","-pix_fmt","rgb24","-s:v",f"{WIDTH}x{HEIGHT}",
        "-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-threads","2","-filter_threads","1",
        "-preset","fast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],
        stdin=subprocess.PIPE)
    try:
        for i in range(FRAMES):
            if time.monotonic()-start >= 840:
                raise TimeoutError("render exceeds internal bound")
            frame=render_frame(bg,scene_state(i))
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait(timeout=30):
            raise RuntimeError("FFmpeg encoding failed")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
    elapsed=time.monotonic()-start
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-protocol_whitelist","file,pipe",
        "-count_frames","-show_streams","-show_format","-of","json",str(path)],timeout=45))
    streams=probe["streams"]
    s=streams[0]
    valid=(len(streams)==1 and s["codec_type"]=="video" and s["codec_name"]=="h264" and
           s["width"]==WIDTH and s["height"]==HEIGHT and s["avg_frame_rate"]=="24/1" and
           int(s["nb_read_frames"])==FRAMES and abs(float(probe["format"]["duration"])-10)<=1/FPS)
    self_use=resource.getrusage(resource.RUSAGE_SELF)
    child_use=resource.getrusage(resource.RUSAGE_CHILDREN)
    report={"case":"M4-05-A","method":"P","attempt":1,"technical_status":"PASS" if valid else "FAIL",
        "artistic_status":"PENDING_HUMAN_REVIEW","publication_eligible":False,"duration_s":float(probe["format"]["duration"]),
        "width":s["width"],"height":s["height"],"fps":s["avg_frame_rate"],"decoded_frames":int(s["nb_read_frames"]),
        "streams":len(streams),"audio":False,"codec":s["codec_name"],"sha256":file_sha(path),"bytes":path.stat().st_size,
        "render_elapsed_s":round(elapsed,3),"including_probe_s":round(time.monotonic()-start,3),
        "cpu_user_s":round(self_use.ru_utime+child_use.ru_utime,3),
        "cpu_system_s":round(self_use.ru_stime+child_use.ru_stime,3),
        "peak_self_rss_kib":self_use.ru_maxrss,"peak_child_rss_kib":child_use.ru_maxrss,
        "rss_scope":"separate process peaks, not total concurrent memory",
        "limits":limits,"source":"original procedural drawing and pinned Biblr motion/rig functions",
        "external_service_calls":0,"incremental_cash_brl":0,
        "semantic_model":"plan constraints verified; visual/human review separate"}
    (output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    if not valid:
        raise RuntimeError("metadata/decode validation failed")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(render_once(args.output),indent=2))

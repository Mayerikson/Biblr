"""MVP4 Case A P2: bounded pose correction, independent of preserved P1.

One explicitly authorized Linux CPU attempt only. No provider, new asset,
audio, publication, automatic retry or production integration.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import resource
import shutil
import statistics
import subprocess
import time

from PIL import Image
from labs.mvp4 import programmatic_case_a as p1
from vbp.character_rigging import solve_two_segment_joint

LEG_LENGTH = 74
ARM_LENGTH = 74
REST_HIP_Y = 489.5
REACH = 2*LEG_LENGTH-1
HIP_SLEW = 1.8
RECOVERY_END = p1.WALK_END+12
RECOVERY_LIFT = 11


def _feet(frame, baseline):
    feet = list(baseline["feet"])
    if p1.WALK_END <= frame <= RECOVERY_END:
        u = (frame-p1.WALK_END)/(RECOVERY_END-p1.WALK_END)
        feet[0] = (feet[0][0], p1.FLOOR-RECOVERY_LIFT*math.sin(math.pi*u))
    return tuple(feet)


@lru_cache(maxsize=1)
def hip_profile():
    """Minimal slew-limited envelope above every per-frame reach lower bound.

    Screen y increases downwards; increasing hip y shortens required reach.
    The envelope never sacrifices reach to smoothing. It is a planar
    geometric constraint, not an anthropometric or perceptual certificate.
    """
    needed = []
    for frame in range(p1.FRAMES):
        s = p1.scene_state(frame)
        x = s["maya_x"]
        bounds = [REST_HIP_Y]
        for dx, foot in zip((-17, 17), _feet(frame, s)):
            horizontal = foot[0]-x-dx
            if abs(horizontal) >= REACH:
                raise ValueError("foot target outside reach envelope")
            bounds.append(foot[1]-math.sqrt(REACH**2-horizontal**2))
        needed.append(max(bounds))
    return tuple(max(y-HIP_SLEW*abs(i-j) for j, y in enumerate(needed))
                 for i in range(p1.FRAMES))


def scene_state(frame):
    s = p1.scene_state(frame)
    x = s["maya_x"]
    hip_y = hip_profile()[frame]
    feet = _feet(frame, s)
    knees = tuple(solve_two_segment_joint((x+dx, hip_y), foot, LEG_LENGTH, 1)
                  for dx, foot in zip((-17, 17), feet))
    shoulder = (x+7, 404+hip_y-501)
    elbow = solve_two_segment_joint(shoulder, s["grip"], ARM_LENGTH, -1)
    return dict(s, feet=feet, knees=knees, hip_y=hip_y, shoulder=shoulder, elbow=elbow)


def knee_flexion(origin, joint, target):
    a = (origin[0]-joint[0], origin[1]-joint[1])
    b = (target[0]-joint[0], target[1]-joint[1])
    cosine = sum(x*y for x, y in zip(a, b))/(math.hypot(*a)*math.hypot(*b))
    return 180-math.degrees(math.acos(max(-1, min(1, cosine))))


def motion_metrics():
    old = [p1.scene_state(i) for i in range(p1.FRAMES)]
    new = [scene_state(i) for i in range(p1.FRAMES)]
    walking = slice(p1.WALK_START, p1.WALK_END+1)

    def resting(s, hip):
        return statistics.mean(knee_flexion((s["maya_x"]+dx, hip), knee, foot)
                               for dx, knee, foot in zip((-17,17),s["knees"],s["feet"]))

    def elbow_count(rows):
        return sum(s["elbow"][1] < s["shoulder"][1] for s in rows[walking])

    return {
        "p1_rest_knee_degrees": round(resting(old[0], 501), 3),
        "p2_rest_knee_degrees": round(resting(new[0], new[0]["hip_y"]), 3),
        "p2_final_knee_degrees": round(resting(new[-1], new[-1]["hip_y"]), 3),
        "p1_elbow_above_shoulder_frames_walking": elbow_count(old),
        "p2_elbow_above_shoulder_frames_walking": elbow_count(new),
        "walking_frames": len(new[walking]),
        "p2_max_hip_change_px_per_frame": round(max(abs(a["hip_y"]-b["hip_y"])
                                                       for a,b in zip(new,new[1:])), 3),
        "p2_trailing_foot_recovery_lift_px": round(max(p1.FLOOR-new[i]["feet"][0][1]
                      for i in range(p1.WALK_END, RECOVERY_END+1)), 3),
        "preserved_pot_and_grip_frames": sum(a["pot"]==b["pot"] and a["grip"]==b["grip"]
                                             for a,b in zip(old,new)),
    }


def validate_plan():
    p1.validate_plan()
    previous = None
    for i in range(p1.FRAMES):
        old, s = p1.scene_state(i), scene_state(i)
        for key in ("frame","maya_x","leo_x","pot","pot_count","attachment","grip","lamp_on"):
            if s[key] != old[key]:
                raise ValueError("P1 semantic trajectory changed")
        for dx,k,f in zip((-17,17),s["knees"],s["feet"]):
            origin = (s["maya_x"]+dx,s["hip_y"])
            if any(abs(v-LEG_LENGTH)>1e-6 for v in (math.dist(origin,k),math.dist(k,f))):
                raise ValueError("articulated leg length changed")
        if any(abs(v-ARM_LENGTH)>1e-6 for v in (math.dist(s["shoulder"],s["elbow"]),
                                             math.dist(s["elbow"],s["grip"]))):
            raise ValueError("articulated arm length changed")
        if previous and abs(s["hip_y"]-previous["hip_y"])>HIP_SLEW+1e-6:
            raise ValueError("hip slew exceeded")
        previous = s
    m = motion_metrics()
    if not (m["p2_rest_knee_degrees"]<=25 and m["p2_final_knee_degrees"]<=25
            and m["p2_elbow_above_shoulder_frames_walking"]==0
            and m["p2_trailing_foot_recovery_lift_px"]>=10
            and m["preserved_pot_and_grip_frames"]==p1.FRAMES):
        raise ValueError("P2 geometric target not met")
    return m


def draw_maya(p, s):
    """The same P1 palette and character; only the articulated pose shifts."""
    x, hip = s["maya_x"], s["hip_y"]
    dy = hip-501
    p.ellipse((x-75,627,x+83,651),"#9b9c82")
    for i,(k,foot) in enumerate(zip(s["knees"],s["feet"])):
        p1.limb(p,[(x+(-17,17)[i],hip),k,foot],
                "#425b58" if i==0 else "#5b7772",26,"#78918a" if i else None)
        fx,fy=foot
        p.rect((fx-16,fy-6,fx+29,fy+9),"#314744",radius=7)
        p.line([(fx-13,fy+6),(fx+26,fy+6)],"#82928a",2)
    p1.limb(p,[(x-33,404+dy),(x-55,453+dy),(x-40,485+dy)],"#d6a17d",18)
    p.rect((x-48,382+dy,x+44,506+dy),"#dbd9c5",radius=23)
    p.polygon([(x-30,390+dy),(x+28,390+dy),(x+38,520+dy),(x-34,520+dy)],"#347b60")
    p.line([(x-20,394+dy),(x-23,441+dy)],"#9fc5a6",4)
    p.line([(x+20,394+dy),(x+22,441+dy)],"#9fc5a6",4)
    p.rect((x-21,467+dy,x+22,490+dy),"#4d9677",radius=5)
    p.line([(x-30,516+dy),(x+30,516+dy)],"#255f4c",3)
    p.rect((x-11,353+dy,x+13,386+dy),"#e1ad85",radius=8)
    p.ellipse((x-43,301+dy,x-10,334+dy),"#563934")
    p1.face(p,x,330+dy,"#e1ad85","#563934",1)
    p1.limb(p,[s["shoulder"],s["elbow"],s["grip"]],"#e1ad85",21,"#f5c69d")


def render_frame(bg, s):
    im=bg.copy()
    p=p1.Painter(im)
    p1.leo(p)
    draw_maya(p,s)
    p1.draw_pot(p,s["pot"])
    if s["attachment"]=="maya_hand":
        x,y=s["grip"]
        p.ellipse((x-7,y-8,x+9,y+9),"#e1ad85","#9e7158",1)
    return im.resize((p1.WIDTH,p1.HEIGHT),Image.Resampling.LANCZOS)


def render_once(output):
    metrics=validate_plan()
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RuntimeError("missing local dependency; no install")
    limits=p1.enforce_local_limits()
    output=Path(output)
    if shutil.disk_usage(output.parent).free < 2*p1.MAX_FILE_BYTES:
        raise RuntimeError("insufficient free disk")
    output.mkdir(exist_ok=False)
    (output/"attempt.json").write_text(json.dumps({"case":"M4-05-A","method":"P","attempt":2,
        "audio":False,"limits":limits,"status":"STARTED"},indent=2)+"\n")
    start=time.monotonic()
    bg=p1.greenhouse()
    path=output/"M4-05-A-P2-pilot.mp4"
    proc=subprocess.Popen(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-n",
        "-protocol_whitelist","pipe,file","-f","rawvideo","-pix_fmt","rgb24",
        "-s:v",f"{p1.WIDTH}x{p1.HEIGHT}","-r",str(p1.FPS),"-i","pipe:0","-an",
        "-c:v","libx264","-threads","2","-filter_threads","1","-preset","fast",
        "-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],
        stdin=subprocess.PIPE)
    try:
        for i in range(p1.FRAMES):
            if time.monotonic()-start >= 840:
                raise TimeoutError("render exceeds internal bound")
            proc.stdin.write(render_frame(bg,scene_state(i)).tobytes())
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
           s["width"]==p1.WIDTH and s["height"]==p1.HEIGHT and s["avg_frame_rate"]=="24/1" and
           int(s["nb_read_frames"])==p1.FRAMES and abs(float(probe["format"]["duration"])-10)<=1/p1.FPS)
    self_use=resource.getrusage(resource.RUSAGE_SELF)
    child_use=resource.getrusage(resource.RUSAGE_CHILDREN)
    report={"case":"M4-05-A","method":"P","attempt":2,"technical_status":"PASS" if valid else "FAIL",
        "artistic_status":"PENDING_HUMAN_REVIEW","publication_eligible":False,
        "duration_s":float(probe["format"]["duration"]),"width":s["width"],"height":s["height"],
        "fps":s["avg_frame_rate"],"decoded_frames":int(s["nb_read_frames"]),"streams":len(streams),
        "audio":False,"codec":s["codec_name"],"sha256":p1.file_sha(path),"bytes":path.stat().st_size,
        "render_elapsed_s":round(elapsed,3),"including_probe_s":round(time.monotonic()-start,3),
        "cpu_user_s":round(self_use.ru_utime+child_use.ru_utime,3),
        "cpu_system_s":round(self_use.ru_stime+child_use.ru_stime,3),
        "peak_self_rss_kib":self_use.ru_maxrss,"peak_child_rss_kib":child_use.ru_maxrss,
        "rss_scope":"separate process peaks, not total concurrent memory","limits":limits,
        "external_service_calls":0,"incremental_cash_brl":0,"plan_metrics":metrics,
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

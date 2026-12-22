from math import cos, sin, radians
from vbp.character_motion import validate_trajectory, interpolate_transform


def validate_rig(parts, frames):
    if not isinstance(parts,list) or not 1 <= len(parts) <= 32:
        raise ValueError("invalid rig size")
    seen = set()
    for part in parts:
        if not isinstance(part,dict) or set(part)!={"id","parent","keyframes"}:
            raise ValueError("invalid rig fields")
        name,parent = part["id"],part["parent"]
        if not isinstance(name,str) or not name or len(name)>64 or name in seen:
            raise ValueError("invalid joint id")
        if not seen and parent is not None:
            raise ValueError("root joint required")
        if seen and (not isinstance(parent,str) or parent not in seen):
            raise ValueError("invalid parent hierarchy")
        validate_trajectory(part["keyframes"],frames)
        seen.add(name)


def resolve_rig_pose(parts,frames,frame):
    validate_rig(parts,frames)
    poses = {}
    for part in parts:
        local = interpolate_transform(part["keyframes"],frames,frame)
        parent = part["parent"]
        if parent is None:
            poses[part["id"]] = local
            continue
        base = poses[parent]
        angle = radians(base["rotation"])
        x,y = local["x"]*base["scale"],local["y"]*base["scale"]
        poses[part["id"]] = {"x":base["x"]+x*cos(angle)+y*sin(angle),"y":base["y"]-x*sin(angle)+y*cos(angle),"scale":base["scale"]*local["scale"],"rotation":base["rotation"]+local["rotation"]}
    return poses


def compose_rig_frame(background,parts,assets,frames,frame):
    from PIL import Image
    from math import isfinite
    poses = resolve_rig_pose(parts,frames,frame)
    if not isinstance(assets,dict) or set(assets)!=set(poses):
        raise ValueError("invalid rig assets")
    if max(background.size)>4096 or background.width*background.height>4096*4096:
        raise ValueError("invalid rig canvas")
    canvas = background.convert("RGBA")
    for part in parts:
        name = part["id"]
        image,pivot = assets[name]
        if not isinstance(image,Image.Image) or max(image.size)>2048:
            raise ValueError("invalid rig image")
        if not isinstance(pivot,(tuple,list)) or len(pivot)!=2 or any(type(v) not in (int,float) or not isfinite(v) for v in pivot):
            raise ValueError("invalid pivot")
        px,py = pivot
        if not 0<=px<=image.width or not 0<=py<=image.height:
            raise ValueError("pivot outside asset")
        pose = poses[name]
        scale = pose["scale"]
        if not 0.1<=scale<=4 or max(abs(pose["x"]),abs(pose["y"]))>16384:
            raise ValueError("accumulated rig transform exceeds limits")
        angle = radians(pose["rotation"])
        a,b = cos(angle)/scale,sin(angle)/scale
        x,y = pose["x"],pose["y"]
        matrix = (a,-b,px-a*x+b*y,b,a,py-b*x-a*y)
        layer = image.convert("RGBA").transform(canvas.size,Image.Transform.AFFINE,matrix,resample=Image.Resampling.BICUBIC)
        canvas.alpha_composite(layer)
    return canvas

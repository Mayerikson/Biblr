from math import cos, sin, radians
import re
from vbp.character_motion import validate_trajectory, interpolate_transform


def validate_rig(parts, frames):
    if not isinstance(parts,list) or not 1 <= len(parts) <= 32:
        raise ValueError("invalid rig size")
    seen = set()
    normalized = set()
    for part in parts:
        if not isinstance(part,dict) or set(part)!={"id","parent","keyframes"}:
            raise ValueError("invalid rig fields")
        name,parent = part["id"],part["parent"]
        if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",name) or name.casefold() in normalized:
            raise ValueError("invalid joint id")
        if not seen and parent is not None:
            raise ValueError("root joint required")
        if seen and (not isinstance(parent,str) or parent not in seen):
            raise ValueError("invalid parent hierarchy")
        validate_trajectory(part["keyframes"],frames)
        seen.add(name)
        normalized.add(name.casefold())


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
        from math import floor,ceil
        corners = [(x+scale*((u-px)*cos(angle)+(v-py)*sin(angle)),y+scale*(-(u-px)*sin(angle)+(v-py)*cos(angle))) for u,v in ((0,0),(image.width,0),(0,image.height),(image.width,image.height))]
        margin = ceil(3*scale)+2
        left = max(0,floor(min(q[0] for q in corners))-margin)
        top = max(0,floor(min(q[1] for q in corners))-margin)
        right = min(canvas.width,ceil(max(q[0] for q in corners))+margin)
        bottom = min(canvas.height,ceil(max(q[1] for q in corners))+margin)
        if right<=left or bottom<=top:
            continue
        m0,m1,m2,m3,m4,m5 = matrix
        local_matrix = (m0,m1,m2+m0*left+m1*top,m3,m4,m5+m3*left+m4*top)
        layer = image.convert("RGBA").transform((right-left,bottom-top),Image.Transform.AFFINE,local_matrix,resample=Image.Resampling.BICUBIC)
        canvas.alpha_composite(layer,dest=(left,top))
    return canvas


def rig_layer_frames(width,height,parts,assets,frames):
    from PIL import Image
    if any(type(v) is not int or not 1<=v<=4096 for v in (width,height)):
        raise ValueError("invalid rig canvas")
    validate_rig(parts,frames)
    background = Image.new("RGBA",(width,height))
    for frame in range(frames):
        yield compose_rig_frame(background,parts,assets,frames,frame)


def encode_rig_layer(target,width,height,fps,frames,parts,assets):
    from vbp.character_motion import encode_character_layer
    validate_rig(parts,frames)
    source = rig_layer_frames(width,height,parts,assets,frames)
    encode_character_layer(target,width,height,fps,frames,[],frame_source=source)


def prepare_rig_assets(scene,episode_dir,frames):
    import hashlib,json
    from vbp.character_motion import prepare_character_assets
    spec = scene.get("character_rigging")
    if not isinstance(spec,list) or not 1<=len(spec)<=16:
        raise ValueError("invalid rig specification")
    parts,pivots = [],{}
    for item in spec:
        if not isinstance(item,dict) or set(item)!={"id","parent","keyframes","pivot"}:
            raise ValueError("invalid rig asset fields")
        parts.append({k:item[k] for k in ("id","parent","keyframes")})
    validate_rig(parts,frames)
    for item in spec:
        pivot = item["pivot"]
        if not isinstance(pivot,(list,tuple)) or len(pivot)!=2 or any(type(v) not in (int,float) or not 0<=v<=2048 for v in pivot):
            raise ValueError("invalid rig pivot")
        pivots[item["id"]] = pivot
    adapted = {"id":scene.get("id"),"character_motion":[{"id":part["id"],"keyframes":part["keyframes"]} for part in parts]}
    loaded,identity = prepare_character_assets(adapted,episode_dir,frames)
    assets = {}
    for part,(image,_) in zip(parts,loaded):
        name = part["id"]
        px,py = pivots[name]
        if not 0<=px<=image.width or not 0<=py<=image.height:
            raise ValueError("pivot outside asset")
        assets[name] = (image,(px,py))
    payload = {"version":"character-rigging-v1","assets":identity,"parts":parts,"pivots":pivots}
    digest = hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return parts,assets,digest


def validate_multi_rig(rigs,frames):
    if not isinstance(rigs,list) or not 1<=len(rigs)<=2:
        raise ValueError("invalid character rig count")
    seen=set()
    for rig in rigs:
        if not isinstance(rig,dict) or set(rig)!={"id","parts"}:
            raise ValueError("invalid character rig fields")
        name=rig["id"]
        if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",name) or name.casefold() in seen:
            raise ValueError("invalid character rig id")
        seen.add(name.casefold())
        parts=rig["parts"]
        if not isinstance(parts,list) or not 1<=len(parts)<=16:
            raise ValueError("invalid character part count")
        validate_rig(parts,frames)


def compose_multi_rig_frame(background,rigs,assets,frames,frame):
    validate_multi_rig(rigs,frames)
    if not isinstance(assets,dict) or set(assets)!={rig["id"] for rig in rigs}:
        raise ValueError("invalid multi rig assets")
    canvas=background
    for rig in rigs:
        canvas=compose_rig_frame(canvas,rig["parts"],assets[rig["id"]],frames,frame)
    return canvas


def multi_rig_layer_frames(width,height,rigs,assets,frames):
    from PIL import Image
    if any(type(v) is not int or not 1<=v<=4096 for v in (width,height)):
        raise ValueError("invalid rig canvas")
    validate_multi_rig(rigs,frames)
    background=Image.new("RGBA",(width,height))
    for frame in range(frames):
        yield compose_multi_rig_frame(background,rigs,assets,frames,frame)


def encode_multi_rig_layer(target,width,height,fps,frames,rigs,assets):
    from vbp.character_motion import encode_character_layer
    validate_multi_rig(rigs,frames)
    source=multi_rig_layer_frames(width,height,rigs,assets,frames)
    encode_character_layer(target,width,height,fps,frames,[],frame_source=source)


def prepare_multi_rig_assets(scene,episode_dir,frames):
    import hashlib,json
    from math import isfinite
    from vbp.character_motion import prepare_character_assets
    specs=expand_scene_gaits(scene.get("multi_character_rigging"), frames)
    if not isinstance(specs,list) or not 1<=len(specs)<=2:
        raise ValueError("invalid character rig count")
    rigs,flat,bindings=[],[],[]
    for spec in specs:
        if not isinstance(spec,dict) or set(spec)!={"id","parts"}:
            raise ValueError("invalid character rig fields")
        name=spec["id"]
        if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",name):
            raise ValueError("invalid character rig id")
        if not isinstance(spec["parts"],list) or not 1<=len(spec["parts"])<=16:
            raise ValueError("invalid character part count")
        parts=[]
        for part in spec["parts"]:
            if not isinstance(part,dict) or set(part)!={"id","parent","keyframes","pivot"}:
                raise ValueError("invalid rig asset fields")
            joint=part["id"]
            if not isinstance(joint,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",joint):
                raise ValueError("invalid joint id")
            pivot=part["pivot"]
            if not isinstance(pivot,(list,tuple)) or len(pivot)!=2 or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=2048 for v in pivot):
                raise ValueError("invalid pivot")
            parts.append({k:v for k,v in part.items() if k!="pivot"})
            flat.append({"id":name+"__"+joint,"keyframes":part["keyframes"]})
            bindings.append((name,joint,pivot))
        rigs.append({"id":name,"parts":parts})
    validate_multi_rig(rigs,frames)
    loaded,identity=prepare_character_assets({"id":scene.get("id"),"character_motion":flat},episode_dir,frames,max_parts=32)
    assets={rig["id"]:{} for rig in rigs}
    for (name,joint,pivot),(image,_) in zip(bindings,loaded):
        if pivot[0]>image.width or pivot[1]>image.height:
            raise ValueError("pivot outside asset")
        assets[name][joint]=(image,tuple(pivot))
    payload={"version":"multi-character-rigging-v1","assets":identity,"rigs":specs}
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return rigs,assets,digest


def solve_two_segment_joint(origin, target, length, bend=1):
    """Return the intermediate joint of a planar equal-length chain.

    Coordinates are world-space pixels; bend selects either perpendicular
    solution. Unreachable targets are rejected rather than silently clamped.
    """
    from math import hypot, sqrt, isfinite
    if any(not isinstance(p, (tuple, list)) or len(p) != 2
           or any(type(v) not in (int, float) or not isfinite(v) or abs(v)>16384 for v in p)
           for p in (origin, target)):
        raise ValueError("invalid chain coordinates")
    if type(length) not in (int, float) or not isfinite(length) or not 0 < length <= 4096:
        raise ValueError("invalid segment length")
    if type(bend) is not int or bend not in (-1, 1):
        raise ValueError("invalid bend direction")
    dx, dy = target[0]-origin[0], target[1]-origin[1]
    distance = hypot(dx, dy)
    if not 0 < distance <= 2*length:
        raise ValueError("target outside articulated reach")
    h = sqrt(max(0, length*length-distance*distance/4))
    return ((origin[0]+target[0])/2 + bend*dy/distance*h,
            (origin[1]+target[1])/2 - bend*dx/distance*h)


def expand_scene_gaits(specs, frames):
    """Adapt optional per-rig gait declarations to existing asset specifications."""
    from vbp.character_motion import compile_planar_gait
    if not isinstance(specs, list) or not 1 <= len(specs) <= 2:
        raise ValueError("invalid character rig count")
    result = []
    for rig in specs:
        if not isinstance(rig, dict) or "gait" not in rig:
            result.append(rig)
            continue
        if set(rig) != {"id", "parts", "gait"}:
            raise ValueError("invalid procedural rig fields")
        gait = rig["gait"]
        if not isinstance(gait, dict) or set(gait) != {"root", "left", "right", "motion"}:
            raise ValueError("invalid gait bindings")
        ids = [gait[k] for k in ("root", "left", "right")]
        if any(not isinstance(x, str) for x in ids) or len(set(ids)) != 3:
            raise ValueError("invalid gait joint bindings")
        keys = compile_planar_gait(gait["motion"], frames)
        parts = rig["parts"]
        if not isinstance(parts, list) or not 3 <= len(parts) <= 16:
            raise ValueError("invalid procedural rig parts")
        bindings = dict(zip(ids, ("root", "left", "right")))
        expanded, seen = [], set()
        for part in parts:
            if not isinstance(part, dict) or not isinstance(part.get("id"), str):
                raise ValueError("invalid procedural rig part")
            name = part["id"]
            if name in bindings:
                if set(part) != {"id", "parent", "pivot"}:
                    raise ValueError("procedural joint cannot specify explicit keys")
                if part["parent"] != (None if name == ids[0] else ids[0]):
                    raise ValueError("gait requires direct-child feet")
                seen.add(name)
                expanded.append(dict(part, keyframes=keys[bindings[name]]))
            else:
                expanded.append(part)
        if seen != set(ids):
            raise ValueError("missing gait joint")
        result.append({"id": rig["id"], "parts": expanded})
    return result

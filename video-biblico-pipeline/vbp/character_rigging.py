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

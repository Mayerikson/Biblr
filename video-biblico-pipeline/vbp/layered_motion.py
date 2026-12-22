"""Deterministic layered motion filters for the existing FFmpeg renderer."""


def layered_motion_filter(width: int, height: int, fps: int, frames: int, overscan: int, offsets: tuple[int, int, int], characters: bool = False) -> str:
    for value in (width, height, fps, frames, overscan):
        if type(value) is not int or value <= 0:
            raise ValueError("invalid composition dimensions")
    if width % 2 or height % 2 or fps > 120 or overscan % 2:
        raise ValueError("unsupported composition dimensions")
    if not isinstance(offsets, (tuple, list)) or len(offsets) != 3:
        raise ValueError("three layer offsets required")
    if any(type(x) is not int or abs(x) > overscan // 2 for x in offsets):
        raise ValueError("layer displacement exceeds overscan")
    t = f"min(n/{max(frames-1,1)},1)"
    ease = f"({t})*({t})*(3-2*({t}))"
    filters = []
    for i, (name, offset) in enumerate(zip(("bg", "mid", "fg"), offsets)):
        x = f"{overscan//2}+({offset})*({ease})"
        filters.append(f"[{i}:v]fps={fps},format=rgba,crop={width}:{height}:x='{x}':y=0[{name}]")
    if type(characters) is not bool:
        raise ValueError("invalid character layer flag")
    if characters:
        filters.extend(("[bg][mid]overlay=0:0:shortest=1[a]", "[a][3:v]overlay=0:0:shortest=1[b]", "[b][fg]overlay=0:0:shortest=1,format=yuv420p[v]"))
    else:
        filters.extend(("[bg][mid]overlay=0:0:shortest=1[a]", "[a][fg]overlay=0:0:shortest=1,format=yuv420p[v]"))
    return ";".join(filters)


def validate_layer_assets(paths, width, height, overscan):
    from pathlib import Path
    from PIL import Image
    import hashlib
    layered_motion_filter(width,height,25,1,overscan,(0,0,0))
    if not isinstance(paths,(tuple,list)) or len(paths)!=3:
        raise ValueError("three layer assets required")
    result = []
    for role, source in zip(("background","middle","foreground"),paths):
        path = Path(source)
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"invalid layer asset: {role}")
        if path.stat().st_size > 32*1024*1024:
            raise ValueError(f"layer too large: {role}")
        with Image.open(path) as image:
            if image.format != "PNG" or image.size != (width+overscan,height):
                raise ValueError(f"invalid layer format or dimensions: {role}")
            image.load()
            alpha = image.convert("RGBA").getchannel("A").getextrema()
            if role == "background" and alpha != (255,255):
                raise ValueError("background must be opaque")
            if role != "background" and not (alpha[0]<255 and alpha[1]>0):
                raise ValueError(f"invalid transparency: {role}")
        result.append({"role":role,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"width":width+overscan,"height":height})
    return result


def resolve_layer_assets(episode_dir, scene_id):
    from pathlib import Path
    if type(scene_id) is not int or scene_id <= 0:
        raise ValueError("invalid scene id")
    root = Path(episode_dir).resolve(strict=True)
    directory = root / "imagens" / "layers" / f"cena_{scene_id:03d}"
    paths = []
    for role in ("background","middle","foreground"):
        path = directory / f"{role}.png"
        if any(part.is_symlink() for part in (path,directory,directory.parent,directory.parent.parent)):
            raise ValueError("symbolic links not allowed")
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise ValueError("invalid episode layer path")
        paths.append(resolved)
    return paths


def layered_motion_identity(paths,width,height,fps,frames,overscan,offsets):
    import hashlib
    import json
    graph = layered_motion_filter(width,height,fps,frames,overscan,offsets)
    assets = validate_layer_assets(paths,width,height,overscan)
    payload = {"version":"layered-motion-v1","assets":assets,"filter":graph,"frames":frames,"fps":fps}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest()


def prepare_layered_scene(scene,episode_dir,staging,width,height,fps,frames):
    from pathlib import Path
    import shutil
    spec = scene.get("layered_motion")
    if not isinstance(spec,dict) or set(spec)!={"overscan","offsets"}:
        raise ValueError("invalid layered motion specification")
    overscan, offsets = spec["overscan"],spec["offsets"]
    graph = layered_motion_filter(width,height,fps,frames,overscan,offsets)
    sources = resolve_layer_assets(episode_dir,scene["id"])
    paths = []
    for i,source in enumerate(sources):
        if source.stat().st_size > 32*1024*1024:
            raise ValueError("layer too large")
        target = Path(staging) / f"visual-layer-{i}.png"
        shutil.copyfile(source,target)
        paths.append(target)
    identity = layered_motion_identity(paths,width,height,fps,frames,overscan,offsets)
    inputs = []
    for path in paths:
        inputs.extend(["-loop","1","-framerate",str(fps),"-i",str(path)])
    return inputs,graph,identity

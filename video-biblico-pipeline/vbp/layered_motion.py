"""Deterministic layered motion filters for the existing FFmpeg renderer."""


def layered_motion_filter(width: int, height: int, fps: int, frames: int, overscan: int, offsets: tuple[int, int, int]) -> str:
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

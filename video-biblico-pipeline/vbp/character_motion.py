from math import isfinite

FIELDS = ("x", "y", "scale", "rotation")


def validate_trajectory(keyframes, frames):
    if type(frames) is not int or not 2 <= frames <= 216000:
        raise ValueError("invalid frame count")
    if not isinstance(keyframes, (list, tuple)) or not 2 <= len(keyframes) <= 128:
        raise ValueError("invalid keyframe count")
    previous = -1
    for key in keyframes:
        if not isinstance(key, dict) or set(key) != {"frame", *FIELDS}:
            raise ValueError("invalid keyframe fields")
        frame = key["frame"]
        if type(frame) is not int or not previous < frame < frames:
            raise ValueError("invalid keyframe order")
        previous = frame
        for field in FIELDS:
            value = key[field]
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError("invalid transform value")
        if not 0.1 <= key["scale"] <= 4:
            raise ValueError("invalid scale")
        if abs(key["rotation"]) > 360 or max(abs(key["x"]), abs(key["y"])) > 16384:
            raise ValueError("transform exceeds limits")
    if keyframes[0]["frame"] != 0 or keyframes[-1]["frame"] != frames-1:
        raise ValueError("trajectory must cover scene")


def interpolate_transform(keyframes, frames, frame):
    validate_trajectory(keyframes, frames)
    if type(frame) is not int or not 0 <= frame < frames:
        raise ValueError("frame outside trajectory")
    for a, b in zip(keyframes, keyframes[1:]):
        if a["frame"] <= frame <= b["frame"]:
            t = (frame-a["frame"])/(b["frame"]-a["frame"])
            ease = t*t*(3-2*t)
            return {field:a[field]+(b[field]-a[field])*ease for field in FIELDS}
    raise ValueError("frame outside trajectory")


def transform_character(image, transform):
    from PIL import Image
    validate_trajectory([dict(transform,frame=0),dict(transform,frame=1)],2)
    if image.width*image.height > 4096*4096:
        raise ValueError("character asset exceeds limits")
    scale = transform["scale"]
    size = (max(1,round(image.width*scale)),max(1,round(image.height*scale)))
    if size[0]*size[1] > 4096*4096:
        raise ValueError("transformed asset exceeds limits")
    sprite = image.convert("RGBA").resize(size,Image.Resampling.BICUBIC)
    sprite = sprite.rotate(transform["rotation"],resample=Image.Resampling.BICUBIC,expand=True)
    x = round(transform["x"]-sprite.width/2)
    y = round(transform["y"]-sprite.height/2)
    return sprite,(x,y)


def compose_character_frame(background, characters, frames, frame):
    if not isinstance(characters,(list,tuple)) or not 1 <= len(characters) <= 16:
        raise ValueError("invalid character count")
    if background.width*background.height > 4096*4096:
        raise ValueError("background exceeds limits")
    canvas = background.convert("RGBA")
    for image,keyframes in characters:
        transform = interpolate_transform(keyframes,frames,frame)
        sprite,position = transform_character(image,transform)
        canvas.alpha_composite(sprite,dest=position)
    return canvas

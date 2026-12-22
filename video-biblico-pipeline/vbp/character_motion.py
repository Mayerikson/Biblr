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


def character_layer_frames(width,height,characters,frames):
    from PIL import Image
    if any(type(v) is not int or not 1 <= v <= 4096 for v in (width,height)):
        raise ValueError("invalid character canvas")
    if not isinstance(characters,(list,tuple)) or not 1 <= len(characters) <= 16:
        raise ValueError("invalid character count")
    for image,keys in characters:
        validate_trajectory(keys,frames)
    background = Image.new("RGBA",(width,height))
    for frame in range(frames):
        yield compose_character_frame(background,characters,frames,frame)


def prepare_character_assets(scene,episode_dir,frames,*,max_parts=16):
    from pathlib import Path
    from PIL import Image
    import hashlib,json,re,io
    specs = scene.get("character_motion")
    if type(max_parts) is not int or not 1<=max_parts<=32:
        raise ValueError("invalid character part limit")
    if not isinstance(specs,list) or not 1 <= len(specs) <= max_parts:
        raise ValueError("invalid character specification")
    if type(scene.get("id")) is not int or scene["id"] <= 0:
        raise ValueError("invalid scene id")
    root = Path(episode_dir).resolve(strict=True)
    directory = root / "imagens" / "characters" / f"cena_{scene[chr(105)+chr(100)]:03d}"
    characters,records,seen = [],[],set()
    total_pixels = 0
    for spec in specs:
        if not isinstance(spec,dict) or set(spec)!={"id","keyframes"}:
            raise ValueError("invalid character fields")
        name = spec["id"]
        if not isinstance(name,str) or not re.fullmatch("[a-zA-Z0-9_-]{1,64}",name) or name.casefold() in seen:
            raise ValueError("invalid or duplicate character id")
        seen.add(name.casefold())
        keys = spec["keyframes"]
        validate_trajectory(keys,frames)
        path = directory / (name+".png")
        if any(x.is_symlink() for x in (path,directory,directory.parent,directory.parent.parent)):
            raise ValueError("symbolic links not allowed")
        path = path.resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size > 16*1024*1024:
            raise ValueError("invalid character asset")
        with path.open("rb") as stream:
            data = stream.read(16*1024*1024+1)
        if len(data)>16*1024*1024:
            raise ValueError("character asset too large")
        with Image.open(io.BytesIO(data)) as source:
            if source.format != "PNG" or max(source.size)>2048:
                raise ValueError("invalid character image")
            total_pixels += source.width*source.height
            if total_pixels>32*1024*1024:
                raise ValueError("character memory limit exceeded")
            image = source.convert("RGBA")
        alpha = image.getchannel("A").getextrema()
        if alpha[0]==255 or alpha[1]==0:
            raise ValueError("invalid character transparency")
        characters.append((image,keys))
        records.append({"id":name,"sha256":hashlib.sha256(data).hexdigest(),"keyframes":keys})
    identity = hashlib.sha256(json.dumps({"version":"character-motion-v1","frames":frames,"characters":records},sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return characters,identity


def encode_character_layer(target,width,height,fps,frames,characters,*,frame_source=None):
    import subprocess,threading
    from pathlib import Path
    from shutil import disk_usage
    if type(fps) is not int or not 1 <= fps <= 120:
        raise ValueError("invalid frame rate")
    if type(frames) is not int:
        raise ValueError("invalid character frame count")
    if frames > fps*120:
        raise ValueError("character scene exceeds 120 seconds")
    if any(type(v) is not int or not 1<=v<=4096 for v in (width,height)):
        raise ValueError("invalid character canvas")
    if type(frames) is not int or not 2<=frames<=fps*120:
        raise ValueError("invalid character frame count")
    raw_bytes = width*height*4*frames
    if raw_bytes>2*1024**3:
        raise ValueError("character workload exceeds resource limit")
    target = Path(target)
    if disk_usage(target.parent).free < raw_bytes+64*1024**2:
        raise ValueError("insufficient disk space for character layer")
    args = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgba","-video_size",f"{width}x{height}","-framerate",str(fps),"-i","pipe:0","-an","-c:v","ffv1","-pix_fmt","bgra",str(target)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        expired = threading.Event()
        def terminate_on_timeout():
            expired.set()
            try:
                proc.kill()
            except OSError:
                pass
        watchdog = threading.Timer(120,terminate_on_timeout)
        watchdog.daemon = True
        watchdog.start()
        try:
            images = character_layer_frames(width,height,characters,frames) if frame_source is None else frame_source
            count = 0
            for image in images:
                if expired.is_set():
                    raise ValueError("character encoding timeout")
                if count >= frames or image.size != (width,height) or image.mode != "RGBA":
                    raise ValueError("invalid character frame")
                count += 1
                proc.stdin.write(image.tobytes())
            if count != frames:
                raise ValueError("invalid character frame count")
            proc.stdin.close()
            if proc.wait(timeout=120)!=0:
                raise ValueError("character layer encoding failed")
            if expired.is_set():
                raise ValueError("character encoding timeout")
        except BaseException as exc:
            proc.kill()
            proc.wait()
            try:
                proc.stdin.close()
            except OSError:
                pass
            target.unlink(missing_ok=True)
            if expired.is_set() or isinstance(exc,subprocess.TimeoutExpired):
                raise ValueError("character encoding timeout") from exc
            raise
        finally:
            watchdog.cancel()
            watchdog.join()


def planar_gait_sample(start, end, frame, right, *, duration=128, interval=8,
                       lane=34, lift=8):
    """Return root x, world foot x, lift and support state for a planar gait.

    Duration must contain complete alternating cycles. This is a trajectory
    generator, not a guarantee of anatomical reach for arbitrary rigs.
    """
    from math import isfinite, sin, pi
    if any(type(v) not in (int, float) or not isfinite(v) or abs(v)>16384
           for v in (start, end, lane, lift)) or lane <= 0 or lift < 0:
        raise ValueError("invalid gait geometry")
    if (type(frame) is not int or frame < 0 or type(right) is not bool
            or type(interval) is not int or not 2 <= interval <= 120
            or type(duration) is not int or not 2*interval <= duration <= 3600
            or duration % (2*interval)):
        raise ValueError("invalid gait timing")
    def root(at):
        t = min(at / duration, 1)
        return start + (end-start)*t*t*(3-2*t)
    offset = lane if right else -lane
    if frame >= duration:
        return root(frame), root(duration if right else duration-interval)+offset, 0, True
    phase = frame // interval
    a = phase*interval
    swing = (phase % 2 == 1) == right
    if swing:
        before, after = max(0, a-interval), min(duration, a+interval)
        u = (frame-a)/interval
        x = root(before)+(root(after)-root(before))*u*u*(3-2*u)
        return root(frame), x+offset, lift*sin(pi*u), False
    return root(frame), root(a)+offset, 0, True


def compile_planar_gait(spec, frames):
    """Compile a scene gait declaration to root and direct-child foot keys.

    Sample every two frames (or every frame for odd intervals), preserving
    phase boundaries and the existing trajectory interpolation contract.
    """
    fields = {"start", "end", "duration", "interval", "lane", "lift", "root_y", "foot_y"}
    if not isinstance(spec, dict) or set(spec) != fields:
        raise ValueError("invalid gait declaration")
    duration, interval = spec["duration"], spec["interval"]
    args = {k: spec[k] for k in ("duration", "interval", "lane", "lift")}
    planar_gait_sample(spec["start"], spec["end"], 0, False, **args)
    if type(frames) is not int or not duration < frames <= 216000:
        raise ValueError("gait must fit scene")
    for k in ("root_y", "foot_y"):
        if type(spec[k]) not in (int, float) or not isfinite(spec[k]) or abs(spec[k]) > 16384:
            raise ValueError("invalid gait vertical offset")
    step = 2 if interval % 2 == 0 else 1
    if duration // step + 2 > 128:
        raise ValueError("gait exceeds keyframe budget")
    times = sorted(set(range(0, duration+1, step)) | {frames-1})
    result = {"root": [], "left": [], "right": []}
    for frame in times:
        for role, right in (("left", False), ("right", True)):
            root, foot, lift, _ = planar_gait_sample(spec["start"], spec["end"], frame, right, **args)
            result[role].append(dict(frame=frame, x=foot-root, y=spec["foot_y"]-lift, scale=1, rotation=0))
        result["root"].append(dict(frame=frame, x=root, y=spec["root_y"], scale=1, rotation=0))
    for keys in result.values():
        validate_trajectory(keys, frames)
    return result

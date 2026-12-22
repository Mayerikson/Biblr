import pytest
from vbp.character_rigging import validate_rig, resolve_rig_pose


def keys(x=0,y=0,rotation=0,scale=1):
    return [dict(frame=f,x=x,y=y,rotation=rotation,scale=scale) for f in (0,10)]


def test_parent_translation():
    parts=[dict(id="root",parent=None,keyframes=keys(100,50)),dict(id="arm",parent="root",keyframes=keys(20,10))]
    pose=resolve_rig_pose(parts,11,5)
    assert pose["arm"]["x"]==120
    assert pose["arm"]["y"]==60


def test_parent_rotation():
    parts=[dict(id="root",parent=None,keyframes=keys(100,100,90)),dict(id="arm",parent="root",keyframes=keys(20,0))]
    pose=resolve_rig_pose(parts,11,5)
    assert pose["arm"]["x"]==pytest.approx(100)
    assert pose["arm"]["y"]==pytest.approx(80)
    assert pose["arm"]["rotation"]==90


def test_parent_scale():
    parts=[dict(id="root",parent=None,keyframes=keys(100,100,0,2)),dict(id="arm",parent="root",keyframes=keys(20,0,0,0.5))]
    pose=resolve_rig_pose(parts,11,5)
    assert pose["arm"]["x"]==140
    assert pose["arm"]["scale"]==1


def test_invalid_parent():
    parts=[dict(id="root",parent=None,keyframes=keys()),dict(id="arm",parent="missing",keyframes=keys())]
    with pytest.raises(ValueError):
        validate_rig(parts,11)


def test_duplicate_joint():
    parts=[dict(id="root",parent=None,keyframes=keys()),dict(id="root",parent="root",keyframes=keys())]
    with pytest.raises(ValueError):
        validate_rig(parts,11)


def test_pivot_rotation():
    from PIL import Image,ImageDraw
    from vbp.character_rigging import compose_rig_frame
    background=Image.new("RGBA",(120,120))
    sprite=Image.new("RGBA",(20,40))
    ImageDraw.Draw(sprite).rectangle((5,0,14,39),fill=(255,0,0,255))
    parts=[dict(id="root",parent=None,keyframes=keys(60,60,90))]
    result=compose_rig_frame(background,parts,{"root":(sprite,(10,0))},11,5)
    assert result.getpixel((80,60))[0]==255
    assert result.getpixel((60,80))[3]==0
    assert background.getbbox() is None


def test_accumulated_scale_limit():
    from PIL import Image
    from vbp.character_rigging import compose_rig_frame
    parts=[dict(id="root",parent=None,keyframes=keys(scale=4)),dict(id="arm",parent="root",keyframes=keys(scale=4))]
    sprite=Image.new("RGBA",(10,10),(255,0,0,255))
    with pytest.raises(ValueError,match="accumulated"):
        compose_rig_frame(Image.new("RGBA",(100,100)),parts,{"root":(sprite,(5,5)),"arm":(sprite,(5,5))},11,5)


def test_invalid_pivot():
    from PIL import Image
    from vbp.character_rigging import compose_rig_frame
    parts=[dict(id="root",parent=None,keyframes=keys())]
    with pytest.raises(ValueError,match="pivot outside"):
        compose_rig_frame(Image.new("RGBA",(100,100)),parts,{"root":(Image.new("RGBA",(10,10)),(100,0))},11,5)


@pytest.mark.parametrize("name",["../outside","a/b","a b","", "a"*65])
def test_invalid_joint_name(name):
    with pytest.raises(ValueError,match="joint id"):
        validate_rig([dict(id=name,parent=None,keyframes=keys())],11)


def test_casefold_collision():
    parts=[dict(id="Root",parent=None,keyframes=keys()),dict(id="root",parent="Root",keyframes=keys())]
    with pytest.raises(ValueError,match="joint id"):
        validate_rig(parts,11)


def test_rig_frame_stream():
    from PIL import Image
    from vbp.character_rigging import rig_layer_frames
    trajectory=keys(20,30)
    trajectory[-1]["x"]=80
    parts=[dict(id="root",parent=None,keyframes=trajectory)]
    assets={"root":(Image.new("RGBA",(10,10),(255,0,0,255)),(5,5))}
    frames=list(rig_layer_frames(100,100,parts,assets,11))
    assert len(frames)==11
    assert frames[0].getpixel((20,30))[0]==255
    assert frames[-1].getpixel((80,30))[0]==255
    assert frames[-1].getpixel((20,30))[3]==0
    assert frames[0].getpixel((0,0))[3]==0


def test_encoded_rig_layer(tmp_path):
    import subprocess,json,shutil
    from PIL import Image
    from vbp.character_rigging import encode_rig_layer
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    target=tmp_path/"rig.mkv"
    parts=[dict(id="root",parent=None,keyframes=keys(50,50)),dict(id="arm",parent="root",keyframes=keys(20,0,90))]
    assets={"root":(Image.new("RGBA",(20,20),(255,0,0,255)),(10,10)),"arm":(Image.new("RGBA",(10,20),(0,255,0,255)),(5,0))}
    encode_rig_layer(target,100,100,25,11,parts,assets)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-count_frames","-show_entries","stream=codec_name,pix_fmt,nb_read_frames","-of","json",str(target)]))["streams"][0]
    assert probe["codec_name"]=="ffv1"
    assert probe["pix_fmt"]=="bgra"
    assert int(probe["nb_read_frames"])==11
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(target),"-frames:v","1","-f","rawvideo","-pix_fmt","rgba","pipe:1"])
    frame=Image.frombytes("RGBA",(100,100),raw)
    assert frame.getpixel((50,50))==(255,0,0,255)
    assert frame.getpixel((80,50))==(0,255,0,255)
    assert frame.getpixel((0,0))[3]==0


def test_rig_asset_identity(tmp_path):
    from PIL import Image,ImageDraw
    from vbp.character_rigging import prepare_rig_assets
    directory=tmp_path/"imagens"/"characters"/"cena_001"
    directory.mkdir(parents=True)
    image=Image.new("RGBA",(20,20))
    ImageDraw.Draw(image).rectangle((3,3,16,16),fill=(255,0,0,255))
    for name in ("body","arm","hand"):
        image.save(directory/(name+".png"))
    scene={"id":1,"character_rigging":[dict(id="body",parent=None,keyframes=keys(50,50),pivot=[10,10]),dict(id="arm",parent="body",keyframes=keys(20,0),pivot=[10,5]),dict(id="hand",parent="arm",keyframes=keys(0,15),pivot=[10,5])]}
    parts,assets,first=prepare_rig_assets(scene,tmp_path,11)
    assert len(parts)==len(assets)==3
    assert prepare_rig_assets(scene,tmp_path,11)[2]==first
    scene["character_rigging"][1]["pivot"]=[10,6]
    second=prepare_rig_assets(scene,tmp_path,11)[2]
    assert second!=first
    scene["character_rigging"][2]["parent"]="body"
    third=prepare_rig_assets(scene,tmp_path,11)[2]
    assert third!=second
    scene["character_rigging"][2]["keyframes"][-1]["rotation"]=30
    fourth=prepare_rig_assets(scene,tmp_path,11)[2]
    assert fourth!=third
    image.putpixel((5,5),(0,255,0,255))
    image.save(directory/"hand.png")
    assert prepare_rig_assets(scene,tmp_path,11)[2]!=fourth
    scene["character_rigging"][1]["pivot"]=[100,5]
    with pytest.raises(ValueError,match="pivot outside"):
        prepare_rig_assets(scene,tmp_path,11)
    scene["character_rigging"][1]["pivot"]=[10,5]
    (directory/"hand.png").unlink()
    with pytest.raises((OSError,ValueError)):
        prepare_rig_assets(scene,tmp_path,11)


@pytest.mark.parametrize("x,y,rotation,scale",[(60,60,0,1),(60,60,90,1),(60,60,37,1.3),(5,5,-45,0.7),(115,115,30,2),(-200,-200,15,1),(60,60,-120,0.25)])
def test_cropped_rig_equivalence(x,y,rotation,scale):
    from PIL import Image,ImageDraw,ImageChops
    from math import cos,sin,radians
    from vbp.character_rigging import compose_rig_frame
    bg=Image.new("RGBA",(120,120))
    sprite=Image.new("RGBA",(32,48))
    ImageDraw.Draw(sprite).rectangle((2,3,29,44),fill=(220,80,40,210))
    px,py=12,8
    parts=[dict(id="root",parent=None,keyframes=keys(x,y,rotation,scale))]
    actual=compose_rig_frame(bg,parts,{"root":(sprite,(px,py))},11,0)
    a,b=cos(radians(rotation))/scale,sin(radians(rotation))/scale
    matrix=(a,-b,px-a*x+b*y,b,a,py-b*x-a*y)
    reference=bg.copy()
    reference.alpha_composite(sprite.transform(bg.size,Image.Transform.AFFINE,matrix,resample=Image.Resampling.BICUBIC))
    difference=ImageChops.difference(actual,reference)
    assert max(channel[1] for channel in difference.getextrema())<=1


def test_encoder_workload_limit(tmp_path):
    from vbp.character_motion import encode_character_layer
    target=tmp_path/"oversized.mkv"
    with pytest.raises(ValueError,match="resource limit"):
        encode_character_layer(target,1920,1080,25,300,[])
    assert not target.exists()


def test_encoder_partial_cleanup(tmp_path):
    import shutil
    from PIL import Image
    from vbp.character_motion import encode_character_layer
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg unavailable")
    target=tmp_path/"partial.mkv"
    frames=iter([Image.new("RGBA",(64,64))])
    with pytest.raises(ValueError,match="frame count"):
        encode_character_layer(target,64,64,25,10,[],frame_source=frames)
    assert not target.exists()


def test_encoder_invalid_canvas(tmp_path):
    from vbp.character_motion import encode_character_layer
    with pytest.raises(ValueError,match="canvas"):
        encode_character_layer(tmp_path/"invalid.mkv",4097,1080,25,10,[])


def test_encoder_watchdog_timeout(tmp_path,monkeypatch):
    import threading,time,shutil
    from PIL import Image
    from vbp.character_motion import encode_character_layer
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg unavailable")
    original_timer=threading.Timer
    monkeypatch.setattr(threading,"Timer",lambda interval,callback:original_timer(0.1,callback))
    def slow_frames():
        time.sleep(0.3)
        yield Image.new("RGBA",(64,64))
    target=tmp_path/"timeout.mkv"
    with pytest.raises(ValueError,match="encoding timeout"):
        encode_character_layer(target,64,64,25,10,[],frame_source=slow_frames())
    assert not target.exists()

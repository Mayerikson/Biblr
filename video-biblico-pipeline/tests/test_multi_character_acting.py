import pytest
from PIL import Image
from vbp.character_rigging import validate_multi_rig, compose_multi_rig_frame, multi_rig_layer_frames


def rig(name,x,y):
    keys=[dict(frame=f,x=x,y=y,scale=1,rotation=0) for f in (0,10)]
    return {"id":name,"parts":[{"id":"body","parent":None,"keyframes":keys}]}


def sprites():
    return {"actor_a":{"body":(Image.new("RGBA",(20,20),(255,0,0,255)),(10,10))},"actor_b":{"body":(Image.new("RGBA",(20,20),(0,255,0,255)),(10,10))}}


def test_independent_character_identities():
    validate_multi_rig([rig("actor_a",30,50),rig("actor_b",70,50)],11)


def test_two_characters_same_frame():
    result=compose_multi_rig_frame(Image.new("RGBA",(100,100)),[rig("actor_a",30,50),rig("actor_b",70,50)],sprites(),11,0)
    assert result.getpixel((30,50))==(255,0,0,255)
    assert result.getpixel((70,50))==(0,255,0,255)
    assert result.getpixel((0,0))==(0,0,0,0)


def test_character_depth_order():
    rigs=[rig("actor_a",50,50),rig("actor_b",50,50)]
    background=Image.new("RGBA",(100,100))
    assert compose_multi_rig_frame(background,rigs,sprites(),11,0).getpixel((50,50))==(0,255,0,255)
    assert compose_multi_rig_frame(background,list(reversed(rigs)),sprites(),11,0).getpixel((50,50))==(255,0,0,255)
    assert background.getpixel((50,50))==(0,0,0,0)


def test_duplicate_character_id():
    with pytest.raises(ValueError,match="rig id"):
        validate_multi_rig([rig("actor_a",30,50),rig("ACTOR_A",70,50)],11)


def test_character_count_limit():
    with pytest.raises(ValueError,match="rig count"):
        validate_multi_rig([rig(str(i),30,50) for i in range(3)],11)


def test_shared_timeline():
    rigs=[rig("actor_a",30,50),rig("actor_b",70,50)]
    rigs[0]["parts"][0]["keyframes"][-1]["x"]=50
    rigs[1]["parts"][0]["keyframes"][-1]["x"]=90
    frames=list(multi_rig_layer_frames(100,100,rigs,sprites(),11))
    assert len(frames)==11
    assert frames[0].getpixel((30,50))==(255,0,0,255)
    assert frames[-1].getpixel((50,50))==(255,0,0,255)
    assert frames[-1].getpixel((90,50))==(0,255,0,255)
    assert frames[-1].getpixel((30,50))==(0,0,0,0)


def test_multi_rig_encoder(tmp_path):
    import subprocess,json,shutil
    from vbp.character_rigging import encode_multi_rig_layer
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    target=tmp_path/"actors.mkv"
    rigs=[rig("actor_a",30,50),rig("actor_b",70,50)]
    encode_multi_rig_layer(target,100,100,25,11,rigs,sprites())
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",str(target)]))["streams"][0]
    assert info["codec_name"]=="ffv1"
    assert info["pix_fmt"]=="bgra"
    assert int(info["nb_read_frames"])==11
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(target),"-frames:v","1","-f","rawvideo","-pix_fmt","rgba","pipe:1"])
    image=Image.frombytes("RGBA",(100,100),raw)
    assert image.getpixel((30,50))==(255,0,0,255)
    assert image.getpixel((70,50))==(0,255,0,255)
    assert image.getpixel((0,0))==(0,0,0,0)


def test_multi_rig_assets(tmp_path):
    from vbp.character_rigging import prepare_multi_rig_assets
    directory=tmp_path/"imagens"/"characters"/"cena_001"
    directory.mkdir(parents=True)
    specs=[rig("actor_a",30,50),rig("actor_b",70,50)]
    for actor,color in zip(specs,[(255,0,0,255),(0,255,0,255)]):
        actor["parts"][0]["pivot"]=[10,10]
        image=Image.new("RGBA",(20,20))
        image.paste(color,(2,2,18,18))
        image.save(directory/(actor["id"]+"__body.png"))
    scene={"id":1,"multi_character_rigging":specs}
    rigs,assets,identity=prepare_multi_rig_assets(scene,tmp_path,11)
    assert len(rigs)==2
    assert assets["actor_a"]["body"][0].getpixel((10,10))==(255,0,0,255)
    assert assets["actor_b"]["body"][0].getpixel((10,10))==(0,255,0,255)
    assert prepare_multi_rig_assets(scene,tmp_path,11)[2]==identity
    specs.reverse()
    assert prepare_multi_rig_assets(scene,tmp_path,11)[2]!=identity
    specs.reverse()
    specs[0]["parts"][0]["pivot"]=[9,10]
    assert prepare_multi_rig_assets(scene,tmp_path,11)[2]!=identity
    specs[0]["parts"][0]["pivot"]=[10,10]
    image=Image.new("RGBA",(20,20))
    image.paste((0,0,255,255),(2,2,18,18))
    image.save(directory/"actor_a__body.png")
    assert prepare_multi_rig_assets(scene,tmp_path,11)[2]!=identity
    specs[0]["parts"][0]["pivot"]=[21,10]
    with pytest.raises(ValueError,match="pivot outside"):
        prepare_multi_rig_assets(scene,tmp_path,11)
    specs[0]["parts"][0]["pivot"]=[10,10]
    (directory/"actor_b__body.png").unlink()
    with pytest.raises(FileNotFoundError):
        prepare_multi_rig_assets(scene,tmp_path,11)


def test_composite_id_collision(tmp_path):
    from vbp.character_rigging import prepare_multi_rig_assets
    directory=tmp_path/"imagens"/"characters"/"cena_001"
    directory.mkdir(parents=True)
    image=Image.new("RGBA",(20,20))
    image.paste((255,0,0,255),(2,2,18,18))
    image.save(directory/"a__b__c.png")
    specs=[rig("a__b",30,50),rig("a",70,50)]
    for actor,name in zip(specs,["c","b__c"]):
        actor["parts"][0]["id"]=name
        actor["parts"][0]["pivot"]=[10,10]
    with pytest.raises(ValueError,match="duplicate character id"):
        prepare_multi_rig_assets({"id":1,"multi_character_rigging":specs},tmp_path,11)


@pytest.mark.parametrize("frames",[None,"11",11.5,True])
def test_encoder_invalid_frame_type(tmp_path,frames):
    from vbp.character_motion import encode_character_layer
    with pytest.raises(ValueError,match="invalid character frame count"):
        encode_character_layer(tmp_path/"invalid.mkv",100,100,25,frames,[])


def test_global_asset_memory_limit(tmp_path):
    from vbp.character_rigging import prepare_multi_rig_assets
    directory=tmp_path/"imagens"/"characters"/"cena_001"
    directory.mkdir(parents=True)
    image=Image.new("RGBA",(2048,2048))
    image.paste((255,0,0,255),(100,100,200,200))
    specs=[rig("actor_a",30,50),rig("actor_b",70,50)]
    for actor in specs:
        keys=actor["parts"][0]["keyframes"]
        actor["parts"]=[{"id":"part"+str(i),"parent":None if i==0 else "part0","keyframes":keys,"pivot":[10,10]} for i in range(5)]
        for part in actor["parts"]:
            image.save(directory/(actor["id"]+"__"+part["id"]+".png"))
    with pytest.raises(ValueError,match="character memory limit exceeded"):
        prepare_multi_rig_assets({"id":1,"multi_character_rigging":specs},tmp_path,11)

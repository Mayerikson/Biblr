import shutil
import wave
import pytest
from PIL import Image, ImageDraw
from vbp import media
from vbp.renderers import RenderRequest, load_renderer
from vbp.obs import StageResult


def test_layered_renderer_end_to_end(tmp_path,cfg,monkeypatch):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"].update(largura=320,altura=180,fps=25)
    cfg["narracao"].update(provedor="silencio")
    ep = tmp_path / "EP"
    directory = ep / "imagens" / "layers" / "cena_001"
    directory.mkdir(parents=True)
    (ep / "audio").mkdir()
    Image.new("RGB",(320,180),(30,50,80)).save(ep / "imagens" / "cena_001.png")
    Image.new("RGB",(384,180),(30,50,80)).save(directory / "background.png")
    for role,color,x in [("middle",(20,180,50,255),120),("foreground",(220,40,30,255),230)]:
        image = Image.new("RGBA",(384,180))
        ImageDraw.Draw(image).rectangle((x,40,x+40,140),fill=color)
        image.save(directory / f"{role}.png")
    with wave.open(str(ep / "audio" / "cena_001.wav"),"wb") as audio:
        audio.setparams((1,2,44100,0,"NONE","not compressed"))
        audio.writeframes(bytes(44100*2*2))
    board = {"cenas":[{"id":1,"texto":"Cena de teste.","plano":"medio","movimento":"static","layered_motion":{"overscan":64,"offsets":[5,15,30]}}]}
    monkeypatch.setattr(media,"make_thumbnail",lambda *args:None)
    renderer = load_renderer(cfg)
    request = RenderRequest(board,ep,cfg,"layered-test")
    assert renderer.validate(request)==[]
    result = renderer.render(request)
    assert (ep / "video.mp4").stat().st_size > 0
    assert (ep / "legendas.srt").is_file()
    assert abs(media.probe_duration(ep / "video.mp4")-2)<0.15
    assert result["audio_inputs"]["cena_001"]["arquivo"]=="cena_001.wav"
    stamp = ep / "clipes" / "cena_001.hash"
    clip = ep / "clipes" / "cena_001.mp4"
    first = stamp.read_text()
    modified = clip.stat().st_mtime_ns
    renderer.render(request)
    assert stamp.read_text()==first
    assert clip.stat().st_mtime_ns==modified
    board["cenas"][0]["layered_motion"]["offsets"]=[5,15,25]
    renderer.render(request)
    second = stamp.read_text()
    assert second!=first
    image = Image.new("RGBA",(384,180))
    ImageDraw.Draw(image).rectangle((100,30,160,150),fill=(200,200,30,255))
    image.save(directory / "foreground.png")
    renderer.render(request)
    assert stamp.read_text()!=second
    (directory / "middle.png").unlink()
    with pytest.raises(StageResult,match="invalid layered scene"):
        renderer.render(request)


def test_character_renderer_end_to_end(tmp_path,cfg,monkeypatch):
    import subprocess,json
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"].update(largura=320,altura=180,fps=25)
    cfg["narracao"].update(provedor="silencio")
    ep = tmp_path / "EP"
    layers = ep / "imagens" / "layers" / "cena_001"
    actors = ep / "imagens" / "characters" / "cena_001"
    layers.mkdir(parents=True)
    actors.mkdir(parents=True)
    (ep / "audio").mkdir()
    Image.new("RGB",(320,180),(30,50,80)).save(ep / "imagens" / "cena_001.png")
    Image.new("RGB",(384,180),(30,50,80)).save(layers / "background.png")
    for role,color,x in [("middle",(20,180,50,255),300),("foreground",(220,40,30,255),180)]:
        image = Image.new("RGBA",(384,180))
        ImageDraw.Draw(image).rectangle((x,40,x+40,140),fill=color)
        image.save(layers / (role+".png"))
    specs = []
    for name,color,x0,x1,y in [("actor_a",(250,250,30,255),40,168,90),("actor_b",(30,200,250,255),280,240,150)]:
        sprite = Image.new("RGBA",(40,40))
        ImageDraw.Draw(sprite).rectangle((5,5,34,34),fill=color)
        sprite.save(actors / (name+".png"))
        specs.append({"id":name,"keyframes":[dict(frame=0,x=x0,y=y,scale=1,rotation=0),dict(frame=49,x=x1,y=y,scale=1,rotation=0)]})
    with wave.open(str(ep / "audio" / "cena_001.wav"),"wb") as audio:
        audio.setparams((1,2,44100,0,"NONE","not compressed"))
        audio.writeframes(bytes(44100*2*2))
    scene = {"id":1,"texto":"Dois personagens em movimento.","plano":"medio","movimento":"static","layered_motion":{"overscan":64,"offsets":[0,0,0]},"character_motion":specs}
    board = {"cenas":[scene]}
    monkeypatch.setattr(media,"make_thumbnail",lambda *args:None)
    renderer = load_renderer(cfg)
    request = RenderRequest(board,ep,cfg,"character-test")
    assert renderer.validate(request)==[]
    result = renderer.render(request)
    assert result["audio_inputs"]["cena_001"]["arquivo"]=="cena_001.wav"
    final = ep / "video.mp4"
    assert abs(media.probe_duration(final)-2)<0.15
    probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(final)]))
    assert {stream["codec_type"] for stream in probe["streams"]}>={"video","audio","subtitle"}
    data = subprocess.check_output(["ffmpeg","-v","error","-i",str(final),"-map","0:v:0","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","pipe:1"],timeout=30)
    size = 320*180*3
    assert len(data)==50*size
    first = Image.frombytes("RGB",(320,180),data[:size])
    last = Image.frombytes("RGB",(320,180),data[-size:])
    r,g,b = first.getpixel((40,90))
    assert r>180 and g>180 and b<100
    r,g,b = last.getpixel((168,90))
    assert r>150 and g<100 and b<100
    r,g,b = last.getpixel((240,150))
    assert r<100 and g>140 and b>150
    stamp = ep / "clipes" / "cena_001.hash"
    clip = ep / "clipes" / "cena_001.mp4"
    identity = stamp.read_text()
    modified = clip.stat().st_mtime_ns
    renderer.render(request)
    assert clip.stat().st_mtime_ns==modified
    specs[0]["keyframes"][1]["x"]=120
    renderer.render(request)
    assert stamp.read_text()!=identity
    (actors / "actor_a.png").unlink()
    with pytest.raises(StageResult,match="invalid character scene"):
        renderer.render(request)


def test_rig_renderer_end_to_end(tmp_path,cfg,monkeypatch):
    import subprocess,json,wave,shutil
    from PIL import Image,ImageDraw
    from vbp.renderers import load_renderer,RenderRequest
    from vbp import media
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"]["largura"]=320
    cfg["video"]["altura"]=180
    cfg["video"]["fps"]=25
    cfg["narracao"]["provedor"]="silencio"
    ep=tmp_path/"rig_episode"
    layers=ep/"imagens"/"layers"/"cena_001"
    layers.mkdir(parents=True)
    actors=ep/"imagens"/"characters"/"cena_001"
    actors.mkdir(parents=True)
    (ep/"audio").mkdir()
    Image.new("RGB",(320,180),(30,50,80)).save(ep/"imagens"/"cena_001.png")
    Image.new("RGB",(384,180),(30,50,80)).save(layers/"background.png")
    for name,color,rect in [("middle",(30,180,40,255),(300,40,340,140)),("foreground",(200,30,30,255),(142,40,162,140))]:
        image=Image.new("RGBA",(384,180))
        ImageDraw.Draw(image).rectangle(rect,fill=color)
        image.save(layers/(name+".png"))
    for name,color in [("body",(250,250,30,255)),("arm",(30,200,250,255))]:
        image=Image.new("RGBA",(40,40))
        ImageDraw.Draw(image).rectangle((5,5,34,34),fill=color)
        image.save(actors/(name+".png"))
    with wave.open(str(ep/"audio"/"cena_001.wav"),"wb") as audio:
        audio.setparams((1,2,44100,0,"NONE","not compressed"))
        audio.writeframes(bytes(88200*2))
    keys=lambda x,y,a,b:[dict(frame=f,x=x,y=y,scale=1,rotation=r) for f,r in [(0,a),(49,b)]]
    rig=[dict(id="body",parent=None,pivot=[20,20],keyframes=keys(80,90,0,-90)),dict(id="arm",parent="body",pivot=[20,20],keyframes=keys(40,0,0,90))]
    scene=dict(id=1,texto="Rig test",plano="medio",movimento="static",layered_motion=dict(overscan=64,offsets=[0,0,0]),character_rigging=rig)
    board={"cenas":[scene]}
    monkeypatch.setattr(media,"make_thumbnail",lambda *a,**k:None)
    renderer=load_renderer(cfg)
    request=RenderRequest(board,ep,cfg,"rig-test")
    assert renderer.validate(request)==[]
    result=renderer.render(request)
    assert abs(result["duracao_s"]-2)<0.15
    video=ep/"video.mp4"
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(video)]))
    assert {x["codec_type"] for x in probe["streams"]}=={"video","audio","subtitle"}
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(video),"-map","0:v:0","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
    assert len(raw)==320*180*3*50
    first=Image.frombytes("RGB",(320,180),raw[:320*180*3])
    last=Image.frombytes("RGB",(320,180),raw[-320*180*3:])
    r,g,blue=first.getpixel((120,90))
    assert r>150 and g<80 and blue<80
    r,g,blue=last.getpixel((80,130))
    assert r<80 and g>150 and blue>180
    r,g,blue=first.getpixel((80,90))
    assert r>180 and g>180 and blue<80
    stamp=ep/"clipes"/"cena_001.hash"
    clip=ep/"clipes"/"cena_001.mp4"
    identity=stamp.read_text()
    modified=clip.stat().st_mtime_ns
    renderer.render(request)
    assert stamp.read_text()==identity
    assert clip.stat().st_mtime_ns==modified
    rig[1]["pivot"]=[20,15]
    renderer.render(request)
    assert stamp.read_text()!=identity


def test_multi_rig_renderer_end_to_end(tmp_path,cfg,monkeypatch):
    import subprocess,json,wave,shutil
    from PIL import Image,ImageDraw
    from vbp.renderers import load_renderer,RenderRequest
    from vbp import media
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"]["largura"]=320
    cfg["video"]["altura"]=180
    cfg["video"]["fps"]=25
    cfg["narracao"]["provedor"]="silencio"
    ep=tmp_path/"multi_rig_episode"
    layers=ep/"imagens"/"layers"/"cena_001"
    layers.mkdir(parents=True)
    actors=ep/"imagens"/"characters"/"cena_001"
    actors.mkdir(parents=True)
    (ep/"audio").mkdir()
    Image.new("RGB",(320,180),(30,50,80)).save(ep/"imagens"/"cena_001.png")
    Image.new("RGB",(384,180),(30,50,80)).save(layers/"background.png")
    for name,color,rect in [("middle",(30,180,40,255),(300,40,340,140)),("foreground",(200,30,30,255),(142,40,162,140))]:
        image=Image.new("RGBA",(384,180))
        ImageDraw.Draw(image).rectangle(rect,fill=color)
        image.save(layers/(name+".png"))
    for name,color in [("body",(250,250,30,255)),("arm",(30,200,250,255))]:
        image=Image.new("RGBA",(40,40))
        ImageDraw.Draw(image).rectangle((5,5,34,34),fill=color)
        image.save(actors/("actor_a__"+name+".png"))
        image=Image.new("RGBA",(40,40))
        ImageDraw.Draw(image).rectangle((5,5,34,34),fill=(220,30,220,255) if name=="body" else (30,240,30,255))
        image.save(actors/("actor_b__"+name+".png"))
    with wave.open(str(ep/"audio"/"cena_001.wav"),"wb") as audio:
        audio.setparams((1,2,44100,0,"NONE","not compressed"))
        audio.writeframes(bytes(88200*2))
    keys=lambda x,y,a,b:[dict(frame=f,x=x,y=y,scale=1,rotation=r) for f,r in [(0,a),(49,b)]]
    rig=[dict(id="body",parent=None,pivot=[20,20],keyframes=keys(80,90,0,-90)),dict(id="arm",parent="body",pivot=[20,20],keyframes=keys(40,0,0,90))]
    rig_b=[dict(id="body",parent=None,pivot=[20,20],keyframes=keys(240,90,0,90)),dict(id="arm",parent="body",pivot=[20,20],keyframes=keys(-40,0,0,-90))]
    scene=dict(id=1,texto="Rig test",plano="medio",movimento="static",layered_motion=dict(overscan=64,offsets=[0,0,0]),multi_character_rigging=[dict(id="actor_a",parts=rig),dict(id="actor_b",parts=rig_b)])
    board={"cenas":[scene]}
    monkeypatch.setattr(media,"make_thumbnail",lambda *a,**k:None)
    renderer=load_renderer(cfg)
    request=RenderRequest(board,ep,cfg,"rig-test")
    assert renderer.validate(request)==[]
    result=renderer.render(request)
    assert abs(result["duracao_s"]-2)<0.15
    video=ep/"video.mp4"
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(video)]))
    assert {x["codec_type"] for x in probe["streams"]}=={"video","audio","subtitle"}
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(video),"-map","0:v:0","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
    assert len(raw)==320*180*3*50
    first=Image.frombytes("RGB",(320,180),raw[:320*180*3])
    last=Image.frombytes("RGB",(320,180),raw[-320*180*3:])
    r,g,blue=first.getpixel((120,90))
    assert r>150 and g<80 and blue<80
    r,g,blue=last.getpixel((80,130))
    assert r<80 and g>150 and blue>180
    r,g,blue=first.getpixel((80,90))
    assert r>180 and g>180 and blue<80
    r,g,blue=first.getpixel((240,90))
    assert r>150 and g<100 and blue>150
    r,g,blue=last.getpixel((240,130))
    assert r<100 and g>150 and blue<100
    stamp=ep/"clipes"/"cena_001.hash"
    clip=ep/"clipes"/"cena_001.mp4"
    identity=stamp.read_text()
    modified=clip.stat().st_mtime_ns
    renderer.render(request)
    assert stamp.read_text()==identity
    assert clip.stat().st_mtime_ns==modified
    rig[1]["pivot"]=[20,15]
    renderer.render(request)
    assert stamp.read_text()!=identity

    from vbp.obs import StageResult
    scene["character_motion"]=[]
    with pytest.raises(StageResult,match="mixed character modes"):
        renderer.render(request)
    del scene["character_motion"]
    layer_spec=scene.pop("layered_motion")
    with pytest.raises(StageResult,match="requires layered scene"):
        renderer.render(request)
    scene["layered_motion"]=layer_spec
    (actors/"actor_b__body.png").unlink()
    with pytest.raises(StageResult,match="invalid character scene"):
        renderer.render(request)


def test_procedural_gait_renderer_end_to_end(tmp_path,cfg):
    import json, subprocess
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"].update(largura=320,altura=180,fps=25)
    cfg["narracao"].update(provedor="silencio")
    ep=tmp_path/"procedural_episode"
    layers=ep/"imagens"/"layers"/"cena_001"
    actors=ep/"imagens"/"characters"/"cena_001"
    layers.mkdir(parents=True)
    actors.mkdir(parents=True)
    (ep/"audio").mkdir()
    Image.new("RGB",(320,180),(30,50,80)).save(ep/"imagens"/"cena_001.png")
    Image.new("RGB",(384,180),(30,50,80)).save(layers/"background.png")
    for role in ("middle","foreground"):
        image=Image.new("RGBA",(384,180))
        ImageDraw.Draw(image).rectangle((300,40,340,140),fill=(20,180,50,255))
        image.save(layers/(role+".png"))
    for name,color in (("body","yellow"),("left","cyan"),("right","magenta")):
        image=Image.new("RGBA",(20,20))
        ImageDraw.Draw(image).rectangle((2,2,17,17),fill=color)
        image.save(actors/("actor__"+name+".png"))
    with wave.open(str(ep/"audio"/"cena_001.wav"),"wb") as audio:
        audio.setparams((1,2,44100,0,"NONE","not compressed"))
        audio.writeframes(bytes(88200*2))
    motion=dict(start=40,end=120,duration=32,interval=8,lane=12,lift=5,root_y=80,foot_y=25)
    rig=dict(id="actor",parts=[dict(id=n,parent=p,pivot=[10,10]) for n,p in
             (("body",None),("left","body"),("right","body"))],
             gait=dict(root="body",left="left",right="right",motion=motion))
    scene=dict(id=1,texto="Personagem caminha.",plano="medio",movimento="static",
               layered_motion=dict(overscan=64,offsets=[0,0,0]),multi_character_rigging=[rig])
    board=json.loads(json.dumps({"cenas":[scene]}))
    renderer=load_renderer(cfg)
    request=RenderRequest(board,ep,cfg,"procedural-test")
    assert renderer.validate(request)==[]
    result=renderer.render(request)
    assert abs(result["duracao_s"]-2)<0.15
    final=ep/"video.mp4"
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(final)],timeout=30))
    assert {s["codec_type"] for s in probe["streams"]}=={"video","audio","subtitle"}
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(final),"-map","0:v:0","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","pipe:1"],timeout=30)
    size=320*180*3
    assert len(raw)==50*size
    for frame,x in ((raw[:size],40),(raw[-size:],120)):
        r,g,b=Image.frombytes("RGB",(320,180),frame).getpixel((x,80))
        assert r>180 and g>180 and b<100
    stamp=ep/"clipes"/"cena_001.hash"
    clip=ep/"clipes"/"cena_001.mp4"
    identity=stamp.read_text()
    modified=clip.stat().st_mtime_ns
    renderer.render(request)
    assert clip.stat().st_mtime_ns==modified
    board["cenas"][0]["multi_character_rigging"][0]["gait"]["motion"]["end"]=140
    renderer.render(request)
    assert stamp.read_text()!=identity
    board["cenas"][0]["multi_character_rigging"][0]["gait"]["motion"]["duration"]=64
    with pytest.raises(StageResult,match="invalid character scene"):
        renderer.render(request)

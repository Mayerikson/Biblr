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

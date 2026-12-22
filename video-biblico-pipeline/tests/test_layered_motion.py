import pytest
from vbp.layered_motion import layered_motion_filter


def test_three_layers():
    result = layered_motion_filter(1920,1080,25,200,384,(40,120,180))
    assert result.count("crop=1920:1080") == 3
    assert result.count("overlay=0:0") == 2
    assert "n/199" in result
    assert result.endswith("format=yuv420p[v]")


def test_independent_displacements():
    result = layered_motion_filter(1920,1080,25,200,384,(-40,0,180))
    assert "192+(-40)" in result
    assert "192+(0)" in result
    assert "192+(180)" in result


def test_single_frame():
    assert "n/0" not in layered_motion_filter(640,360,25,1,128,(10,20,30))


@pytest.mark.parametrize("offsets", [(193,0,0),(-193,0,0),(1,2),(True,0,0),(1.5,0,0)])
def test_invalid_offsets(offsets):
    with pytest.raises(ValueError):
        layered_motion_filter(1920,1080,25,200,384,offsets)


@pytest.mark.parametrize("width,height,fps,frames,overscan", [(0,1080,25,200,384),(1921,1080,25,200,384),(1920,1081,25,200,384),(1920,1080,121,200,384),(1920,1080,25,0,384),(1920,1080,25,200,383)])
def test_invalid_dimensions(width,height,fps,frames,overscan):
    with pytest.raises(ValueError):
        layered_motion_filter(width,height,fps,frames,overscan,(0,0,0))


def test_real_ffmpeg_composition(tmp_path):
    import shutil
    import subprocess
    from PIL import Image
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg unavailable")
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for i, color in enumerate([(20,40,80,255),(20,100,40,100),(200,40,20,100)]):
        path = tmp_path / f"layer{i}.png"
        Image.new("RGBA", (384,180), color).save(path)
        args.extend(["-loop","1","-framerate","25","-i",str(path)])
    output = tmp_path / "test.mp4"
    graph = layered_motion_filter(320,180,25,10,64,(5,15,30))
    subprocess.run(args+["-filter_complex_threads","1","-filter_complex",graph,"-map","[v]","-frames:v","10","-an","-c:v","libx264",str(output)],check=True,timeout=60)
    assert output.stat().st_size > 0


@pytest.fixture
def layer_assets(tmp_path):
    from PIL import Image
    paths = []
    for i in range(3):
        path = tmp_path / f"asset{i}.png"
        Image.new("RGBA",(384,180),(50,80,120,255 if i==0 else 100)).save(path)
        paths.append(path)
    return paths


def test_valid_layer_assets(layer_assets):
    from vbp.layered_motion import validate_layer_assets
    rows = validate_layer_assets(layer_assets,320,180,64)
    assert len(rows)==3
    assert all(len(row["sha256"])==64 for row in rows)
    assert rows[0]["role"]=="background"


@pytest.mark.parametrize("index,size,alpha",[(0,(384,180),100),(1,(384,180),255),(2,(384,180),0),(1,(320,180),100)])
def test_invalid_layer_assets(layer_assets,index,size,alpha):
    from PIL import Image
    from vbp.layered_motion import validate_layer_assets
    Image.new("RGBA",size,(50,80,120,alpha)).save(layer_assets[index])
    with pytest.raises(ValueError):
        validate_layer_assets(layer_assets,320,180,64)


def test_missing_layer_asset(layer_assets):
    from vbp.layered_motion import validate_layer_assets
    layer_assets[1].unlink()
    with pytest.raises(ValueError):
        validate_layer_assets(layer_assets,320,180,64)


def test_layer_identity_changes(layer_assets):
    from PIL import Image
    from vbp.layered_motion import validate_layer_assets
    before = validate_layer_assets(layer_assets,320,180,64)
    Image.new("RGBA",(384,180),(200,80,120,100)).save(layer_assets[1])
    after = validate_layer_assets(layer_assets,320,180,64)
    assert before[1]["sha256"] != after[1]["sha256"]
    assert before[0]==after[0]


def test_composition_identity(layer_assets):
    from vbp.layered_motion import layered_motion_identity as identity
    args = (layer_assets,320,180,25,10,64)
    original = identity(*args,(5,15,30))
    assert original == identity(*args,(5,15,30))
    assert original != identity(*args,(5,15,25))
    assert original != identity(layer_assets,320,180,25,20,64,(5,15,30))
    assert len(original)==64


def test_resolve_episode_layers(tmp_path,layer_assets):
    import shutil
    from vbp.layered_motion import resolve_layer_assets
    directory = tmp_path / "imagens" / "layers" / "cena_001"
    directory.mkdir(parents=True)
    for source,role in zip(layer_assets,("background","middle","foreground")):
        shutil.copyfile(source,directory / f"{role}.png")
    paths = resolve_layer_assets(tmp_path,1)
    assert len(paths)==3
    assert all(path.is_relative_to(tmp_path.resolve()) for path in paths)


@pytest.mark.parametrize("scene_id",[0,-1,True,"../outside"])
def test_invalid_layer_scene_id(tmp_path,scene_id):
    from vbp.layered_motion import resolve_layer_assets
    with pytest.raises(ValueError):
        resolve_layer_assets(tmp_path,scene_id)

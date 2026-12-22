import pytest
from vbp.character_motion import validate_trajectory, interpolate_transform


@pytest.fixture
def keys():
    return [{"frame":0,"x":0,"y":20,"scale":1,"rotation":0},{"frame":100,"x":200,"y":40,"scale":2,"rotation":90}]


def test_endpoints(keys):
    for frame,key in [(0,keys[0]),(100,keys[1])]:
        assert interpolate_transform(keys,101,frame)=={k:v for k,v in key.items() if k!="frame"}


def test_midpoint(keys):
    assert interpolate_transform(keys,101,50)=={"x":100,"y":30,"scale":1.5,"rotation":45}


def test_smooth_acceleration(keys):
    assert interpolate_transform(keys,101,25)["x"]==pytest.approx(31.25)
    assert interpolate_transform(keys,101,75)["x"]==pytest.approx(168.75)


def test_multiple_segments(keys):
    keys.insert(1,{"frame":50,"x":300,"y":80,"scale":1,"rotation":-45})
    assert interpolate_transform(keys,101,50)["x"]==300
    assert interpolate_transform(keys,101,75)["x"]==250


@pytest.mark.parametrize("field,value",[("scale",0),("scale",5),("rotation",361),("x",float("nan")),("y",float("inf")),("x",True),("x",20000),("frame",0),("frame",99)])
def test_invalid_keyframes(keys,field,value):
    keys[1][field]=value
    with pytest.raises(ValueError):
        validate_trajectory(keys,101)


@pytest.mark.parametrize("frame",[-1,101,True,1.5])
def test_invalid_frame(keys,frame):
    with pytest.raises(ValueError):
        interpolate_transform(keys,101,frame)


from PIL import Image
from vbp.character_motion import transform_character, compose_character_frame


def test_character_transform_size():
    image = Image.new("RGBA",(20,40),(255,0,0,255))
    sprite,position = transform_character(image,{"x":100,"y":100,"scale":2,"rotation":90})
    assert sprite.size==(80,40)
    assert position==(60,80)


def test_character_alpha_preserved():
    image = Image.new("RGBA",(20,20),(255,0,0,128))
    sprite,_ = transform_character(image,{"x":20,"y":20,"scale":1,"rotation":0})
    assert sprite.getpixel((10,10))[3]==128


def trajectory(x0,x1,y):
    return [{"frame":0,"x":x0,"y":y,"scale":1,"rotation":0},{"frame":10,"x":x1,"y":y,"scale":1,"rotation":0}]


def test_independent_characters():
    bg = Image.new("RGB",(200,100),(0,0,0))
    red = Image.new("RGBA",(10,10),(255,0,0,255))
    green = Image.new("RGBA",(10,10),(0,255,0,255))
    characters = [(red,trajectory(20,80,30)),(green,trajectory(180,120,70))]
    first = compose_character_frame(bg,characters,11,0)
    last = compose_character_frame(bg,characters,11,10)
    assert first.getpixel((20,30))==(255,0,0,255)
    assert first.getpixel((180,70))==(0,255,0,255)
    assert last.getpixel((80,30))==(255,0,0,255)
    assert last.getpixel((120,70))==(0,255,0,255)
    assert last.getpixel((20,30))==(0,0,0,255)


def test_character_overlap_order():
    bg = Image.new("RGB",(100,100))
    red = Image.new("RGBA",(20,20),(255,0,0,255))
    green = Image.new("RGBA",(20,20),(0,255,0,255))
    result = compose_character_frame(bg,[(red,trajectory(50,50,50)),(green,trajectory(50,50,50))],11,5)
    assert result.getpixel((50,50))==(0,255,0,255)


def test_character_outside_canvas():
    bg = Image.new("RGB",(100,100))
    sprite = Image.new("RGBA",(20,20),(255,0,0,255))
    result = compose_character_frame(bg,[(sprite,trajectory(-100,-100,50))],11,5)
    assert result.tobytes()==bg.convert("RGBA").tobytes()

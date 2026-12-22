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

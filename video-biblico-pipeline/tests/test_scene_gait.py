import unittest
from vbp.character_motion import compile_planar_gait
from vbp.character_rigging import expand_scene_gaits, resolve_rig_pose


class TestSceneGait(unittest.TestCase):
    def motion(self):
        return dict(start=340,end=600,duration=128,interval=8,lane=34,lift=8,root_y=350,foot_y=105)

    def test_compile(self):
        keys = compile_planar_gait(self.motion(),192)
        self.assertEqual(keys["root"][0]["x"],340)
        self.assertEqual(keys["root"][-1]["x"],600)
        self.assertEqual(keys["root"][-1]["frame"],191)
        self.assertLessEqual(len(keys["root"]),128)

    def test_scene_binding(self):
        rig = dict(id="actor",parts=[dict(id=n,parent=p,pivot=[0,0]) for n,p in
                   (("body",None),("l","body"),("r","body"))],
                   gait=dict(root="body",left="l",right="r",motion=self.motion()))
        expanded = expand_scene_gaits([rig],192)[0]
        parts = [{k:v for k,v in p.items() if k!="pivot"} for p in expanded["parts"]]
        for i in range(192):
            pose = resolve_rig_pose(parts,192,i)
            if i<128 and i//8%2==0:
                self.assertAlmostEqual(pose["r"]["y"],455)
        self.assertNotIn("keyframes",rig["parts"][0])
        rig["parts"][1]["parent"] = "r"
        with self.assertRaises(ValueError):
            expand_scene_gaits([rig],192)

    def test_limits(self):
        for spec, frames in ((self.motion(),128),(dict(self.motion(),duration=512),600)):
            with self.assertRaises(ValueError):
                compile_planar_gait(spec,frames)


    def test_asset_preparation_and_composition(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from PIL import Image, ImageDraw
        from vbp.character_rigging import prepare_multi_rig_assets, compose_multi_rig_frame
        rig = dict(id="actor", parts=[dict(id=n,parent=p,pivot=[5,5]) for n,p in
                   (("body",None),("l","body"),("r","body"))],
                   gait=dict(root="body",left="l",right="r",motion=self.motion()))
        with TemporaryDirectory() as directory:
            assets_dir = Path(directory)/"imagens"/"characters"/"cena_001"
            assets_dir.mkdir(parents=True)
            for name in ("body","l","r"):
                sprite = Image.new("RGBA",(12,12))
                ImageDraw.Draw(sprite).rectangle((2,2,9,9),fill="red")
                sprite.save(assets_dir/("actor__"+name+".png"))
            scene = dict(id=1,multi_character_rigging=[rig])
            rigs,assets,digest = prepare_multi_rig_assets(scene,directory,192)
            explicit = dict(id=1,multi_character_rigging=expand_scene_gaits([rig],192))
            other,other_assets,other_digest = prepare_multi_rig_assets(explicit,directory,192)
            self.assertEqual(digest,other_digest)
            background = Image.new("RGBA",(720,600))
            for frame in (0,32,64,96,128,191):
                a = compose_multi_rig_frame(background,rigs,assets,192,frame)
                b = compose_multi_rig_frame(background,other,other_assets,192,frame)
                self.assertIsNotNone(a.getbbox())
                self.assertEqual(a.tobytes(),b.tobytes())

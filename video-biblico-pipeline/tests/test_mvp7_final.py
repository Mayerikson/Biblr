import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import mvp3_atlas as atlas  # noqa: E402
import mvp7_final as final  # noqa: E402

PLAN = json.loads(final.PLAN.read_text(encoding="utf-8"))
HAS_NUMPY = importlib.util.find_spec("numpy") is not None


class PlanTests(unittest.TestCase):
    def test_plan_speaks_and_shows_the_approved_script(self):
        words = lambda text: text.replace(",", "").split()  # noqa: E731
        for scene in PLAN["cenas"]:
            approved = atlas.load(final.scene_file(PLAN, scene["id"]))["texto"]
            self.assertEqual(words(" ".join(line["texto"] for line in scene["falas"])), words(approved))
            blocks = scene.get("legenda") or [[line["texto"]] for line in scene["falas"]]
            self.assertEqual(" ".join(b[0] for b in blocks), approved)

    def test_place_uses_fixed_and_relative_starts(self):
        scene = {"id": 1, "falas": [{"em": .5}, {"apos": .25}]}
        self.assertEqual(final.place(scene, [1, 2], 5), [(.5, 1.5), (1.75, 3.75)])

    def test_place_refuses_overlap_and_overflow(self):
        with self.assertRaisesRegex(ValueError, "atropela"):
            final.place({"id": 1, "falas": [{"em": 0}, {"em": .5}]}, [1, 1], 5)
        with self.assertRaisesRegex(ValueError, "termina"):
            final.place({"id": 1, "falas": [{"em": 0}]}, [5], 5)

    def test_captions_follow_speech_without_overlap(self):
        scene = {"id": 1, "falas": [{"texto": "a"}, {"texto": "b"}]}
        self.assertEqual(final.cues(scene, [(0, 1), (1.2, 2)], 2.2), [[0, 1200, "a"], [1200, 2200, "b"]])

    def test_scene_refuses_caption_different_from_script(self):
        test = json.loads(final.scene_file(PLAN, 3).read_text(encoding="utf-8"))
        data = atlas.story.load(ROOT / test["manifesto"]["arquivo"])
        scene = atlas.join(data, {**test, "legenda": [[500, 2000, "Terá morre em Harã."]]})
        self.assertEqual(scene["legenda"], [(500, 2000, "Terá morre em Harã.")])
        with self.assertRaisesRegex(ValueError, "difere do roteiro"):
            atlas.join(data, {**test, "legenda": [[0, 2000, "Outro texto."]]})

    def test_srt_uses_the_clock_of_the_whole_video(self):
        text = final.srt({"cenas": [{"inicio_s": 0, "legenda": [[100, 900, "um"]]}, {"inicio_s": 2, "legenda": [[0, 500, "dois"]]}]})
        self.assertIn("2\n00:00:02,000 --> 00:00:02,500\ndois", text)


@unittest.skipUnless(HAS_NUMPY, "numpy só é necessário para gerar som")
class ScoreTests(unittest.TestCase):
    PARTS = [{"inicio": 0, "fim": 2, "clima": "marcha"}, {"inicio": 2, "fim": 4, "clima": "altar", "pedras": [.5]}]

    def test_same_input_gives_the_same_sound(self):
        import numpy as np
        from vbp import score
        a, b = score.compose(self.PARTS, 4), score.compose(self.PARTS, 4)
        self.assertEqual(a["musica"].shape, (4 * score.RATE, 2))
        self.assertTrue(np.array_equal(a["musica"], b["musica"]))
        self.assertTrue(np.isfinite(a["musica"]).all() and np.isfinite(a["ambiente"]).all())
        self.assertLess(abs(a["musica"][-1]).max(), 1e-3)

    def test_rejects_unknown_mood_and_bad_order(self):
        from vbp import score
        for parts in ([], [{"inicio": 0, "fim": 1, "clima": "pagode"}], self.PARTS[::-1], [{"inicio": 0, "fim": 9, "clima": "luto"}]):
            with self.assertRaises(ValueError):
                score.compose(parts, 4)

    def test_music_drops_under_the_voice(self):
        import numpy as np
        from vbp import score
        n = score.RATE * 4
        voice = np.zeros(n)
        voice[n // 2:] = .2 * np.sin(np.arange(n // 2) * .05)
        music = np.full((n, 2), .1)
        out = score.mix(voice, music, np.zeros((n, 2))) - voice[:, None]
        self.assertGreater(out[n // 8, 0], 2 * out[n * 3 // 4, 0])
        with self.assertRaises(ValueError):
            score.mix(voice, music[:-1], music)


if __name__ == "__main__":
    unittest.main()

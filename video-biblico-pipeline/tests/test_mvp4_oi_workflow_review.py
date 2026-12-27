import hashlib
import json
import unittest

from labs.mvp4.oi.workflow_review import (
    MAX_BYTES, WorkflowReviewError, review_wan_candidate,
)


def candidate():
    """Synthetic prompts and seed; this is metadata, not a render fixture."""
    def node(kind, **inputs):
        return {"class_type": kind, "inputs": inputs}

    return {
        "21": node("UNETLoader", unet_name="wan2.2_ti2v_5B_fp16.safetensors", weight_dtype="default"),
        "22": node("CLIPLoader", clip_name="umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                   type="wan", device="default"),
        "23": node("VAELoader", vae_name="wan2.2_vae.safetensors"),
        "24": node("CLIPTextEncode", clip=["22", 0], text="Synthetic positive text"),
        "25": node("CLIPTextEncode", clip=["22", 0], text="Synthetic negative text"),
        "26": node("Wan22ImageToVideoLatent", width=832, height=480, length=17, batch_size=1,
                   vae=["23", 0]),
        "27": node("ModelSamplingSD3", model=["21", 0], shift=8),
        "28": node("KSampler", model=["27", 0], positive=["24", 0], negative=["25", 0],
                   latent_image=["26", 0], seed=123, steps=20, cfg=5, sampler_name="uni_pc",
                   scheduler="simple", denoise=1),
        "29": node("VAEDecode", samples=["28", 0], vae=["23", 0]),
        "30": node("CreateVideo", images=["29", 0], fps=24),
        "31": node("SaveVideo", video=["30", 0], filename_prefix="biblr/wan_benchmark_001",
                   format="auto", codec="auto"),
    }


def encode(graph):
    return json.dumps(graph).encode("utf-8")


class WorkflowReviewTests(unittest.TestCase):
    def test_structure_digest_and_no_authority(self):
        raw = encode(candidate())
        result = review_wan_candidate(raw)
        self.assertEqual(result["graph_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["node_count"], 11)
        self.assertEqual(result["link_count"], 12)
        self.assertEqual(result["structural_status"], "MATCH")
        self.assertFalse(result["execution_eligible"])
        for key in ("runtime_schema_status", "model_availability_status", "rights_status"):
            self.assertEqual(result[key], "NOT_ASSESSED")
        self.assertNotIn("Synthetic", str(result))

    def test_reordered_nodes_same_structure_different_digest(self):
        graph = candidate()
        first = review_wan_candidate(encode(graph))
        second = review_wan_candidate(encode(dict(reversed(list(graph.items())))))
        self.assertNotEqual(first["graph_sha256"], second["graph_sha256"])
        self.assertEqual(first["node_count"], second["node_count"])

    def test_invalid_json_bound_and_duplicate_fields(self):
        for raw in (b"", b" " * (MAX_BYTES + 1), b"\xff", b"{", b"[" * 2000,
                    b'{"x":1,"x":2}', b'{"x":{"y":1,"y":2}}', b'{"x":NaN}',
                    b'{"x":Infinity}'):
            with self.subTest(raw=raw[:20]), self.assertRaises(WorkflowReviewError):
                review_wan_candidate(raw)

    def test_duplicate_node_exact_graph(self):
        raw = encode(candidate())
        raw = raw.replace(b'{"21":', b'{"21":{},"21":', 1)
        with self.assertRaises(WorkflowReviewError):
            review_wan_candidate(raw)

    def test_ui_unknown_class_and_extra_metadata(self):
        with self.assertRaises(WorkflowReviewError):
            review_wan_candidate(encode({"nodes": [], "links": []}))
        for change in ({"class_type": "Unreviewed"}, {"_meta": {}}, {"inputs": []}):
            graph = candidate()
            graph["21"].update(change)
            with self.subTest(change=change), self.assertRaises(WorkflowReviewError):
                review_wan_candidate(encode(graph))

    def test_id_and_count(self):
        graph = candidate()
        del graph["21"]
        with self.assertRaises(WorkflowReviewError):
            review_wan_candidate(encode(graph))
        graph = candidate()
        graph["00021"] = graph.pop("21")
        with self.assertRaises(WorkflowReviewError):
            review_wan_candidate(encode(graph))

    def test_wrong_links(self):
        for link in (["999", 0], ["21", 0], ["27", 1], ["27", False],
                     [27, 0], ["28", 0], ["27"], "27"):
            graph = candidate()
            graph["28"]["inputs"]["model"] = link
            with self.subTest(link=link), self.assertRaises(WorkflowReviewError):
                review_wan_candidate(encode(graph))

    def test_duplicate_encoder_link(self):
        graph = candidate()
        graph["28"]["inputs"]["negative"] = ["24", 0]
        with self.assertRaises(WorkflowReviewError):
            review_wan_candidate(encode(graph))

    def test_no_unreviewed_parameters(self):
        for node_id, field, value in (
            ("21", "unet_name", "../model.safetensors"),
            ("23", "vae_name", "https://example.com/weights"),
            ("26", "length", 65), ("26", "batch_size", True),
            ("28", "steps", 21), ("28", "denoise", 1.0),
            ("31", "filename_prefix", "../output"), ("31", "extra", "unexpected"),
        ):
            graph = candidate()
            graph[node_id]["inputs"][field] = value
            with self.subTest(field=field), self.assertRaises(WorkflowReviewError):
                review_wan_candidate(encode(graph))

    def test_missing_port(self):
        graph = candidate()
        del graph["28"]["inputs"]["negative"]
        with self.assertRaises(WorkflowReviewError):
            review_wan_candidate(encode(graph))

    def test_invalid_prompts_or_seeds(self):
        for field, node_id, values in (
            ("text", "24", ["", "  ", None, "x" * 4097, "\x00", "\ud800"]),
            ("seed", "28", [-1, 2**64, True, 1.0, "123"]),
        ):
            for value in values:
                graph = candidate()
                graph[node_id]["inputs"][field] = value
                with self.subTest(field=field), self.assertRaises(WorkflowReviewError):
                    review_wan_candidate(encode(graph))

    def test_rejection_does_not_echo_sensitive_values(self):
        graph = candidate()
        graph["21"]["inputs"]["unet_name"] = "DO_NOT_ECHO"
        with self.assertRaises(WorkflowReviewError) as caught:
            review_wan_candidate(encode(graph))
        self.assertNotIn("DO_NOT_ECHO", str(caught.exception))


if __name__ == "__main__":
    unittest.main()

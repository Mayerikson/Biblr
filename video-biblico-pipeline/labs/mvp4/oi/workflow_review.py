"""Offline review of the pinned OI Wan API graph; never a runner or UI converter.

Reference: OI e833ecc/modeljutsu-lab/runner.py and wan-workflow-candidate.json.
The profile below describes that historical candidate, not a ComfyUI API
specification or a grant to submit it. No files, model weights, or server accessed.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import re

PROFILE = "oi-wan-candidate-v1"
MAX_BYTES = 64 * 1024
_NODE_ID = re.compile(r"[1-9][0-9]{0,5}")

# A deliberately closed profile; additional classes/ports require a new review.
# The loader names and output prefix are only historical metadata strings.
_CONSTANTS = {
    "UNETLoader": {"unet_name": "wan2.2_ti2v_5B_fp16.safetensors", "weight_dtype": "default"},
    "CLIPLoader": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                   "type": "wan", "device": "default"},
    "VAELoader": {"vae_name": "wan2.2_vae.safetensors"},
    "CLIPTextEncode": {},
    "Wan22ImageToVideoLatent": {"width": 832, "height": 480, "length": 17, "batch_size": 1},
    "ModelSamplingSD3": {"shift": 8},
    "KSampler": {"steps": 20, "cfg": 5, "sampler_name": "uni_pc",
                 "scheduler": "simple", "denoise": 1},
    "VAEDecode": {},
    "CreateVideo": {"fps": 24},
    "SaveVideo": {"filename_prefix": "biblr/wan_benchmark_001",
                  "format": "auto", "codec": "auto"},
}
_LINKS = {
    "CLIPTextEncode": {"clip": "CLIPLoader"},
    "Wan22ImageToVideoLatent": {"vae": "VAELoader"},
    "ModelSamplingSD3": {"model": "UNETLoader"},
    "KSampler": {"model": "ModelSamplingSD3", "positive": "CLIPTextEncode",
                 "negative": "CLIPTextEncode", "latent_image": "Wan22ImageToVideoLatent"},
    "VAEDecode": {"samples": "KSampler", "vae": "VAELoader"},
    "CreateVideo": {"images": "VAEDecode"},
    "SaveVideo": {"video": "CreateVideo"},
}
_VARIABLES = {"CLIPTextEncode": {"text"}, "KSampler": {"seed"}}
_COUNTS = {kind: 2 if kind == "CLIPTextEncode" else 1 for kind in _CONSTANTS}


class WorkflowReviewError(ValueError):
    """Input is outside the reviewed profile; error messages omit graph data."""


def _unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise WorkflowReviewError("Duplicate JSON field")
        obj[key] = value
    return obj


def _reject_constant(_value):
    raise WorkflowReviewError("Nonfinite JSON constant")


def _same_constant(value, expected):
    # Exact JSON types are deliberate; False must not equal 0.
    return type(value) is type(expected) and value == expected


def _valid_text(value):
    if type(value) is not str or not value.strip() or len(value) > 4096:
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return all(ord(char) >= 32 or char in "\n\t" for char in value)


def review_wan_candidate(raw: bytes) -> dict:
    """Validate bytes against the single historical API profile.

    Success means only a structural match. It never confirms model availability,
    license, real server schema, resources, artistic quality or execution rights.
    The returned digest binds the exact input bytes; no prompt or graph is echoed.
    """
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise WorkflowReviewError("Expected bounded JSON bytes")
    try:
        graph = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields,
                           parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, WorkflowReviewError):
            raise
        raise WorkflowReviewError("Invalid or excessively nested JSON") from None

    if type(graph) is not dict or len(graph) != sum(_COUNTS.values()):
        raise WorkflowReviewError("Expected the reviewed API graph, not UI format")

    kinds = {}
    for node_id, node in graph.items():
        if _NODE_ID.fullmatch(node_id) is None:
            raise WorkflowReviewError("Invalid node identifier")
        if type(node) is not dict or set(node) != {"class_type", "inputs"}:
            raise WorkflowReviewError("Invalid node shape")
        kind = node["class_type"]
        if type(kind) is not str or kind not in _CONSTANTS:
            raise WorkflowReviewError("Unreviewed node class")
        if type(node["inputs"]) is not dict:
            raise WorkflowReviewError("Invalid input shape")
        kinds[node_id] = kind
    if Counter(kinds.values()) != _COUNTS:
        raise WorkflowReviewError("Unexpected node multiplicity")

    dependencies = {}
    for node_id, kind in kinds.items():
        inputs = graph[node_id]["inputs"]
        constants = _CONSTANTS[kind]
        links = _LINKS.get(kind, {})
        variables = _VARIABLES.get(kind, set())
        if set(inputs) != set(constants) | set(links) | variables:
            raise WorkflowReviewError("Unexpected or missing input port")
        for port, expected in constants.items():
            if not _same_constant(inputs[port], expected):
                raise WorkflowReviewError("Parameter outside the reviewed profile")
        if kind == "CLIPTextEncode" and not _valid_text(inputs["text"]):
            raise WorkflowReviewError("Invalid prompt metadata")
        if kind == "KSampler" and (type(inputs["seed"]) is not int
                                  or not 0 <= inputs["seed"] < 2**64):
            raise WorkflowReviewError("Invalid seed metadata")

        parents = set()
        for port, source_kind in links.items():
            link = inputs[port]
            if (type(link) is not list or len(link) != 2 or type(link[0]) is not str
                    or type(link[1]) is not int or link[1] != 0
                    or kinds.get(link[0]) != source_kind):
                raise WorkflowReviewError("Invalid or incompatible link")
            parents.add(link[0])
        if kind == "KSampler" and inputs["positive"] == inputs["negative"]:
            raise WorkflowReviewError("Positive and negative encoders must be distinct")
        dependencies[node_id] = parents

    # Each node must contribute to the single sink. The closed class-to-class
    # link profile is acyclic; still reject a cycle explicitly if it ever changes.
    visiting, visited = set(), set()

    def visit(node_id):
        if node_id in visiting:
            raise WorkflowReviewError("Graph contains a cycle")
        if node_id in visited:
            return
        visiting.add(node_id)
        for parent in dependencies[node_id]:
            visit(parent)
        visiting.remove(node_id)
        visited.add(node_id)

    visit(next(node_id for node_id, kind in kinds.items() if kind == "SaveVideo"))
    if visited != set(graph):
        raise WorkflowReviewError("Graph contains unused nodes")

    return {
        "profile": PROFILE,
        "graph_sha256": hashlib.sha256(raw).hexdigest(),
        "node_count": len(graph),
        "link_count": sum(len(_LINKS.get(kind, {})) for kind in kinds.values()),
        "structural_status": "MATCH",
        "runtime_schema_status": "NOT_ASSESSED",
        "model_availability_status": "NOT_ASSESSED",
        "rights_status": "NOT_ASSESSED",
        "execution_eligible": False,
    }

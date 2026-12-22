"""Experimental capability adapter; not registered or production executable."""
from .base import RENDERER_API_VERSION, estimate_frame_workload
from ..obs import StageResult


class BlenderExperimentalRenderer:
    plugin_id = "blender-experimental"
    api_version = RENDERER_API_VERSION
    version = "a2-preview-1"

    def validate(self, request):
        # The fixed synthetic probe cannot consume an arbitrary storyboard.
        return ["storyboard_render_not_qualified", "artistic_review_pending"]

    def estimate(self, request):
        # Scope strictly limited to the recovered 48-frame synthetic benchmark.
        result = estimate_frame_workload(2, 24, 43.24 / 48)
        return {**result, "width": 320, "height": 180,
                "evidence_run_id": 51146075605,
                "scope": "fixed_synthetic_camera_preview_only",
                "applies_to_request": False,
                "production_approved": False,
                "cost": "not_audited"}

    def render(self, request):
        raise StageResult("BLOCKED", "Blender experimental: storyboard production not qualified")

    def probe(self, output_path):
        from ..media import probe_video
        return probe_video(output_path)

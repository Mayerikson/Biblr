# A2 provider evidence — 2026-12-22
Public documentary screening only; no account access, provider calls, downloads or spending. All real qualifications NOT_RUN.
- FFmpeg/native: existing baseline #222; reuse existing renderer. Artistic review pending.
- Google Cloud Veo: published nonzero tariffs https://cloud.google.com/model-garden/pricing ; block external dispatch absent verified zero incremental cost. Developer API lifecycle needs separate official verification; forum indication https://discuss.ai.google.dev/t/veo-models-missing-from-listmodels-and-return-404-on-paid-tier-1-prepaid-project/208594 is not sufficient.
- Kling: API tariffs https://kling.ai/document-api/pricing/base/video ; basic plan commercial restriction reported by vendor https://kling.ai/blog/kling-video-3-0-credit-cost-guide?tab=product-features . Existing subscription/account entitlement unknown; block.
- Wan 2.2: local candidate, ComfyUI vendor tutorial https://www.youtube.com/watch?v=S45XQXFOutM describes Apache-2.0 and offloading. Exact weights license, hardware and elapsed time pending primary verification.
- LTX: local candidate; exact version/license and hardware pending. No adoption.
- Blender, HyperFrames, Remotion: prior catalog candidates, no installation or new qualification.
Next: verify primary model/license sources and owner hardware/account entitlement without secrets. Prefer native baseline, then one justified alternative. No paid fallback; no claim of zero quota or artistic superiority.

## Primary Wan evidence
https://github.com/Wan-Video/Wan2.2 — upstream declares Apache-2.0 for models; TI2V-5B supports text/image-to-video, 720p/24fps, reference single GPU command requires 24GB VRAM. ComfyUI reports 8GB with auto-offloading https://www.youtube.com/watch?v=S45XQXFOutM ; not equivalent performance or verified owner hardware. Candidate only, no download. Record exact weights/version and license before execution; measure runtime and electricity separately.

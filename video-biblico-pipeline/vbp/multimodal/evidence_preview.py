"""Advisory evidence lookup; never changes routing policy or authorizes dispatch."""
from .evidence_catalog import load_evidence
from .router import decide_route

def preview_with_evidence(request, registry, root, digests, *, dataset_version,
                          **route_options):
    if not isinstance(dataset_version, str) or not dataset_version.strip():
        raise ValueError("dataset version required")
    if not isinstance(digests, (list, tuple)) or len(digests) > 100:
        raise ValueError("bounded evidence digest list required")
    decision = decide_route(request, registry, **route_options)
    matches = []
    if request.capability == "video_production":
        for digest in sorted(set(digests)):
            sample = load_evidence(root, digest)["sample"]
            identity = sample["identity"]
            if (identity["provider"], identity["model"], identity["technique"],
                identity["dataset_version"]) != (decision.provider_id, decision.model_id,
                                                  request.operation, dataset_version):
                continue
            matches.append({"digest": digest, "case_id": identity["case_id"],
                            "status": sample["status"],
                            "version_status": "NOT_VERIFIED",
                            "freshness_status": "NOT_VERIFIED"})
    return {"decision": decision, "evidence": matches,
            "evidence_status": "ADVISORY_ONLY" if matches else "INSUFFICIENT_DATA",
            "quality_override": False, "dispatch_authorized": False}

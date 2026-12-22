# A1.3 — Conditional asset preparation
Status: PARTIAL. WIP=1; incremental external cost R$0.
## Reuse audit
- #219 layered_motion.prepare_layered_scene; #220 character_motion.prepare_character_assets; #221–222 character_rigging.prepare_rig_assets and prepare_multi_rig_assets.
- #227–228 identity, references and asset registry; no visual approval implied.
- renderers/base.py API 1 validate/estimate/render/probe and renderers/registry.py allowlist remain authoritative. Technique labels in asset_preparation.py are planning labels, not renderer IDs or provider authorization.
- media.py delegates existing character loading through the adapter, preserving native return contracts. CI #2686 passed at 41d21d6.
- Pillow supplied-mask helper preserves alpha; not automatic segmentation and not yet integrated into production. CI #2689 pending at inspection.
## Remaining gaps
Automatic segmentation, depth estimation and hidden-region reconstruction: NOT_RUN. Prior AVP #41–42 and Biblr #197–198 references are candidates, not installed tools. Compare supplied masks/manual fallback first; qualify GrabCut or neural models only when a selected technique requires them. No downloads or external calls. Preserve source provenance and register derivatives before production use. Do not claim artistic or publication approval. A2 must qualify actual visual results and provider quotas.

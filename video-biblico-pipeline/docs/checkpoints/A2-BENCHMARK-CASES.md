# A2 comparative benchmark — v1
Status: planned, NOT_RUN. External incremental budget BRL 0.
Baseline: #222 integrated motion pilot; #230 route preview; #231 quality review.
## Cases
All cases target 8 seconds, 16:9, 24 fps delivery; retain native output metadata and record normalization separately. Original assets only. No audio requirement in A2 (A4).
| ID | Brief | Specific acceptance |
|---|---|---|
| light-camera | Slow camera move through an original room, warm window light, cool shadow, stationary geometric objects | coherent shadows, stable geometry, motivated camera |
| single-character | Original explorer walks three steps and turns toward a window | stable identity and wardrobe, natural motion |
| interaction | Explorer hands a blue cube to original robot, both remain visible | no identity swaps, coherent contact and object continuity |
| informative-motion | Three bars rise to values 20, 40, 60 with exact labels | accurate values and readable labels, smooth timing |
## Comparison
FFmpeg/native baseline first. Blender, HyperFrames, Remotion, Wan/LTX, Veo/Kling are candidates, not approved. Compare only applicable techniques; N/A is not FAIL. Use identical brief and permitted inputs; record technique-specific inputs and hashes. No mandatory image generation for text-to-video or programmatic techniques.
Record exact model/version, prompt hash, case ID, dataset version, media hash, native/delivery duration and resolution, elapsed time, hardware, attempts, actual total cost including failed attempts, usable seconds, seven quality criteria from audiovisual_quality.py. Unknown cost stays unknown. Separate technical probe and human artistic review. No ranking without comparable evidence.
## Gates
Before external execution verify official price and commercial terms, account quota/access, privacy, bounded retries and existing authorization. No paid fallback, no downloads or subscriptions. Local compute availability not yet verified. M2-01B/C unchanged; no publication. A3 owns scene selection.

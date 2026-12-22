# A2 HyperFrames benchmark decision

Run [51160740258](https://github.com/Mayerikson/Biblr/actions/runs/51160740258), main a60f3ea6e2c0367c678c7b3543cd3b4d3a82cee1, artifact 17588899766 (expires 2026-12-25). ZIP SHA256 verified: 4fce2f9cbae4a432661e90ee1cdd8d332a7e1f73da1d1170dfad74e0663020a3. 21 files. Both output hashes independently verified and both videos independently decoded: 1280x720, 24fps, 192 frames, video only.

| Metric | Native Pillow/FFmpeg | HyperFrames 0.10.59 |
|---|---:|---:|
| Wall seconds | 1.13 | 9.76 |
| Peak RSS KiB (not aggregate) | 227908 | 184632 |
| Bytes | 20912 | 33449 |
| SHA256 | 8c7b1c2ccca10da9805b351faeafc80648305b255d6c219cb2d7ef3a4ea32773 | f956a66c965ca8cf7472ed22153887270d4afc13a3f8886c941136eee010a164 |

Three sampled frames at 0, 2.5, 7 seconds visually inspected: labels no longer scale, comparable chart geometry; minor initial baseline line and font differences. Not full playback or blinded artistic approval. HyperFrames lint zero errors/warnings. Native 8.64x faster for this case only. One run per engine, different encoders/settings (HyperFrames CRF16), sequential execution, browser download/setup included in wall time, software GPU, 2 capture workers. No aggregate memory or runner billing evidence. No general ranking.

Telemetry: DO_NOT_TRACK set for render, but lint explicitly advertises hyperframes telemetry disable and claims nothing sent on first run. No independent network verification. Browser download occurred. Before any further experiment explicitly disable via vendor CLI in same isolated HOME before lint/render and verify status; review browser provenance. No production authorization.

Decision proposed: retain native as default for simple informative motion; HyperFrames experimental candidate for complex HTML/CSS typography and motion graphics only, no registration or automatic dispatch. Close focal simple-chart experiment after review; defer complex benchmark until a real brief demonstrates a gap. Preserve existing renderer contract and no paid fallback. Next A2 work: audit existing character rigs and complete single-character/interaction briefs before considering Wan/LTX hardware and licensing. Audio real-sample gate remains independent.

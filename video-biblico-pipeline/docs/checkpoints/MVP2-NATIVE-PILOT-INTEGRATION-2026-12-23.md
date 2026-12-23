
# MVP2 - Native Hybrid Pilot Integration

Date: 2026-12-23
Roadmap: 09.06
Priority: P0
Base: PR #334
Status: IMPLEMENTED / LOCAL_TECHNICAL_PASS
CI: PENDING
Artistic acceptance: NOT_ASSESSED

## Implementation

- Added offline native MP4 manifest importer.
- Integrated --native-manifest into the existing pilot.
- Preserved existing --audio-manifest support.
- Reused asset registry, native clip validation and FFmpeg renderer.
- Enabled continuous shot clock for native scenes.
- Corrected final episode provenance identifier.
- Validated native inputs before episode creation.
- Added eight automated tests.
- No new dependencies or external provider calls.

## Reuse

- R03: asset provenance and visual assets.
- R04: existing multi-character rigging.
- R05: existing renderer architecture.
- R06: FFmpeg rendering and native clips.
- R07: continuous audio timeline.
- PRs #326-#334: existing native video infrastructure.

## Local validation

Environment: Windows 10, Python 3.13.17,
pytest 9.2.0, Pillow 13.0.0.

Before final corrections:
- 1858 tests passed.
- 183 subtests passed.
- 1 existing Pillow deprecation warning.
- Full suite: 1251.20 seconds.

After final corrections:
- 58 targeted tests passed.
- Second hybrid render completed.
- Full suite on final revision: pending CI.

## Hybrid pilot evidence

- Three scenes, four seconds each.
- Scenes 1 and 3: existing multi-character rigging.
- Scene 2: synthetic native H264 video.
- Resolution: 1920x1080.
- Frame rate: 25 FPS.
- Frames: 300.
- Video duration: 12 seconds.
- Audio duration: 12 seconds.
- Audio codec: AAC.
- Audio mode: silence.
- Subtitle codec: mov_text.
- Three subtitle entries.
- Complete FFmpeg decode: PASS on first run.
- Thumbnail generated.
- Output size: 1619303 bytes.
- First render: 24.639 seconds.
- Second render: 23.360 seconds.
- External provider calls: 0.
- Incremental API cost: BRL 0.

Both renders produced the same SHA256:

6852faec7568007b34b8cbb2cbb6fce92103c1f4ef7f6a16bad7a7a5f1e6cc06

## Limitations

- Synthetic footage is not cinematic acceptance.
- Real narration with native footage remains untested.
- Rights declarations are not independently certified.
- Approved route-to-asset binding remains pending.
- Native scenes still prepare unused rigging assets.
- Publication eligibility remains false.
- Final revision requires CI approval.

## Next steps

1. Merge only after successful CI.
2. Implement approved route-to-asset binding (09.05).
3. Integrate execution of selected techniques (09.07).
4. Consolidate failure and budget controls (09.08).
5. Consolidate operational reporting (09.09).
6. Execute the definitive 60-120 second pilot (09.10).
7. Evaluate packaging intelligence from PRs #200 and #319.
8. Select niche only after motor qualification.

## Constraints

- Preserve MVP1.
- Reuse existing infrastructure.
- No paid calls without explicit budget approval.
- No automatic publication.
- No scope expansion.

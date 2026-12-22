# IA Boss — idea intake (2026-12-22)

CAPTURE_ONLY. Baseline main after #262 (ce0402a). Active WIP A2.4/AP-02. No theme, new service, spend, publication or runtime authorization. Sources are private licensed materials; do not redistribute images, prompts, identifiers or course files. Claims about best models, absolute fidelity, costs and time savings are instructor opinions, not benchmark evidence.

## Source crosswalk and decisions

| Source | Extracted concept | Decision / target | Acceptance |
|---|---|---|---|
| IA_BOSS_-_MODULO_01 pp 9,16,18–19 | TTS vs authorized voice transformation, lip sync, music and native audiovisual audio | A2.4/A4: add candidate evaluation after analyzer; reuse #79/#199/#256; MiniMax, Voices App, Waits (source spelling, identity unverified), Dreamface/Hedra; ElevenLabs/Suno existing candidates | same brief, rights, exact model, matched loudness, human review, cost per accepted output |
| MODULO_2 pp 2–15 | shot-level moodboards, composition/style/identity references, natural imperfections, lenses and lighting | A1/A3 reuse #197/#227–229 and visual bible; add reference-role comparison only if gap | identity, intentional style, continuity, licensed references |
| MODULO_3 (internally titled module 1) | selective edits, character/scenario consistency, Flux Kontext/LTX Studio | A1/A2 future benchmark; preserve unchanged regions, no universal image-first mandate | compare local baseline and candidate using original assets |
| MODULO_4 pp 2–10 | image-to-video input quality, provider-specific prompts, camera controls, native speech | A2/A3 reuse #115/#197/#217–222/#232; Runway/Kling/Veo candidates | motion fidelity, naturalness, usable seconds/cost |
| MODULO_5_PT1 pp 3–20 | separate reference roles, expression transitions, add/swap/delete, 3D composition, organic realism | A3/A4 future; reuse character registry and motion catalog | identity, occlusion, shadows, action/camera independence |
| MODULO_5_PT2 pp 2–18 | object fusion, product mockups, endpoint transitions, typography | A3/A5 and future ICS product video; no training or new vendor now | product geometry/text fidelity, boundary continuity, rights |
| MODULO_5_PT3 pp 4–7,15–18 | silent vs speaking characters, clean input for lip sync, compositing, color match, sound materiality and music cue alignment | A2.4 immediate acceptance complement: clean source and preserve expressive dynamics; A4/A5 future cue timeline, matched cuts and sound effects | audio intelligibility, naturalness, sync, no gratuitous effects |
| Personagem Filmbo [Aula].pdf | visual character reference (robot) | A1 future reference-role example only; use original Biblr assets, not course character | identity across views |
| Flux kontext.pdf | visual before/after editing examples | A2 selective edit candidate; do not claim measured fidelity | target change and non-target preservation |
| Ideias de Estilos.docx | fisheye | A3 optional lens style, not default | intentional distortion |
| Banco de Prompt.docx | composition, lighting, focal length, texture, mood, references | A1/A3 abstract schema; do not copy prompt bank | reproducible intent and model-specific adapter |
| Minhas ferramentas de IA favoritas.docx | Nano Banana Pro/2, Seedream 5/4.5, Midjourney, Kling, Veo, Freepik, Higgsfield, LLMs, ElevenLabs, Suno | A2 candidate refresh only; no current pricing/availability verified | exact version, commercial terms, API, quality/cost |
| Lista dos Principais movimentos [IA Maker].pdf | camera taxonomy including static, orbit, push/pull, pan/tilt, truck, handheld, dolly zoom | A3 compare existing #115/#217–222; distinguish physical camera vs 2D simulation | explicit support or fail closed, no silent fallback |

## Immediate scope

Do not add a new audio vendor or clone a voice. Existing AP-02 diagnostic package remains priority; add clean-source/perceptual preservation and downstream lip-sync suitability as acceptance considerations, not automatic claims. AP-03 onward use evidence and bypass. Native video audio vs separate TTS is a later A4 comparative case. Music/SFX cue timeline belongs to A4/A5, not spectral analyzer.

## Project checkpoint

A0 focal closure, A1 contracts, A2.3 focal compute safeguards, A2.4 benchmark/measurements partial. #257–262 integrated loudness, PCM, quiet intervals, crest/RMS windows and real FFmpeg probe test (CI #2895 passed; individual test execution not separately inspected). AP-02 spectral/noise/sibilance/short-term LUFS pending. AP-03–10 treatment, A/B, quality gate, observability and real perceptual validation pending. A2.7 comparative pilot, A3/A4 integration, A5 60–120s pilot and A6 homologation remain. M2-01B/C historical gates not assumed closed. No reliable calendar ETA without throughput and real asset/provider authorization. Plan by acceptance gates, not PR count. Recheck CURRENT and exact code before adopting any candidate. No automatic merge of this intake.

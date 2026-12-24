# Inventário de PRs

Medido em 23/12/2026 pela API do GitHub, com paginação: 330 PRs (#1 a #344; os números que faltam são issues).

**Como foi classificado.** Uma regra automática lê os arquivos de cada merge e cruza com o grafo de importação do código atual. As PRs abertas foram lidas e classificadas uma a uma. "Funcional" quer dizer ligada e coberta por testes; não quer dizer homologada com dados reais. Nenhuma PR antiga foi fechada ou integrada por causa deste inventário.

| Classe | PRs |
|---|---:|
| Integrada e funcional | 191 |
| Integrada, mas não homologada | 59 |
| Integrada, mas não conectada | 27 |
| Duplicada | 17 |
| Obsoleta | 16 |
| Parcialmente implementada | 7 |
| Aberta e substituída | 4 |
| Fora do escopo atual | 4 |
| Aberta e necessária | 3 |
| Bloqueada | 2 |

## Abertas: recomendação

| PR | Classe | Motivo |
|---|---|---|
| #338 feat(mvp2): integrated LTX image-to-video execution | Bloqueada | vídeo por IA em GPU: falta uma execução real no Colab e o aceite da licença LTX pelo owner |
| #226 docs(MVP2): reconcile editorial reuse and future ICS boundary | Aberta e substituída | registro só documental; a fronteira com o ICS continua adiada. Recomendo fechar |
| #206 docs(MVP2): inteligência de oportunidade, atenção e desempenho | Aberta e necessária | critérios de oportunidade e atenção para a fase comercial; revisar contra #208–#212 |
| #202 M2-01: conectar coletor RSS à execução privada, piloto primeiro (#201) | Bloqueada | coletor RSS real: depende de publicar o Worker com a conta do owner (M2-01) |
| #164 feat(security): verify and apply signed reviewer decisions offline | Fora do escopo atual | revisão assinada offline, sobre a #147; útil quando houver mais de um revisor |
| #157 docs(research): record DSS001 public source access check | Fora do escopo atual | checagem de fontes do DSS001, tema fora do caminho crítico |
| #156 docs(roadmap): add post-MVP Bible Content Protection | Fora do escopo atual | proteção de conteúdo por marca-d’água, declarada pós-MVP |
| #154 feat(voice): consolidate local Piper Voice Lab lifecycle | Aberta e substituída | Piper local; Kokoro entrou pela #342 com inteligibilidade medida. Manter como alternativa |
| #153 feat(voice): integrate local Piper into Voice Lab CLI | Duplicada | consolidada na #154 |
| #152 feat(voice): add versioned Piper profile review and selection lifecycle | Duplicada | consolidada na #154 |
| #151 feat(voice): add bounded local Piper Voice Lab primitives | Duplicada | consolidada na #154 |
| #149 docs(roadmap): add Market Benchmark Intelligence proposal | Fora do escopo atual | inteligência de benchmark de mercado, pós-MVP |
| #148 fix(audio): validate local Piper narration output | Aberta e necessária | endurece a narração Piper que já está na main; exige rebase e testes |
| #147 feat(multimodal): govern Cloudflare image dispatch end to end | Aberta e necessária | liga imagens Cloudflare à autorização do dispatcher; muda o caminho de mídia e exige rebase e revisão próprios |
| #146 docs(multimodal): record Windows baseline and ADR-027 P0 inventory | Obsoleta | linha de base de Windows de 17/12; números já superados |
| #87 docs: queue Biblr behind the ICS milestone | Obsoleta | fila atrás do ICS; decisão posterior reativou o Biblr |
| #86 docs: Biblr — checkpoint DSS001 e critérios de homologação | Obsoleta | o próprio texto a declara substituída |
| #84 docs: registrar handoff da próxima sessão [skip ci] | Obsoleta | o próprio texto a declara substituída pela #92 |
| #83 Fechamento semanal do MVP e regra de rastreabilidade | Obsoleta | fechamento semanal de 12/12 |
| #82 DSS001: fechamento editorial das 27 cenas | Aberta e substituída | o próprio texto a declara reconciliada na #92 |
| #56 feat(trends): add Trend Intelligence V1 | Aberta e substituída | Trend Intelligence foi integrada depois por outras PRs |

## Todas

| PR | Título | Tipo | Classe | Commit | Motivo |
|---|---|---|---|---|---|
| #344 | feat(mvp2): AI video queue in the autopilot and Wan adapter | código | Parcialmente implementada | 34e31e25 | entrou na branch feat/mvp2-ltx-image-to-video, ainda não na main |
| #343 | feat(mvp2): episode report, thumbnails, titles and accents | código | Integrada e funcional | c05449a6 | usada pelo pipeline e coberta por testes |
| #342 | feat(mvp2): unattended autopilot, local voice, Azure adapter and LLM direction | código | Integrada, mas não homologada | aa401164 | depende de provedor, aparelho ou conta real |
| #341 | docs: Visual identity and programmatic animation | documento | Integrada e funcional | 0a88d877 | documento, teste, CI ou dado; sem módulo do motor |
| #340 | feat(mvp2): connect image-first flow from recommendation to registered clip | testes/CI/dados | Parcialmente implementada | eaea4d68 | entrou na branch feat/mvp2-ltx-image-to-video, ainda não na main |
| #339 | feat(mvp2): integrate image-first scene preparation | código | Parcialmente implementada | 5ee79146 | entrou na branch feat/mvp2-ltx-image-to-video, ainda não na main |
| #338 | feat(mvp2): integrated LTX image-to-video execution | aberta | Bloqueada |  | vídeo por IA em GPU: falta uma execução real no Colab e o aceite da licença LTX pelo owner |
| #337 | feat(mvp2): integrated experimental audiovisual execution with LTX and Colab | código | Integrada, mas não conectada | ddfafd3b | nenhum comando nem o pipeline importa: audiovisual_execution, colab_bridge, colab_probe |
| #336 | feat(mvp2): approved native audiovisual route binding | código | Integrada, mas não conectada | ef44d0a9 | nenhum comando nem o pipeline importa: route_binding |
| #335 | feat(mvp2): native hybrid pilot integration | código | Integrada, mas não conectada | 7fb1d8e3 | nenhum comando nem o pipeline importa: pilot_native |
| #334 | docs(MVP2): checkpoint and pilot-first task roadmap | documento | Integrada e funcional | b6f19290 | documento, teste, CI ou dado; sem módulo do motor |
| #333 | feat(MVP2): episode-level directed route review plan | código | Integrada, mas não conectada | 1b939c58 | nenhum comando nem o pipeline importa: audiovisual_feasibility |
| #332 | feat(MVP2): directed scene technique feasibility comparison | código | Integrada, mas não conectada | e47006c2 | nenhum comando nem o pipeline importa: audiovisual_feasibility |
| #331 | feat(MVP2): review-only route handoff to registered native clips | código | Integrada, mas não conectada | 16a7a6a8 | nenhum comando nem o pipeline importa: audiovisual_feasibility |
| #330 | feat(MVP2): native video thumbnails from rendered shots | código | Integrada e funcional | 872f307e | usada pelo pipeline e coberta por testes |
| #329 | test(MVP2): hybrid native and controlled scene assembly | testes/CI/dados | Integrada e funcional | 2a24980d | documento, teste, CI ou dado; sem módulo do motor |
| #328 | feat(MVP2): bypass still-image stage for validated native clips | código | Integrada e funcional | 1a307a45 | usada pelo pipeline e coberta por testes |
| #327 | feat(MVP2): native clips on continuous shot clock | código | Integrada e funcional | 3dc12df1 | usada pelo pipeline e coberta por testes |
| #326 | feat(MVP2): bounded native video clip preflight | código | Integrada, mas não homologada | 81437a10 | depende de provedor, aparelho ou conta real |
| #325 | docs: incremental MVP2 reuse matrix and integration gaps | documento | Integrada e funcional | d2addcfd | documento, teste, CI ou dado; sem módulo do motor |
| #324 | docs: benchmark-first video selection and pilot delivery | documento | Integrada e funcional | e4719ef7 | documento, teste, CI ou dado; sem módulo do motor |
| #323 | docs: MVP2 hybrid premium complementary providers | documento | Integrada e funcional | f3af1518 | documento, teste, CI ou dado; sem módulo do motor |
| #322 | docs: Event-Driven Content & Seasonal Intelligence | documento | Integrada e funcional | 7ecbd5d1 | documento, teste, CI ou dado; sem módulo do motor |
| #321 | docs: AI Redubbing & Comedy Intelligence | documento | Integrada e funcional | a3f0a889 | documento, teste, CI ou dado; sem módulo do motor |
| #320 | docs: Music Intelligence & Generative Audio | documento | Integrada e funcional | ce9c01e5 | documento, teste, CI ou dado; sem módulo do motor |
| #319 | docs(mvp2): thumbnail-first editorial production audit | documento | Integrada e funcional | b4f75e3d | documento, teste, CI ou dado; sem módulo do motor |
| #318 | docs: Local narration and word timing evaluation | documento | Integrada e funcional | 1644d7e2 | documento, teste, CI ou dado; sem módulo do motor |
| #317 | docs: FITQ and low-VRAM video evaluation | documento | Integrada e funcional | 4720daf2 | documento, teste, CI ou dado; sem módulo do motor |
| #316 | MVP2: quality-first roadmap and benchmark reconciliation | documento | Integrada e funcional | 27c85681 | documento, teste, CI ou dado; sem módulo do motor |
| #315 | MVP2: deterministic continuous shot timeline | código | Integrada e funcional | 388f8f4c | usada pelo pipeline e coberta por testes |
| #314 | docs: visual-blueprint (CAPTURE-ONLY) | documento | Integrada e funcional | 6c1fc566 | documento, teste, CI ou dado; sem módulo do motor |
| #313 | feat(pilot): reuse existing multi-character pilot with offline narration | testes/CI/dados | Integrada e funcional | 509bb4f5 | documento, teste, CI ou dado; sem módulo do motor |
| #312 | test(A2): V4.3.3 production audiovisual gait integration | testes/CI/dados | Integrada e funcional | 2e46e974 | documento, teste, CI ou dado; sem módulo do motor |
| #311 | feat(A2): V4.3.2 declarative scene gait compilation | código | Integrada e funcional | f7c00dbe | usada pelo pipeline e coberta por testes |
| #310 | feat(A2): V4.3.1 configurable planar gait trajectories | código | Integrada e funcional | 0b7e3596 | usada pelo pipeline e coberta por testes |
| #309 | feat(A2): V4.3 reusable procedural joint solver | código | Integrada e funcional | ad7d32d0 | usada pelo pipeline e coberta por testes |
| #308 | feat(A2): V4.2 alternating planted foot anchors | testes/CI/dados | Integrada e funcional | 60e1e652 | documento, teste, CI ou dado; sem módulo do motor |
| #307 | fix(A2): V4 front-facing gait lane refinement | testes/CI/dados | Integrada e funcional | bc262c8e | documento, teste, CI ou dado; sem módulo do motor |
| #306 | fix(A2): align character handoff contact geometry | testes/CI/dados | Integrada e funcional | 00a4b44c | documento, teste, CI ou dado; sem módulo do motor |
| #305 | A2: extend native interaction fixture with continuous prop transfer | testes/CI/dados | Integrada e funcional | 42744d6b | documento, teste, CI ou dado; sem módulo do motor |
| #304 | A2: record HyperFrames comparative evidence and routing decision | documento | Integrada e funcional | 4b97e897 | documento, teste, CI ou dado; sem módulo do motor |
| #303 | A2: same-runner informative motion benchmark and legible labels | testes/CI/dados | Integrada e funcional | a60f3ea6 | documento, teste, CI ou dado; sem módulo do motor |
| #302 | A2: fix HyperFrames render runtime preflight | testes/CI/dados | Integrada e funcional | a927d019 | documento, teste, CI ou dado; sem módulo do motor |
| #301 | A2: bounded first HyperFrames informative-motion render | testes/CI/dados | Integrada e funcional | dfbcdb5e | documento, teste, CI ou dado; sem módulo do motor |
| #300 | A2: isolated HyperFrames installation and signature gate | testes/CI/dados | Integrada e funcional | 569560a5 | documento, teste, CI ou dado; sem módulo do motor |
| #299 | A2: opt-in HyperFrames dependency metadata audit | testes/CI/dados | Integrada e funcional | 6c0ad297 | documento, teste, CI ou dado; sem módulo do motor |
| #298 | A2: HyperFrames official upstream screening and benchmark gate | documento | Integrada e funcional | 926b809f | documento, teste, CI ou dado; sem módulo do motor |
| #297 | A2: experimental Blender renderer contract boundary | código | Integrada, mas não conectada | c2b12e94 | nenhum comando nem o pipeline importa: renderers.blender_experimental |
| #296 | A2: motion diagnostics and advisory Blender routing gate | documento | Integrada e funcional | 6666b55f | documento, teste, CI ou dado; sem módulo do motor |
| #295 | A2: recover motion evidence and preflight encoder | testes/CI/dados | Integrada e funcional | 9ba49a85 | documento, teste, CI ou dado; sem módulo do motor |
| #294 | A2: bounded continuous camera motion preview | testes/CI/dados | Integrada e funcional | cced2117 | documento, teste, CI ou dado; sem módulo do motor |
| #293 | A2: directed scene evidence and bounded motion gate | documento | Integrada e funcional | fff338e8 | documento, teste, CI ou dado; sem módulo do motor |
| #292 | A2: directed scene and sampled camera positions | testes/CI/dados | Integrada e funcional | 2851125d | documento, teste, CI ou dado; sem módulo do motor |
| #291 | A2: verified CPU OIDN evidence and provisional candidate | documento | Integrada e funcional | da0d65aa | documento, teste, CI ou dado; sem módulo do motor |
| #290 | A2: compare official Blender CPU denoising | testes/CI/dados | Integrada e funcional | b4799242 | documento, teste, CI ou dado; sem módulo do motor |
| #289 | A2: record verified Blender sampling benchmark | documento | Integrada e funcional | a7a4e31a | documento, teste, CI ou dado; sem módulo do motor |
| #288 | A2: bounded Blender sampling comparison | testes/CI/dados | Integrada e funcional | 479053ad | documento, teste, CI ou dado; sem módulo do motor |
| #287 | A2: verified Blender still evidence and quality gaps | documento | Integrada e funcional | 801e3c2a | documento, teste, CI ou dado; sem módulo do motor |
| #286 | A2: fix Blender distribution denoiser incompatibility | testes/CI/dados | Integrada e funcional | 1edec74e | documento, teste, CI ou dado; sem módulo do motor |
| #285 | A2: opt-in bounded Blender feasibility workflow | testes/CI/dados | Integrada e funcional | 689c2be4 | documento, teste, CI ou dado; sem módulo do motor |
| #284 | A2: isolated Blender light-camera still feasibility probe | testes/CI/dados | Integrada e funcional | 8665efde | documento, teste, CI ou dado; sem módulo do motor |
| #283 | A2: record both character execution results | documento | Integrada e funcional | 5cc8db4a | documento, teste, CI ou dado; sem módulo do motor |
| #282 | A2: bound native benchmark execution and verify delivery metadata | testes/CI/dados | Integrada e funcional | 09d218f0 | documento, teste, CI ou dado; sem módulo do motor |
| #281 | A2: consolidate single and dual character technical baselines | testes/CI/dados | Integrada e funcional | 6eeeb16b | documento, teste, CI ou dado; sem módulo do motor |
| #280 | A2: stylized light-camera native baseline | testes/CI/dados | Integrada e funcional | fe03dd95 | documento, teste, CI ou dado; sem módulo do motor |
| #279 | docs(A2): record executed native motion baseline evidence | documento | Integrada e funcional | 086a020b | documento, teste, CI ou dado; sem módulo do motor |
| #278 | A2: native informative-motion benchmark runner | testes/CI/dados | Integrada e funcional | 65b03c7e | documento, teste, CI ou dado; sem módulo do motor |
| #277 | AP-09: offline audio review CLI and persisted evidence | código | Integrada, mas não homologada | d81782dc | só por comando manual, fora do pipeline |
| #276 | AP-08/AP-09: integrated offline audio review and technical gate | código | Integrada, mas não homologada | aa775c84 | só por comando manual, fora do pipeline |
| #275 | AP-06: optional peak limiter and measured true-peak verification | código | Integrada, mas não homologada | d48206fb | só por comando manual, fora do pipeline |
| #274 | AP-05: narrative treatment profiles reusing Voice Lab cases | código | Integrada, mas não homologada | ba5878c0 | só por comando manual, fora do pipeline |
| #273 | AP-04: opt-in FFmpeg denoise and de-essing preview | código | Integrada, mas não homologada | ab6501a5 | só por comando manual, fora do pipeline |
| #272 | AP-07: render and verify local A/B listening copies | código | Integrada, mas não homologada | c4b86d4a | só por comando manual, fora do pipeline |
| #271 | AP-07: attenuation-only listening comparison plan | código | Integrada, mas não homologada | 2b417eb7 | só por comando manual, fora do pipeline |
| #270 | AP-03/AP-07: technical preview comparison and regression flags | código | Integrada, mas não homologada | 2b0c479f | só por comando manual, fora do pipeline |
| #269 | AP-03: local treatment preview with before/after measurements | código | Integrada, mas não homologada | 5465591c | só por comando manual, fora do pipeline |
| #268 | AP-03: bounded EQ and dynamics treatment contract | código | Integrada, mas não homologada | 46274ee1 | só por comando manual, fora do pipeline |
| #267 | A2.4: conservative artifact review indicators | código | Integrada, mas não homologada | f25313cf | só por comando manual, fora do pipeline |
| #266 | A2.4: short-term EBU R128 loudness evidence | código | Integrada, mas não homologada | 0aff63b4 | só por comando manual, fora do pipeline |
| #265 | A2.4: advisory audio treatment review plan | código | Integrada, mas não homologada | e0a2332f | só por comando manual, fora do pipeline |
| #264 | A2.4: bounded spectral diagnostics and conservative treatment review | código | Integrada, mas não homologada | 4f845d8f | só por comando manual, fora do pipeline |
| #263 | docs: IA Boss audiovisual idea intake and MVP2 scope crosswalk | documento | Integrada e funcional | 86e9a959 | documento, teste, CI ou dado; sem módulo do motor |
| #262 | A2.4: validate real local audio probe and source preservation | testes/CI/dados | Integrada e funcional | ce0402a8 | documento, teste, CI ou dado; sem módulo do motor |
| #261 | A2.4: crest factor and temporal RMS evidence | código | Integrada e funcional | 13b7f755 | usada pelo pipeline e coberta por testes |
| #260 | A2.4: measure quiet intervals for vocal rhythm evidence | código | Integrada, mas não homologada | 70cd7266 | só por comando manual, fora do pipeline |
| #259 | Capture-only: Cloudinary, digital mimicry and audiovisual course ideas | documento | Integrada e funcional | cdfd8579 | documento, teste, CI ou dado; sem módulo do motor |
| #258 | A2.4: bounded PCM signal diagnostics | código | Integrada, mas não homologada | 4ff096c2 | só por comando manual, fora do pipeline |
| #257 | A2.4: measure actual benchmark loudness before and after normalization | código | Integrada e funcional | 3f72cd32 | usada pelo pipeline e coberta por testes |
| #256 | A2.4: reconcile Voice Lab reuse and audio quality priorities | documento | Integrada e funcional | 042da0cf | documento, teste, CI ou dado; sem módulo do motor |
| #255 | feat(A2.4): case-aware offline voice comparison | código | Integrada, mas não homologada | 5f5450fd | só por comando manual, fora do pipeline |
| #254 | feat(A2.4): reuse Voice Lab with neutral audio benchmark protocol | código | Integrada, mas não homologada | 8928efd2 | só por comando manual, fora do pipeline |
| #253 | fix(A2.3): verify clip content integrity before checkpoint reuse | código | Integrada e funcional | 7e0fcd7f | usada pelo pipeline e coberta por testes |
| #252 | docs(MVP2): consolidate checkpoint and prioritize integrated audiovisual pilot | documento | Integrada e funcional | 9f069b54 | documento, teste, CI ou dado; sem módulo do motor |
| #251 | feat(A2.3): bounded FFmpeg render commands | código | Integrada e funcional | 5d1b371e | usada pelo pipeline e coberta por testes |
| #250 | feat(A2.3): integrate native CPU/RAM admission into render pipeline | código | Integrada e funcional | 08af3f32 | usada pelo pipeline e coberta por testes |
| #249 | feat(A2.3): native host CPU and memory utilization sampling | código | Integrada e funcional | 5097723b | usada pelo pipeline e coberta por testes |
| #248 | feat(A2.3): resource snapshot admission and runtime boundary hardening | código | Integrada e funcional | ad21f293 | usada pelo pipeline e coberta por testes |
| #247 | feat(A2.3): qualify local/cloud advisory selection by profile and evidence | código | Integrada e funcional | 4d2cf719 | usada pelo pipeline e coberta por testes |
| #246 | feat(A2.3): connect optional compute guard to production render stage | código | Integrada e funcional | adfbed43 | usada pelo pipeline e coberta por testes |
| #245 | feat(A2.3): enforce in-process compute profile concurrency limits | código | Integrada e funcional | a997f01d | usada pelo pipeline e coberta por testes |
| #244 | feat(A2.3): add bounded synthetic hardware encoder qualification | código | Integrada, mas não conectada | 04763759 | nenhum comando nem o pipeline importa: hardware_encoder_qualification |
| #243 | feat(A2.3): inspect FFmpeg hardware encoder inventory | código | Integrada, mas não conectada | 98412ed2 | nenhum comando nem o pipeline importa: ffmpeg_acceleration |
| #242 | feat(A2.3): add read-only local host capacity inspection | código | Integrada, mas não conectada | eec7c7cc | nenhum comando nem o pipeline importa: host_capacity |
| #241 | feat(A2.3): add advisory compute profiles and local/cloud recommendation | código | Integrada e funcional | 225e985f | usada pelo pipeline e coberta por testes |
| #240 | feat(A2.3): workload estimates from matching compute evidence | código | Integrada, mas não conectada | cf33be51 | nenhum comando nem o pipeline importa: compute_evidence |
| #239 | feat(A2.2): advisory catalog evidence alongside route decisions | código | Integrada, mas não conectada | fb8570d6 | nenhum comando nem o pipeline importa: multimodal.evidence_preview |
| #238 | fix(A2.2): harden evidence catalog publication and reads | código | Integrada, mas não conectada | 18d43870 | nenhum comando nem o pipeline importa: multimodal.evidence_catalog |
| #237 | feat(A2.2): content-addressed local evidence catalog | código | Integrada, mas não conectada | 783186f6 | nenhum comando nem o pipeline importa: multimodal.evidence_catalog |
| #236 | feat(A2.2): bind benchmark evidence to audiovisual review artifacts | código | Integrada, mas não conectada | 773c069d | nenhum comando nem o pipeline importa: multimodal.review_artifacts |
| #235 | feat(A2.2): paired benchmark evidence for champion/challenger | código | Integrada, mas não conectada | 23e2af28 | nenhum comando nem o pipeline importa: multimodal.benchmark_evidence |
| #234 | docs(A2): quality-first benchmarks, portable compute and BCP integration | código | Integrada, mas não conectada | 45923ccf | nenhum comando nem o pipeline importa: audiovisual_quality |
| #233 | docs(A2): initial provider evidence and zero-cost blockers | testes/CI/dados | Integrada e funcional | f9a1e98d | documento, teste, CI ou dado; sem módulo do motor |
| #232 | docs(A2): neutral audiovisual benchmark cases and gates | documento | Integrada e funcional | a2c5dfbb | documento, teste, CI ou dado; sem módulo do motor |
| #231 | feat(A2): evidence-bound audiovisual quality review | código | Integrada, mas não conectada | 5cc9bcff | nenhum comando nem o pipeline importa: audiovisual_quality |
| #230 | feat(A2): bounded audiovisual route feasibility preview | código | Integrada, mas não conectada | 42137f4f | nenhum comando nem o pipeline importa: audiovisual_feasibility |
| #229 | feat(A1.3): conditional asset preparation planning | código | Integrada e funcional | 8cf32a71 | usada pelo pipeline e coberta por testes |
| #228 | feat(A1.2): technique-neutral character sheet planning | código | Integrada, mas não conectada | 55ffe724 | nenhum comando nem o pipeline importa: character_sheet |
| #227 | feat(A1.1): theme-neutral versioned character identity | código | Integrada e funcional | da15e473 | usada pelo pipeline e coberta por testes |
| #226 | docs(MVP2): reconcile editorial reuse and future ICS boundary | aberta | Aberta e substituída |  | registro só documental; a fronteira com o ICS continua adiada. Recomendo fechar |
| #225 | docs(MVP2): close scoped A0 and authorize neutral technical A1 | documento | Integrada e funcional | b52a4811 | documento, teste, CI ou dado; sem módulo do motor |
| #224 | docs(mvp2): reconcile A0 evidence and recover pause checkpoint | documento | Integrada e funcional | e13f6d56 | documento, teste, CI ou dado; sem módulo do motor |
| #223 | docs(mvp2): master reuse audit and 30-day delivery roadmap | documento | Integrada e funcional | 69ea0239 | documento, teste, CI ou dado; sem módulo do motor |
| #222 | feat(mvp2): multi-character acting engine | código | Integrada e funcional | edf1749e | usada pelo pipeline e coberta por testes |
| #221 | MVP2: hierarchical character rigging | código | Integrada e funcional | d993aaed | usada pelo pipeline e coberta por testes |
| #220 | MVP2: independent character motion and cinematic trajectories | código | Integrada e funcional | e81bd133 | usada pelo pipeline e coberta por testes |
| #219 | MVP2: layered motion and audiovisual composition | código | Integrada e funcional | 9ca6bb02 | usada pelo pipeline e coberta por testes |
| #218 | MVP2: cinematic continuity and audiovisual production | código | Integrada e funcional | 4a0b0f5d | usada pelo pipeline e coberta por testes |
| #217 | MVP2: audiovisual reuse, render qualification and compute-aware routing | código | Integrada e funcional | 5f316ef5 | usada pelo pipeline e coberta por testes |
| #216 | docs(mvp2): record cinematic motion pilot and encoder qualification | documento | Integrada e funcional | d6b7da3d | documento, teste, CI ou dado; sem módulo do motor |
| #215 | feat(m2): integrate production readiness and model quality gates | código | Integrada, mas não conectada | ff584aa2 | nenhum comando nem o pipeline importa: production_feasibility |
| #214 | feat(m2): integrate model quality qualification with production feasi… | código | Integrada, mas não conectada | e8f4d1ca | nenhum comando nem o pipeline importa: model_quality |
| #213 | feat(m2): add bounded model benchmark and feasibility preview | código | Integrada, mas não conectada | f672a0b8 | nenhum comando nem o pipeline importa: production_feasibility |
| #212 | feat(m2): add editorial performance experiment contracts | código | Integrada, mas não homologada | 103f8217 | só por comando manual, fora do pipeline |
| #211 | feat(m2): integrate competitive and narrative editorial evidence | código | Integrada, mas não homologada | 86c870d2 | só por comando manual, fora do pipeline |
| #210 | feat(m2): integrate temporal classification into operational opportun… | código | Integrada, mas não homologada | 55abd942 | só por comando manual, fora do pipeline |
| #209 | feat(m2): integrate verified temporal history with editorial assessment | código | Integrada, mas não homologada | c64828c3 | depende de provedor, aparelho ou conta real |
| #208 | feat(m2): evidence-based temporal opportunity classification | código | Integrada, mas não homologada | 9603b1fe | só por comando manual, fora do pipeline |
| #207 | M2: revisão de viabilidade produtiva baseada em evidências | código | Integrada, mas não homologada | a8e86eb5 | só por comando manual, fora do pipeline |
| #206 | docs(MVP2): inteligência de oportunidade, atenção e desempenho | aberta | Aberta e necessária |  | critérios de oportunidade e atenção para a fase comercial; revisar contra #208–#212 |
| #205 | M2: candidatos de modelos por tarefa no benchmark existente | testes/CI/dados | Integrada e funcional | 0b095858 | documento, teste, CI ou dado; sem módulo do motor |
| #204 | M2: revisão de hipóteses de diferenciação narrativa | código | Integrada, mas não homologada | 4d3716af | só por comando manual, fora do pipeline |
| #203 | MVP2: revisão descritiva de cobertura editorial | código | Integrada, mas não homologada | d7b9f532 | só por comando manual, fora do pipeline |
| #202 | M2-01: conectar coletor RSS à execução privada, piloto primeiro (#201) | aberta | Bloqueada |  | coletor RSS real: depende de publicar o Worker com a conta do owner (M2-01) |
| #200 | docs(mvp2): checkpoint de inteligência visual e thumbnails (CAPTURE-ONLY) | documento | Integrada e funcional | e79f3be5 | documento, teste, CI ou dado; sem módulo do motor |
| #199 | docs(MVP2): checkpoint de direção sonora e criação audiovisual | documento | Integrada e funcional | df24bac5 | documento, teste, CI ou dado; sem módulo do motor |
| #198 | docs(MVP2): checkpoint de inteligência editorial competitiva e motion — 21/12/2026 | documento | Integrada e funcional | 2e171351 | documento, teste, CI ou dado; sem módulo do motor |
| #197 | docs(MVP2): checkpoint cinematográfico para auditoria e reutilização | documento | Integrada e funcional | 4567ec44 | documento, teste, CI ou dado; sem módulo do motor |
| #196 | M2-01: consolidate source ingestion and opportunity briefs (#181–#196) | código | Integrada, mas não homologada | 2e8ea35d | depende de provedor, aparelho ou conta real |
| #195 | M2-01b: portable hash-only ledger continuity witness | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #194 | M2-01b: offline synthetic recovery rehearsal | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #193 | feat(m2-01b): offline geography cloud pilot preflight | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #192 | feat(m2-01b): offline geographic candidate matrix | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #191 | fix(m2-01b): validate pilot receipt chronology and recorded bounds | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #190 | feat(m2-01b): offline pilot runtime diagnosis and receipt validation | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #189 | feat(m2-01b): one-shot reviewed public-source operator round | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #188 | feat(m2-01b): bounded Wikimedia geographic discovery | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #187 | feat(m2-01b): offline public source review preflight | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #186 | feat(m2-01b): prepare public bibliographic pilot | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #185 | feat(M2-01B): validar despacho com cota em transporte simulado | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #184 | feat(M2-01B): trava durável de cota do piloto | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #183 | feat(M2-01B): planejar e testar piloto Brasil sem rede | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #182 | docs(M2-01B): comparar fontes gratuitas e delimitar piloto Brasil | fechada sem merge | Duplicada |  | conteúdo consolidado na #196 |
| #181 | feat(intelligence): add provider-neutral source ingestion engine | código | Integrada, mas não homologada | 2e8ea35d | depende de provedor, aparelho ou conta real |
| #180 | docs(M2-01B): reconcile final BigQuery checkpoint status | documento | Integrada e funcional | 250d8467 | documento, teste, CI ou dado; sem módulo do motor |
| #179 | docs(M2-01B): reconcile merged BigQuery checkpoint | documento | Integrada e funcional | 760db4ec | documento, teste, CI ou dado; sem módulo do motor |
| #178 | docs(M2-01B): prepare zero-cost BigQuery Trends evaluation | testes/CI/dados | Integrada e funcional | fae707da | documento, teste, CI ou dado; sem módulo do motor |
| #177 | M2-01B: validate first actual Wikimedia response and preserve evidence | testes/CI/dados | Integrada e funcional | b7b291ce | documento, teste, CI ou dado; sem módulo do motor |
| #176 | M2-01 — Offline GDELT DOC daily media coverage observation bridge | código | Integrada, mas não homologada | d59a023b | só por comando manual, fora do pipeline |
| #175 | M2-01 — Multi-source candidate catalog and offline Wikimedia Pageviews | código | Integrada, mas não homologada | 27dc2c42 | só por comando manual, fora do pipeline |
| #174 | M2-01 — Offline RSS/Atom alert observation bridge and XML hardening | código | Integrada, mas não homologada | ffd4c937 | depende de provedor, aparelho ou conta real |
| #173 | M2-01 — Bind local Trends RSS/CSV to governed observation provenance | código | Integrada, mas não homologada | f50bd22c | depende de provedor, aparelho ou conta real |
| #172 | M2-01 — Governed registry manifest preflight and durable development cycle | código | Integrada, mas não homologada | 427f1dfa | só por comando manual, fora do pipeline |
| #171 | feat(intelligence): P0 source and canonical topic registries | código | Integrada, mas não homologada | 2ba32c24 | só por comando manual, fora do pipeline |
| #170 | feat(editorial): build opportunity ranking and experiment foundation | código | Integrada, mas não homologada | 64daf593 | só por comando manual, fora do pipeline |
| #169 | docs: audit global multi-market editorial intelligence | documento | Integrada e funcional | 00e83c0e | documento, teste, CI ou dado; sem módulo do motor |
| #168 | ops: finalize Biblr checkpoint after WIP reconciliation | documento | Integrada e funcional | 5794000f | documento, teste, CI ou dado; sem módulo do motor |
| #167 | ops: checkpoint M2-01 Trends and Alerts readiness | testes/CI/dados | Integrada e funcional | 34879404 | documento, teste, CI ou dado; sem módulo do motor |
| #166 | ops: GitHub-first checkpoints and safe SQLite export | testes/CI/dados | Integrada e funcional | 504543fd | documento, teste, CI ou dado; sem módulo do motor |
| #165 | docs: freeze MVP 1 and prioritize Biblr Motion (MVP 2) | testes/CI/dados | Integrada e funcional | 5f4f4024 | documento, teste, CI ou dado; sem módulo do motor |
| #164 | feat(security): verify and apply signed reviewer decisions offline | aberta | Fora do escopo atual |  | revisão assinada offline, sobre a #147; útil quando houver mais de um revisor |
| #163 | security(media): stage image provenance with rollback and fail-closed cache validation | código | Parcialmente implementada | a51db8a5 | entrou na branch feat/multimodal-adapter-governance-plan, ainda não na main |
| #162 | feat(multimodal): add bounded Cloudflare Workers AI transport | código | Parcialmente implementada | dd4b6ff3 | entrou na branch fix/multimodal-image-payload-bounds, ainda não na main |
| #159 | security(multimodal): bound adapter image payloads and verify dimensions | código | Parcialmente implementada | 006cc573 | entrou na branch feat/multimodal-adapter-governance-plan, ainda não na main |
| #158 | fix(multimodal): wire governed image adapter through pipeline | código | Parcialmente implementada | a7c579ab | entrou na branch feat/multimodal-adapter-governance-plan, ainda não na main |
| #157 | docs(research): record DSS001 public source access check | aberta | Fora do escopo atual |  | checagem de fontes do DSS001, tema fora do caminho crítico |
| #156 | docs(roadmap): add post-MVP Bible Content Protection | aberta | Fora do escopo atual |  | proteção de conteúdo por marca-d’água, declarada pós-MVP |
| #155 | fix(research): restore legacy claim review profile resolution | código | Integrada e funcional | 19b4ef4d | usada pelo pipeline e coberta por testes |
| #154 | feat(voice): consolidate local Piper Voice Lab lifecycle | aberta | Aberta e substituída |  | Piper local; Kokoro entrou pela #342 com inteligibilidade medida. Manter como alternativa |
| #153 | feat(voice): integrate local Piper into Voice Lab CLI | aberta | Duplicada |  | consolidada na #154 |
| #152 | feat(voice): add versioned Piper profile review and selection lifecycle | aberta | Duplicada |  | consolidada na #154 |
| #151 | feat(voice): add bounded local Piper Voice Lab primitives | aberta | Duplicada |  | consolidada na #154 |
| #149 | docs(roadmap): add Market Benchmark Intelligence proposal | aberta | Fora do escopo atual |  | inteligência de benchmark de mercado, pós-MVP |
| #148 | fix(audio): validate local Piper narration output | aberta | Aberta e necessária |  | endurece a narração Piper que já está na main; exige rebase e testes |
| #147 | feat(multimodal): govern Cloudflare image dispatch end to end | aberta | Aberta e necessária |  | liga imagens Cloudflare à autorização do dispatcher; muda o caminho de mídia e exige rebase e revisão próprios |
| #146 | docs(multimodal): record Windows baseline and ADR-027 P0 inventory | aberta | Obsoleta |  | linha de base de Windows de 17/12; números já superados |
| #145 | Fix Windows line-ending mismatch in versioned research corpus | testes/CI/dados | Integrada e funcional | ce210418 | documento, teste, CI ou dado; sem módulo do motor |
| #144 | fix(baseline): add live progress bar and checkpoints | testes/CI/dados | Integrada e funcional | 64e5cb29 | documento, teste, CI ou dado; sem módulo do motor |
| #143 | feat(baseline): add sanitized local baseline collector | testes/CI/dados | Integrada e funcional | 1f85756c | documento, teste, CI ou dado; sem módulo do motor |
| #142 | feat(editorial): add report provenance and content fingerprints | código | Integrada, mas não homologada | 67af4666 | só por comando manual, fora do pipeline |
| #141 | fix(benchmark): require opt-in and reserve budget before provider calls | testes/CI/dados | Integrada e funcional | 4061400c | documento, teste, CI ou dado; sem módulo do motor |
| #140 | feat(multimodal): add governed LLM execution client | código | Integrada e funcional | 8dd6d9a1 | usada pelo pipeline e coberta por testes |
| #139 | feat(multimodal): add authorized dispatch boundary | código | Integrada, mas não conectada | 51d82f59 | nenhum comando nem o pipeline importa: multimodal.__init__, multimodal.contracts, multimodal.dispatcher |
| #138 | feat(llm): add guarded OpenRouter adapter construction | código | Integrada e funcional | ac3cc6a0 | usada pelo pipeline e coberta por testes |
| #137 | feat(multimodal): load provider registry from config | código | Integrada, mas não conectada | a0b78d80 | nenhum comando nem o pipeline importa: multimodal.__init__, multimodal.catalog |
| #136 | feat(multimodal): add policy contracts and authorization ledger | código | Integrada, mas não conectada | c4458239 | nenhum comando nem o pipeline importa: multimodal.__init__, multimodal.contracts, multimodal.ledger |
| #135 | docs(architecture): define Biblr Multimodal Intelligence | documento | Integrada e funcional | d3dd8a8d | documento, teste, CI ou dado; sem módulo do motor |
| #134 | fix(visual-bible): require evidence for historical and rights PASS | código | Integrada e funcional | b2ecbb3d | usada pelo pipeline e coberta por testes |
| #133 | feat(editorial): add evaluation v2 provenance and synthetic corpus | código | Integrada, mas não homologada | 17688d16 | só por comando manual, fora do pipeline |
| #132 | test(research): add versioned corpus end-to-end acceptance | testes/CI/dados | Integrada e funcional | 77e9a11d | documento, teste, CI ou dado; sem módulo do motor |
| #131 | feat(research): expose source review provenance in retrieval | código | Integrada e funcional | 6776b791 | usada pelo pipeline e coberta por testes |
| #130 | feat(localization): add governed translation memory | código | Integrada, mas não homologada | 593923a6 | só por comando manual, fora do pipeline |
| #129 | fix(charon): bound client audio response streaming | código | Integrada e funcional | 9ff21d7c | usada pelo pipeline e coberta por testes |
| #128 | fix(research): accept reduced-precision ISO publication dates | código | Integrada e funcional | 15f193cc | usada pelo pipeline e coberta por testes |
| #127 | fix(research): expose actionable source capture diagnostics | código | Integrada e funcional | 0fd84ff6 | usada pelo pipeline e coberta por testes |
| #126 | docs(dss001): reconcile source references and readiness audit | testes/CI/dados | Integrada e funcional | 7d25245e | documento, teste, CI ou dado; sem módulo do motor |
| #125 | feat(charon): integrate external authority on reconciled main | código | Integrada, mas não homologada | c45ce9e0 | depende de provedor, aparelho ou conta real |
| #124 | docs(dss001): reconcile approved 27-scene editorial package | testes/CI/dados | Integrada e funcional | e7a4b2ad | documento, teste, CI ou dado; sem módulo do motor |
| #123 | feat(charon): integrate external authority on current main | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #122 | feat(dss001): add declaration-level continuity auditor on updated main | código | Integrada e funcional | 339d9824 | usada pelo pipeline e coberta por testes |
| #121 | feat(dss001): add declaration-level continuity auditor on current main | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #120 | docs(dss001): reconcile IAA source research on current main | testes/CI/dados | Integrada e funcional | d2b29041 | documento, teste, CI ou dado; sem módulo do motor |
| #119 | feat(dss001): add declaration-level continuity auditor | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #118 | docs(dss001): add scene-linked asset registry baseline | testes/CI/dados | Integrada e funcional | 3e422462 | documento, teste, CI ou dado; sem módulo do motor |
| #117 | docs(dss001): add scene-level visual claims matrix | testes/CI/dados | Integrada e funcional | b3d77d80 | documento, teste, CI ou dado; sem módulo do motor |
| #116 | feat(video): populate DSS001 Visual Bible and per-scene quality gates | código | Integrada e funcional | eca100bc | usada pelo pipeline e coberta por testes |
| #115 | fix(video): honor all DSS001 camera movements in renderer and QA | código | Integrada e funcional | 6f6f6ec2 | usada pelo pipeline e coberta por testes |
| #114 | feat(visual): add versioned Visual Bible and per-scene quality gate | código | Integrada e funcional | a88f3a8d | usada pelo pipeline e coberta por testes |
| #113 | feat(editorial): validate evaluation coverage against storyboard scenes | código | Integrada, mas não homologada | 38ecf822 | só por comando manual, fora do pipeline |
| #112 | feat(editorial): expose deterministic evaluation report CLI | código | Integrada e funcional | 0c8df8cc | usada pelo pipeline e coberta por testes |
| #111 | test(editorial): add synthetic corpus scaffold and review boundaries | testes/CI/dados | Integrada e funcional | abc71238 | documento, teste, CI ou dado; sem módulo do motor |
| #110 | feat(editorial): add versioned evaluation contract and hard gates | código | Integrada, mas não homologada | d1691250 | só por comando manual, fora do pipeline |
| #109 | test(research): validate evidence pipeline end to end | testes/CI/dados | Integrada e funcional | 37f708e8 | documento, teste, CI ou dado; sem módulo do motor |
| #108 | test(research): add end-to-end evidence pipeline acceptance | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #107 | ci(biblr): complete offline baseline checks | testes/CI/dados | Integrada e funcional | 131f1d16 | documento, teste, CI ou dado; sem módulo do motor |
| #106 | ci(biblr): include compileall and doctor in baseline | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #105 | docs(biblr): refresh handoff and baseline evidence | documento | Integrada e funcional | f1c74ac4 | documento, teste, CI ou dado; sem módulo do motor |
| #103 | Fix Charon decision CLI argument order | código | Integrada e funcional | 6da4b166 | usada pelo pipeline e coberta por testes |
| #102 | docs(dss001): add Israel Antiquities Authority source | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #101 | docs(dss001): add preliminary public-source review | documento | Integrada e funcional | 10d1aec1 | documento, teste, CI ou dado; sem módulo do motor |
| #100 | docs(dss001): prioritize first documentary production | documento | Integrada e funcional | 7bbaf0df | documento, teste, CI ou dado; sem módulo do motor |
| #99 | feat(localization): add governed translation memory | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #98 | feat(localization): add multilingual planning and package contracts | código | Integrada, mas não homologada | c2290ac6 | só por comando manual, fora do pipeline |
| #97 | feat(topics): unify Trends Alerts and Research triage | código | Integrada, mas não homologada | 1ee77de9 | depende de provedor, aparelho ou conta real |
| #96 | feat(topics): unify Trends Alerts and Research triage | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #95 | feat(alerts): add curated RSS and Atom alert intake | código | Integrada, mas não homologada | dd97c681 | depende de provedor, aparelho ou conta real |
| #94 | feat(trends): rebase Trend Intelligence on Research Intelligence | código | Integrada, mas não homologada | 95b03600 | depende de provedor, aparelho ou conta real |
| #93 | Research Intelligence: profile-scoped web research and grounded scripts | código | Integrada e funcional | e9354b87 | usada pelo pipeline e coberta por testes |
| #92 | docs(dss001): reconcile editorial material and audit historical accuracy | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #91 | feat(charon): implement external authority Worker and Python adapter | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #90 | fix(cvi): harden semantic confidence and score validation | código | Integrada e funcional | 110c6b5b | usada pelo pipeline e coberta por testes |
| #89 | fix(cvi): harden semantic validation and DSS001 regressions | fechada sem merge | Obsoleta |  | fechada sem merge pelo owner |
| #88 | [Draft] docs(agents): add portfolio governance preflight | documento | Integrada e funcional | fbc18203 | documento, teste, CI ou dado; sem módulo do motor |
| #87 | docs: queue Biblr behind the ICS milestone | aberta | Obsoleta |  | fila atrás do ICS; decisão posterior reativou o Biblr |
| #86 | docs: Biblr — checkpoint DSS001 e critérios de homologação | aberta | Obsoleta |  | o próprio texto a declara substituída |
| #85 | docs(audit): registrar veredito estratégico da Fase 5 | documento | Integrada e funcional | 66677c54 | documento, teste, CI ou dado; sem módulo do motor |
| #84 | docs: registrar handoff da próxima sessão [skip ci] | aberta | Obsoleta |  | o próprio texto a declara substituída pela #92 |
| #83 | Fechamento semanal do MVP e regra de rastreabilidade | aberta | Obsoleta |  | fechamento semanal de 12/12 |
| #82 | DSS001: fechamento editorial das 27 cenas | aberta | Aberta e substituída |  | o próprio texto a declara reconciliada na #92 |
| #81 | CI seletiva para revisão editorial do DSS001 | testes/CI/dados | Integrada e funcional | 49a8b17d | documento, teste, CI ou dado; sem módulo do motor |
| #80 | docs(roadmap): registrar pipeline audiovisual independente de tema | documento | Integrada e funcional | a27eda96 | documento, teste, CI ou dado; sem módulo do motor |
| #79 | Integra Voice Lab multiprovedor com benchmark offline | código | Integrada, mas não homologada | 6aa547db | depende de provedor, aparelho ou conta real |
| #78 | Adiciona configuração explícita e inspeção do Charon | código | Integrada, mas não homologada | 6f1f99ba | depende de provedor, aparelho ou conta real |
| #77 | Endurece integridade e gates do Voice Lab | código | Integrada, mas não homologada | 6d371305 | depende de provedor, aparelho ou conta real |
| #76 | Auditar fatos e corrigir referência arqueológica do DSS001 | testes/CI/dados | Integrada e funcional | 0f4991d9 | documento, teste, CI ou dado; sem módulo do motor |
| #75 | Registrar revisão humana e ajustar cinco composições do DSS001 | testes/CI/dados | Integrada e funcional | e8342b8d | documento, teste, CI ou dado; sem módulo do motor |
| #74 | Auditar e validar o preflight do Diretor de Arte | código | Integrada e funcional | 3cf78033 | usada pelo pipeline e coberta por testes |
| #73 | Recuperar CVI V1.2 e proteger reconstrução do storyboard | código | Integrada e funcional | 7a1d2a01 | usada pelo pipeline e coberta por testes |
| #72 | Validar áudio de referência do Voice Lab e documentar Charon | código | Integrada, mas não homologada | dea9f0e1 | depende de provedor, aparelho ou conta real |
| #71 | docs: atualizar HANDOFF com CVI V1.2 e voz Charon | documento | Integrada e funcional | 7b8985d4 | documento, teste, CI ou dado; sem módulo do motor |
| #70 | fix: preserve human approval before artifact regeneration | código | Integrada e funcional | d876639f | usada pelo pipeline e coberta por testes |
| #69 | DSS001 editorial and storyboard review V2 | testes/CI/dados | Integrada e funcional | 40d81827 | documento, teste, CI ou dado; sem módulo do motor |
| #68 | Separate Voice Lab data consent from voice usage rights | código | Integrada, mas não homologada | 03e6a2ce | depende de provedor, aparelho ou conta real |
| #67 | docs(dss001): consolidate editorial references and storyboard audit | testes/CI/dados | Integrada e funcional | 16494ac9 | documento, teste, CI ou dado; sem módulo do motor |
| #66 | docs(roadmap): register post-MVP audiovisual tool candidates | documento | Integrada e funcional | 9fe723d2 | documento, teste, CI ou dado; sem módulo do motor |
| #65 | feat(images): validate selective Cloudflare generation | código | Integrada e funcional | 041969c3 | usada pelo pipeline e coberta por testes |
| #64 | docs(biblr): define post-MVP OpenPost adoption boundary | documento | Integrada e funcional | 47d2fe77 | documento, teste, CI ou dado; sem módulo do motor |
| #63 | Checkpoint/dss001 cloudflare preservacao | código | Integrada e funcional | ee1584b8 | usada pelo pipeline e coberta por testes |
| #62 | docs(biblr): define image budget and provider MVP plan | documento | Integrada e funcional | 6c20c3b1 | documento, teste, CI ou dado; sem módulo do motor |
| #61 | docs(biblr): record post-MVP AI media opportunities | documento | Integrada e funcional | f77561e4 | documento, teste, CI ou dado; sem módulo do motor |
| #60 | docs(biblr): register image provider strategy and Prodia evaluation | documento | Integrada e funcional | ad76f850 | documento, teste, CI ou dado; sem módulo do motor |
| #59 | docs(biblr): add 2027 portfolio execution commitments | documento | Integrada e funcional | 60777f1f | documento, teste, CI ou dado; sem módulo do motor |
| #58 | docs(biblr): document ideas adoption and bounded engineering roadmap | documento | Integrada e funcional | 960de55f | documento, teste, CI ou dado; sem módulo do motor |
| #57 | docs(mvp): prioritize production pipeline and defer Trend Intelligence | documento | Integrada e funcional | 814a089c | documento, teste, CI ou dado; sem módulo do motor |
| #56 | feat(trends): add Trend Intelligence V1 | aberta | Aberta e substituída |  | Trend Intelligence foi integrada depois por outras PRs |
| #55 | feat(research): add deterministic query expansion v1 | código | Integrada e funcional | df74fb75 | usada pelo pipeline e coberta por testes |
| #54 | feat(research): improve retrieval quality v2 | código | Integrada e funcional | 9e61afe4 | usada pelo pipeline e coberta por testes |
| #53 | feat(research): add retrieval benchmark v1 | código | Integrada, mas não homologada | 4c8d34a8 | só por comando manual, fora do pipeline |
| #52 | feat(research): improve FTS5 retrieval matching | código | Integrada e funcional | 64da3482 | usada pelo pipeline e coberta por testes |
| #51 | feat(research): integrar Research Pipeline à CLI | código | Integrada e funcional | f7c30321 | usada pelo pipeline e coberta por testes |
| #50 | feat(audio): integrate Gemini TTS and documentary mastering | código | Integrada, mas não homologada | a4768f7e | depende de provedor, aparelho ou conta real |
| #49 | feat(benchmark): compare Gemini with free OpenRouter models | testes/CI/dados | Integrada e funcional | 24ddd3d9 | documento, teste, CI ou dado; sem módulo do motor |
| #48 | docs(roadmap): add phased AI evals and governance strategy | documento | Integrada e funcional | cc915cbc | documento, teste, CI ou dado; sem módulo do motor |
| #47 | feat(editorial): hybrid documentary storyboard for DSS001 | código | Integrada e funcional | 6f252807 | usada pelo pipeline e coberta por testes |
| #46 | fix(storyboard): invalidate stale artifacts after source fix | código | Integrada e funcional | 2ce20846 | usada pelo pipeline e coberta por testes |
| #45 | fix(storyboard): preserve documentary source attribution | código | Integrada e funcional | 9bb80633 | usada pelo pipeline e coberta por testes |
| #44 | feat(editorial): quality gate documental mínimo para o DSS001 | código | Integrada e funcional | 77f5b949 | usada pelo pipeline e coberta por testes |
| #43 | chore(repo): organize repository and refresh project README | testes/CI/dados | Integrada e funcional | 0f06d025 | documento, teste, CI ou dado; sem módulo do motor |
| #42 | docs(adr): define multi-editorial architecture boundaries | documento | Integrada e funcional | 3aefbb6f | documento, teste, CI ou dado; sem módulo do motor |
| #41 | feat(governance): add payload-bound action authorization core | código | Integrada, mas não conectada | 1fcde8dc | nenhum comando nem o pipeline importa: action_authorization |
| #40 | docs(audit): update agentic gap analysis after Policy Core | documento | Integrada e funcional | b12f5fc1 | documento, teste, CI ou dado; sem módulo do motor |
| #39 | feat(governance): enforce policy at live publication boundary | código | Integrada e funcional | d922d051 | usada pelo pipeline e coberta por testes |
| #38 | docs(adr): add Human Governability and Knowledge Preservation | documento | Integrada e funcional | 161146ff | documento, teste, CI ou dado; sem módulo do motor |
| #37 | docs(architecture): separate audiovisual production from distribution | documento | Integrada e funcional | a6421b48 | documento, teste, CI ou dado; sem módulo do motor |
| #36 | test(research): validate evidence pipeline end to end | testes/CI/dados | Integrada e funcional | 2d6d03dc | documento, teste, CI ou dado; sem módulo do motor |
| #35 | chore(repository): consolidate local artifacts and OpenRouter benchmark | testes/CI/dados | Integrada e funcional | 6444c8a3 | documento, teste, CI ou dado; sem módulo do motor |
| #34 | fix(deps): include tzdata in development requirements | testes/CI/dados | Integrada e funcional | 52b53ae9 | documento, teste, CI ou dado; sem módulo do motor |
| #33 | chore(governance): consolidate repository continuity and backlog | documento | Integrada e funcional | df955f7d | documento, teste, CI ou dado; sem módulo do motor |
| #23 | docs: roadmap de evolução da inteligência do Biblr | documento | Integrada e funcional | 9f197fb6 | documento, teste, CI ou dado; sem módulo do motor |
| #22 | feat(benchmark): integrate OpenRouter and strengthen LLM retry handlingFeat/biblr v0153 openrouter | código | Integrada e funcional | 1b550a38 | usada pelo pipeline e coberta por testes |
| #21 | docs(governance): establish Biblr enterprise principles | documento | Integrada e funcional | b32ed78a | documento, teste, CI ou dado; sem módulo do motor |
| #20 | docs(strategy): establish perennial adaptive enterprise principles | documento | Integrada e funcional | fd01892c | documento, teste, CI ou dado; sem módulo do motor |
| #19 | feat(reliability): add verified SQLite backup and retention | código | Integrada, mas não homologada | 76763037 | só por comando manual, fora do pipeline |
| #18 | docs: add Biblr enterprise architecture and governance | documento | Integrada e funcional | 9e905555 | documento, teste, CI ou dado; sem módulo do motor |
| #17 | test: restore FTS5 search coverage and remove duplicate test | testes/CI/dados | Integrada e funcional | 2e9f248a | documento, teste, CI ou dado; sem módulo do motor |
| #16 | feat: add claim and citation management with integrity protection | código | Integrada e funcional | 711a981f | usada pelo pipeline e coberta por testes |
| #15 | feat: Biblr 0.4.0-B — Persistent Research Store | código | Integrada e funcional | f192d1c3 | usada pelo pipeline e coberta por testes |
| #14 | feat: add safe research ingestion and deterministic chunking | código | Integrada e funcional | b15ea219 | usada pelo pipeline e coberta por testes |
| #13 | fix: harden evidence bundle against symlink traversal | código | Integrada, mas não homologada | 6884ac54 | só por comando manual, fora do pipeline |
| #12 | feat: Biblr 0.4.0-A — versioned editorial research contracts | código | Integrada e funcional | dacc0210 | usada pelo pipeline e coberta por testes |
| #11 | docs: specify audio post-production engine | documento | Integrada e funcional | e2bc16f7 | documento, teste, CI ou dado; sem módulo do motor |
| #10 | docs: specify Biblr 0.4.0 architecture extension | documento | Integrada e funcional | 540dd553 | documento, teste, CI ou dado; sem módulo do motor |
| #9 | docs: add Biblr baseline audit | documento | Integrada e funcional | 133473b9 | documento, teste, CI ou dado; sem módulo do motor |
| #8 | Integrate Voice Lab with production pipeline | código | Integrada, mas não homologada | 02035ab6 | depende de provedor, aparelho ou conta real |
| #7 | Fix baseline configuration and validate MVP pipeline | código | Integrada e funcional | c7f693e1 | usada pelo pipeline e coberta por testes |
| #6 | Add Biblr strategic agentic evolution | documento | Integrada e funcional | bb742eb7 | documento, teste, CI ou dado; sem módulo do motor |
| #5 | Add Bloom-based cognitive framework for agents | documento | Integrada e funcional | fc75df9d | documento, teste, CI ou dado; sem módulo do motor |
| #4 | Add supervised agentic architecture and MVP roadmap | documento | Integrada e funcional | df815864 | documento, teste, CI ou dado; sem módulo do motor |
| #3 | Add official Biblr MVP development roadmap | documento | Integrada e funcional | f6bdd8bd | documento, teste, CI ou dado; sem módulo do motor |
| #2 | Clean repository structure and update Biblr to 0.3.0 | código | Integrada, mas não homologada | 788bbc07 | depende de provedor, aparelho ou conta real |
| #1 | v0.2.0: correções, pronúncia, licenças e CI | código | Integrada, mas não homologada | 4227d12c | depende de provedor, aparelho ou conta real |

# Local narration and word timing evaluation

Date: 2026-12-22

## Evidence
https://github.com/neuphonic/neutts README checked 22 Dec: Mini 1 80 MB download, Portuguese among nine languages, CPU runtime, word timing, streaming and cloning. README lists ~37M speech parameters excluding decoder; newsletter reports 47M total. Model gated via HF account and NeuTTS Open License 1.1; commercial eligibility must be reviewed, not assumed. Android latency is vendor benchmark, not desktop narration performance.
## Proposed experiment
Reuse existing TTS adapter and timing contract. Compare same Portuguese Brazilian narration corpus including biblical names, dates, long passages and emotional delivery. Measure pronunciation, blind listening quality, word alignment, real-time factor, RAM, failure rate and cost per accepted minute. Validate Windows CPU AVX2 and model terms first. Only authorized voices. Keep existing fallback and reject regressions. ICS may reuse accepted narration capability.

## Governance
CAPTURE-ONLY; priority P1 for evaluation, not implementation. Preserve active checkpoints, WIP=1, incremental budget R$0. No dependencies, credentials, downloads, paid APIs or runtime changes authorized. Before promotion, audit existing modules and open PRs; reuse existing interfaces, record gaps and baseline, obtain owner approval. Runtime tests NOT_RUN; external claims are not internal results. Record version, license, reproducible inputs, results and rollback decision. Reject if no measurable benefit or budget breach.

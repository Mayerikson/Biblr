# FITQ and low-VRAM video evaluation

Date: 2026-12-22

## Evidence and limits
Owner-supplied The AI Brief video, 17 Dec 2026: MiniMax H3 weights 37.46 GB full, 20.25 INT8, 10.98 compact, 9.26 ultra. INT8/FITQ 64.4/64.5 s; 20/4 steps 95/29 s. Simulated 4 GB and 2 GB caps on 16 GB RTX 5070 Ti, not physical low-memory cards; 15 and 9 min at different settings. Kitchen action omissions reported. CPU/RAM offload and Blackwell allocator workaround are hardware-specific. Sources: https://github.com/morrowmake/fitq (not accessible during review), https://huggingface.co/IHaBiS/MiniMax-H3-FITQ (candidate), https://www.youtube.com/watch?v=7OPGl9o2r6U. FITQ format, conversion and inference are distinct; verify mixed precision, integrity, kernels and licenses.
## Proposed experiment
Reuse current scene renderer; compare existing baseline, INT8 and FITQ on identical prompts/seeds/resolution/steps where possible. Measure peak VRAM/RAM, wall time, energy, disk, motion, prompt adherence, audio sync and failure rate. Use previews/seed selection first; no replacement until quality and cost pass. Verify real hardware compatibility, no purchase. ICS may reuse validated workflow. Candidate relationship to Biblr #314, not audited.

## Governance
CAPTURE-ONLY; priority P1 for evaluation, not implementation. Preserve active checkpoints, WIP=1, incremental budget R$0. No dependencies, credentials, downloads, paid APIs or runtime changes authorized. Before promotion, audit existing modules and open PRs; reuse existing interfaces, record gaps and baseline, obtain owner approval. Runtime tests NOT_RUN; external claims are not internal results. Record version, license, reproducible inputs, results and rollback decision. Reject if no measurable benefit or budget breach.

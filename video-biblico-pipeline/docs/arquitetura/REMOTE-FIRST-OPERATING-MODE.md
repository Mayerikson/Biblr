# Biblr — GitHub-first operating model

**Owner authorization:** 18/12/2026.
**Purpose:** continue work across conversations without asking the owner to repeat context or manually run steps that can be completed through GitHub and CI.

## 1. Source of truth

GitHub is the canonical control plane for:
- source code, tests, configuration examples and architecture decisions;
- requirements, acceptance criteria, ADRs, runbooks and handoffs;
- sanitized operational checkpoints, manifests and test evidence;
- branches, pull requests, review state, CI results and blockers;
- reproducible scripts that export local state into safe, reviewable formats.

The application remains **local-first at runtime** where media rendering or local hardware is required. GitHub-first collaboration does not mean that every render must run in GitHub Actions or that private runtime state should be made public.

## 2. Data placement rules

This repository is public. Treat every commit, branch, issue, workflow log and release asset as public.

| Data | Canonical location | Rule |
|---|---|---|
| Source, tests, docs, ADRs | Git repository | Version normally; work through branches and PRs. |
| Operational state | Sanitized JSON checkpoint | Export with the allowlist exporter; include source DB SHA-256 and integrity results. |
| CI/test evidence | GitHub Actions and PR | Link the exact run and commit; do not copy unverified results. |
| Large, rights-cleared media | Release/approved artifact storage | Store hashes, size, provenance and rights record; avoid Git history. |
| Raw SQLite runtime database | Owner's local workspace or approved private storage | **Never commit to this public repository.** It contains mutable state, local paths and cached model content. |
| .env, tokens, API keys, account exports | Secret store / owner-controlled local secret storage | Never commit, paste into issues, or expose in workflow logs. |
| Unreviewed or rights-unclear generated media | Quarantined local workspace | Do not distribute or publish. |

Do not use Git LFS, public release assets or another storage service as an automatic workaround. First verify repository visibility, file rights, privacy, retention and zero-cost constraints. If a binary cannot be safely transferred through the available connected tools, mark it BLOCKED_LOCAL_ASSET_REQUIRED; do not pretend it was uploaded or inspected.

## 3. SQLite checkpoint export

Use the versioned exporter:

~~~cmd
cd video-biblico-pipeline
python scripts\export_operational_checkpoint.py --db workspace\estado.sqlite3 --output docs\checkpoints\CURRENT-OPERATIONAL-CHECKPOINT.json
~~~

The exporter:
- opens the source database with SQLite mode=ro;
- runs integrity_check and foreign_key_check;
- records source file size and SHA-256;
- exports only allowlisted operational facts, including public current Trends titles and aggregate Alerts readiness;\n- never exports private Alerts feed URLs, labels or entry titles;
- excludes local filesystem paths, raw event payloads, LLM cache prompts/responses, source excerpts/URLs, credentials and environment variables;
- never modifies or replaces the source database.

Review the generated JSON before committing it. The current historical snapshot is docs/checkpoints/DSS001-operational-checkpoint-2026-12-18.json. It is an operational summary, not a substitute for the original database or media files.

## 4. Autonomous execution contract

The owner's standing authorization covers non-cost engineering work within the approved roadmap:
1. inspect the current repository, branches, PRs, issues and CI before acting;
2. create focused branches; implement code/docs/tests; commit and push;
3. open/update PRs, run CI, inspect failing logs and fix in-scope defects;
4. update the current checkpoint and handoff in the same delivery;
5. merge an in-scope PR only when its acceptance criteria are met, required CI is green, no unresolved review/blocking dependency remains, and the merge introduces no external side effect.

No direct development commits to main.

Separate owner approval remains required for:
- paid calls, new recurring expenses or a non-zero incremental budget;
- live provider activation, deployment, account/permission changes or credential provisioning;
- external publication, distribution, purchases or financial transactions;
- changes to editorial/rights/security gates, destructive migrations or scope pivots;
- use of media whose rights or provenance are not verified;
- decisions explicitly reserved for human editorial, theological or commercial judgment.

If a decision is not covered by the standing authorization, stop at a documented proposal/PR and ask one precise question.

## 5. Mandatory checkpoint format

At every meaningful milestone, update BIBLR_AI_HANDOFF.md, this application's HANDOFF.md, and the relevant checkpoint. Record:

- **As of:** timestamp and timezone.
- **Repository / branch / PR:** exact identifiers.
- **HEAD:** full commit SHA.
- **CI:** exact run IDs, conclusion and tested SHA.
- **Objective:** one active delivery and its acceptance gate.
- **Completed:** evidence-backed facts only.
- **Pending:** NOT_RUN, BLOCKED, REVIEW_REQUIRED or UNKNOWN as appropriate.
- **Next action:** one concrete action, with owner/agent responsibility.
- **Dependencies:** exact missing token, account, file, approval or external service; never include the secret itself.
- **Cost and rights:** measured, estimated, confirmed or unknown—never conflate them.
- **Resume instruction:** the exact file and section to read first.

A checkpoint is not a claim that the work is complete. It is a durable restart point.

## 6. Session/token failure recovery

If a conversation expires, a connector token is unavailable, a local asset cannot be reached, or a tool call fails:
1. preserve the last confirmed commit and CI run;
2. write a BLOCKED note with the exact missing capability and the last successful operation;
3. leave the branch/PR intact; do not reset, recreate or re-audit completed work;
4. resume from the recorded Next action after access returns;
5. request only the missing access or decision—not the full project context again.

## 7. New-session prompt

> Continue Biblr from GitHub. Read BIBLR_AI_HANDOFF.md, video-biblico-pipeline/HANDOFF.md, and video-biblico-pipeline/docs/checkpoints/ first. Verify the live main SHA, active PRs and CI. Do not redo completed audits. Use the GitHub-first operating model, execute all already-authorized non-cost work autonomously, and update the checkpoint/handoff after each milestone. Ask me only for a specific missing credential, local asset, external access or reserved decision. Never expose secrets, spend money, switch providers, deploy or publish without the required separate authorization.

## 8. Current Biblr sequencing

- PR #165 is merged; the MVP 1 illustrated proof is frozen.
- The current product direction is Biblr Motion / MVP 2; do not resume the 27-scene DSS001 documentary path.
- AVP PR #39 remains the portfolio WIP reconciliation dependency.
- After that reconciliation, execute M2-01 from the approved plan, then M2-02 and the isolated M2-03 motion proof.
- The uploaded SQLite checkpoint records the DSS001 sample state; it does not prove rights clearance, commercial readiness, visual inspection or completion of the MVP 2 pilot.

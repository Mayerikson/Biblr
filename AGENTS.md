# Portfolio Agent Preflight — Biblr

This repository is governed by the portfolio-wide execution policy maintained in AI Venture Powerhouse.

Before starting any work, read:
- https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/active-delivery.yml
- https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/EXECUTION_BOARD.md
- https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md
- This repository's README.md and the canonical Biblr roadmap/handoff.

## Current portfolio constraint

Portfolio WIP limit is one principal delivery. The current principal delivery is read from the canonical AVP YAML. This file does not repeat it, so the two cannot disagree. Earlier statements here naming a specific delivery are superseded.

Preserve Biblr's roadmap, code, evidence and current project state. Proceed only within the active Founder-approved delivery; do not start unrelated work or expand scope.

Urgent production incidents, data loss/corruption, security incidents or immediate legal/compliance risks must be escalated.

## Say what is about to expire

Before any task, run `python scripts/prazos.py` in the AVP and open your first reply with any deadline it shows. The Founder does not keep dates in his head. If you cannot open the AVP, say so and go on.

## Any request for a video starts with the numbers

When the Founder asks for a video, in any words, first run `python scripts/proximo_video.py` in the AVP and follow what it prints: the channel's numbers already chose the remedy for this script. Never ask him for a recipe, a letter or a text to paste. If you cannot open the AVP, say so and stop.

## Every video needs its record (ficha)

Mandatory for every video of every MVP, channel, tool and agent, whether made by an engine, Antares, Kaggle or by hand:

- Next to the finished video, create `ficha.json` with `python scripts/ficha_video.py criar`. A video without a valid one is not delivered to the Founder. Guide: `video-biblico-pipeline/docs/FICHA-DO-VIDEO.md`.
- When the Founder gives a score or complaint, or a result is read, record it with `anotar`. Never invent a value; unknown stays null.
- Every workflow that handles video creates and delivers the record. CI fails otherwise.

## MVP7: notes per video, final report and Antares

- For every MVP7 video, record what `video-biblico-pipeline/docs/mvp7/MVP7-PRODUCT-SCOPE.md` asks for under "Registro por vídeo e relatório final". When MVP7 closes, write the final report described there without waiting for another request.
- Never commit Antares files. This repository is public. `.gitignore` covers its folders; do not force-add them.
- The order of work is `video-biblico-pipeline/docs/produto/ROTEIRO.md`: one step at a time. A new idea goes to the AVP bank and is read only at the review that closes a step.
- **Reminders, mandatory at task start:** read "Lembretes por passo" in that ROTEIRO, and tell the Founder, in one line each, which ones apply to this task and why. If none apply, say so. Check them again before closing the task. Do not wait for him to ask or to paste a prompt. A reminder never starts work or changes the order.
- **The AVP repository is private since 2026-12-31.** If you cannot open it, say so at once and ask the Founder to add it to the session. Do not guess its rules or state.
- The product has four parts, each with its own conversation and files: MVP7 engine, MVP11 radar, MVP12 package, MVP13 publishing and results. Before any of them, read `video-biblico-pipeline/docs/produto/README.md` and that part's scope. Change only that part's files.
- Before any MVP7 task, read `video-biblico-pipeline/docs/mvp7/ORDEM-DE-EXECUCAO.md`. Work on one numbered task at a time, in order, and do not repeat its audit. After two attempts without improvement, stop and ask the Founder.

## One chat, one task (Founder rule of 2027-01-02, FD-063)

Rereading long chats is the largest measured cost. Apply this on your own, without waiting to be asked:

- Open by naming the single task and what "done" looks like. Read only what it needs.
- **Off-topic request:** do not research, open files or build. Say "Isto não faz parte desta tarefa", give a ready prompt of up to 10 lines for a new chat, and add: "Se quiser aqui mesmo, digite EXCEÇÃO." Corrections, scores, approvals, doubts about the task, and questions answerable in one sentence are on topic.
- **Always guide the next step:** end each answer with what to do now and the ready prompt for it. Say MESMA ABA when it is the same task and the chat is still short; say ABA NOVA when the task changed, finished or the chat got long or was compacted, and say why in one sentence.
- **Task finished:** say "ACABOU", give the result, where to open the next chat (tool, model, effort) and the ready prompt for the next step, then stop. If the chat was compacted, close at the next safe point.
- **Exceptions:** the Founder says EXCEÇÃO or clearly asks to treat it here (that subject only); an open problem of the same task; a cross-project audit he asked for; urgency (wrong publication, data loss, security, billing).
- Memory between chats is GitHub, not the chat. Full text: `portfolio/REGRA-DE-CONVERSA.md` in the AVP.

## Instructions to the Founder

- **Every instruction to the Founder is a work order he can follow alone, on the cheapest tool that does the job** (Founder request of 2026-12-30). In plain Portuguese, give:
  1. **Onde abrir:** the exact place (folder, site, Claude, GPT, other tool) and whether an AI is needed at all.
  2. **O que fazer:** numbered clicks. If he must type or decide something, say the exact word before he starts, for example "digite APROVO".
  3. **Prompt pronto:** only when an AI is needed, one prompt per tool, written for that tool and self-contained, with the files to attach.
  4. **Por que esta ferramenta:** choose in this order: a button or script without AI; a free tool; a smaller or included model; the strongest model only when the others fail the quality bar. Confirm that a free tool is free and works today before recommending it.
  5. **Como sei que terminou:** what appears on screen and what to bring back.

  Start every instruction with ABA NOVA, MESMA ABA or SEM IA, and say why in one sentence. Also name ONDE before building or giving a prompt, always the cheapest place that works: SEM IA, DUET, CHATGPT, CHAT DO CLAUDE, COWORK, CLAUDE CODE or CODEX. When a task ends, the subject changes or the chat was compacted, tell him to open a new chat and give the text to paste. Prefer a fresh chat with a short handoff over a long one: rereading the conversation is most of the usage measured so far. Record in "Uso da IA" which tool was used, so the savings can be compared.

## Required preflight and handoff

At task start, report active delivery ID/status, classify the request as IN-SCOPE, CAPTURE-ONLY, URGENT-EXCEPTION or OWNER-REPRIORITIZATION, and name exactly one next action.

Capture future ideas centrally without implementation. Only the Founder can reprioritize. If the central state conflicts with local project documentation, preserve both and request reconciliation; do not silently rewrite the roadmap.

Every cycle follows `video-biblico-pipeline/docs/DEVELOPMENT-CYCLE.md`, including transversal evidence, evaluation and decisions.

## Close every task with the Founder's report

Do it without waiting to be asked, in plain Portuguese, one line each: resultado com link; nota do Founder ou "sem nota" e o pior defeito; o que aprendemos; o que não funcionou e não repetir; uso da IA lido de uma ferramenta, com o retrabalho, ou "NÃO MEDIDO", sem estimar; onde reaproveitar; um próximo passo. Save it in the video `ficha.json`, the handoff or the pull request. Full rule: [AVP AGENTS.md](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/AGENTS.md).

At session end, update the relevant Biblr handoff with changes, commits, tests, evidence, limitations, approvals and exactly one next action. Update the central YAML only when portfolio state actually changes and regenerate the central board.

This file is agent guidance, not a security boundary. Follow branch protection, required checks and explicit owner approvals.

## GEL V1.0 — Entry and exceptions
Before any mutation, including direct repository entry, apply the current [AVP Focus Lock](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md) entry and exception rules. Resolve canonical SHA, current authorization, WIP, scope, target checkpoint, classification and exactly one next action. Read-only inspection remains permitted within access and confidentiality limits. If authority is unavailable or contradictory, stop mutations and escalate. Direct entry with successful preflight needs no exception. Genuine exceptions require mandatory justification/comment, evidence, risk, alternatives, scope, resource ceiling, explicit Founder approval reference, expiry, result and reconciliation in existing records. No automatic spend, merge or priority change. Use [COMECE POR AQUI](https://github.com/Mayerikson/ai-venture-powerhouse#readme) and [Session Continuity](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/SESSION-CONTINUITY-PROTOCOL.md) for exact portable next prompts; if persistence is not authorized or available, report NOT_PERSISTED. A prompt is not authority. This is procedural guidance, not technical enforcement.

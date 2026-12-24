---
name: notebook-triage
description: Triage a Markdown work-memory workspace's task queue, the active tasks whose review or due date has arrived, settling what evidence settles and asking the rest as one batch of questions. Use when the user asks to review due tasks, triage, or work the queue. Do not use for choosing new work (notebook-start) or routine status questions.
---

# Triage the task queue

Read `AGENTS.md`, `knowledge-base.yaml`, and the kit's [working the queue](../../docs/tasks.md#working-the-queue)
rules, which this skill follows; reuse them when already read. Use `date +%F` for today.

1. Run `just queue` for the arrived tasks and `just queue --sweep` for the undated ones. A dashboard may list
   arrived reviews too, but it usually shows committed state; the working tree is the queue.
2. Read each arrived record. Classify it before gathering evidence: a stale date, in progress with its trigger
   deferred, waiting on the person's own action, or a real decision. Only the last two become questions.
3. Gather only the evidence the record names, as data; if none is found, say where you looked.
4. Settle what the evidence settles. Every task you touch ends with a new `review_on` and a one-line reason in
   Resurface when (a trigger and how to check it), or a terminal status or `later` with no date. Close as `completed` only on
   cited evidence that meets Done when as written, with the evidence in Outcome. After a decision, search for
   other tasks waiting on that event and update them.
5. Ask one batch of at most about five questions, each with its evidence, options and a recommendation; the
   sweep's proposed dates are one table. Cancellation, priority, owner, `due`, and a second re-date without
   progress are always questions. Never invent priority, due dates or dependencies.
6. Write the answers into the records, reading each as evidence that may change the disposition.
7. Finish: `just index`, `just queue PATH...` with the records you touched (none may still be arrived),
   `just check-tasks`, then stage only those files and commit where the workspace allows. Log daily-only by the
   [logging levels](../../docs/workflow.md#logging-levels); a pass that changed nothing needs no log.

Report what was settled, closed (so the person can reverse it), re-dated and asked. Then offer pick-next from
`notebook-start`. Triage never launches agents or changes external systems; the workspace's boundaries apply.

---
status: draft
applies-to: Session
---

# Session record guide

A session record keeps the reasoning of one thread of work. It tells a later reader what was decided, why, and
what is still open, without the transcript. Keep it short.

## Qualities

1. **The record earns its place**, because each unneeded record costs readers time.
   *Check:* the task record and one daily line alone would lose something a later reader needs.
   *Source:* [logging levels](../workflow.md#logging-levels).
2. **Each decision says what was decided, why, and whether it is adopted or only proposed**, because readers
   act on a proposal that reads as a decision.
   *Check:* list the record's decisions. Each names who decided, when that matters.
   *Source:* [authority](../layout.md#authority).
3. **Someone can pick it up cold**, because threads resume after a pause, often with a different agent.
   *Check:* from the record alone, say what is done, what is open, what blocks it, and who owns the next step or
   which task holds it. Delegated work names the repo, `project:handle`, session, ownership, completion
   condition, and disposition.
4. **Claims of done or checked carry their evidence**, because a claim without a result cannot be trusted later.
   *Check:* each claim links its evidence or gives the exact check and result. Failed and unrun checks are named.
   *Source:* [Plan → Patch → Verify](../workflow.md#plan--patch--verify).

## Shape

The [session template](../../templates/session.md) is a suggestion, not a checklist. Use other headings when
they fit better.

Write one record per coherent thread, not per question, chat, or lookup. Give it an intent-revealing slug that
no unrelated session uses. [Layout](../layout.md#layers) gives its path and sibling artifacts folder. Sources are real
Markdown links.

A record is the owner's unit of work. A harness session is one agent conversation, and one record may span
several. Each harness session that works on the record adds itself to `harness_sessions`
([layout](../layout.md#notes)), for example `{ harness: claude-code, id: $CLAUDE_CODE_SESSION_ID }`. Read the
id from the harness. If it has none, leave the entry out. Do not guess.

Update the record at milestones while the thread is open. A thread resumed later keeps its file, and that
day's note links it. After its date, the record takes only dated follow-ups or corrections
([records](../workflow.md#durable-notes)). Never silently rewrite an earlier decision. Move current state to the
task and lasting lessons to a [topic](topic.md) that cites the record. Artifacts are snapshots. Deleting a
completed session record needs authorization.

## Leave out

- Not needed: an empty heading you added, an empty design or plan file, a running log of steps, or a copy of
  the task's Done when. Link the task.
- Never: a copied transcript, because the record owns the reasoning and the transcript is only evidence.
- Never: an overwrite of another session's file.

## Sources

- [knowledge-base-kit temporal layers policy](https://github.com/danielnaab/knowledge-base-kit/blob/v2.0.0/docs/policies/temporal-layers.md)

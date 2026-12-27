---
status: draft
applies-to: Session
---

# Session record guide

A session record keeps the reasoning of one thread of work, so a later reader, the owner or an agent picking
the thread up, learns what was decided, why, and what is still open, without the transcript. Smaller is better: a short
record a reader finishes beats a full one they skim.

## Qualities

1. **The record earns its place**, because a needless record costs every later reader time.
   *Check:* the task record plus one daily line would lose something a later reader needs.
   *Source:* [logging levels](../workflow.md#logging-levels).
2. **Each decision says what was decided and why, and whether it is adopted or only proposed**, because a
   proposal read as a decision gets acted on.
   *Check:* read the record and list its decisions; each names who decided where that matters.
   *Source:* [authority](../layout.md#authority).
3. **Someone can pick it up cold**, because threads resume after a pause, often with a different agent.
   *Check:* from the record alone, say what is done, what is open, what blocks it, and who owns the next step, or
   which task holds it. Delegated work names the repo, `project:handle`, session, ownership, completion
   condition, and disposition.
4. **Claims of done or checked carry their evidence**, because "verified" without a result cannot be trusted later.
   *Check:* each such claim links its evidence or gives the exact check and result; failed and unrun checks are named.
   *Source:* [Plan → Patch → Verify](../workflow.md#plan--patch--verify).

## Shape

The [session template](../../templates/session.md) is a suggestion, not a checklist: use other headings when they
fit the thread better (rounds, findings, answers). Write one record per coherent thread, not per question, chat,
or lookup, and give it an intent-revealing slug that does not collide with an unrelated session. Its path and
sibling artifacts folder are in [layout](../layout.md#layers). Sources are real Markdown links.

A record is the owner's unit of work; a harness session (one agent conversation) is the tool's, and one record
may span several. Each harness session that works on the record adds itself to `harness_sessions`
([layout](../layout.md#notes)), such as `{ harness: claude-code, id: $CLAUDE_CODE_SESSION_ID }`. Read the id
from the harness; if it exposes none, leave it out rather than guess.

A session record is a dated record. Update it at milestones while the thread is open. A thread resumed on
another date keeps its file and is linked from that day's note; a later date only adds dated follow-ups or
corrections, and never silently rewrites an earlier decision ([records](../workflow.md#durable-notes)). Current
state moves to the task, lasting lessons to a [topic](topic.md) that cites the record. Artifacts are snapshots.
Deleting a completed session record needs authorization.

## Leave out

- Not needed: a heading you added with nothing under it, an empty design or plan file, a running log of steps,
  a copy of the task's Done when (link the task).
- Never: the transcript copied in, because the record owns the reasoning and the transcript is only evidence;
  an overwrite of another session's file.

## Sources

- [knowledge-base-kit temporal layers policy](https://github.com/danielnaab/knowledge-base-kit/blob/v2.0.0/docs/policies/temporal-layers.md)

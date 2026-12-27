---
status: draft
applies-to: Topic
---

# Topic guide

A topic is a wiki page that says what is true now about one subject, for someone about to decide or act. It
interprets: it cites where its claims came from and says how fresh they are. Unlike a record, it is kept current.

## Qualities

1. **Important claims trace to a source**, because an unsourced claim cannot be checked when it starts to look wrong.
   *Check:* each claim a reader would act on has a footnote or Sources link that supports it; `just check-kb`
   checks that provenance is present, not that it fits.
   *Source:* [knowledge-base-kit provenance policy](https://github.com/danielnaab/knowledge-base-kit/blob/v2.0.0/docs/policies/provenance.md).
2. **It says how fresh it is**, because a reader acts on a page they believe is current.
   *Check:* `status` is set, and `stable` means reviewed and aligned with its sources; a page about something
   time-bound sets `stale_after` or states its freshness limit.
   *Source:* [knowledge-base-kit lifecycle policy](https://github.com/danielnaab/knowledge-base-kit/blob/v2.0.0/docs/policies/lifecycle.md).
3. **Adopted and proposed are told apart, and authority is named**, because a page that blurs them turns a
   suggestion into policy.
   *Check:* each proposal reads as one; where code, configuration, or an original source decides, the page links it.
   *Source:* [authority](../layout.md#authority).
4. **Each fact has one home**, because copies drift.
   *Check:* the page links tasks, records, and other pages rather than restating them; no second page covers
   the same subject.
   *Source:* [write once, link elsewhere](../workflow.md#persistence-and-checkpoints).

## Shape

The [wiki template](../../templates/wiki.md) is a suggestion, not a checklist: frontmatter, the synthesis, then
Sources. The page is named by its title, with no `title` field or `#` heading repeating the name
([naming](../layout.md#naming)). A note created empty from an Obsidian link gets this frontmatter when it is
next touched.

## Leave out

- Not needed: a heading per possible aspect, the history of how understanding changed (git and the cited
  records keep it).
- Never: a transient task list copied in, because it is stale by the next status change.

## When to revisit

Update the page in place, or mark it outdated until you can, when:

- a source it cites changes, or new evidence contradicts it;
- its `stale_after` date passes;
- a newer decision on its subject is recorded.

## Sources

- [Work-memory workflow: durable notes](../workflow.md#durable-notes)

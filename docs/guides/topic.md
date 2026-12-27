---
status: draft
applies-to: Topic
---

# Topic guide

A topic is a wiki page that says what is true now about one subject, for someone about to decide or act. It
is kept current.

## Qualities

1. **Important claims trace to a source**, because an unsourced claim cannot be checked when it starts to look wrong.
   *Check:* each claim a reader would act on has a supporting footnote or Sources link. `just check-kb` checks
   only that provenance is present.
   *Source:* [knowledge-base-kit provenance policy](https://github.com/danielnaab/knowledge-base-kit/blob/v2.0.0/docs/policies/provenance.md).
2. **It says how fresh it is**, because a reader acts on a page they believe is current.
   *Check:* `status`, freshness limits, and `stale_after` follow the [durable-notes rules](../workflow.md#durable-notes).
   *Source:* [knowledge-base-kit lifecycle policy](https://github.com/danielnaab/knowledge-base-kit/blob/v2.0.0/docs/policies/lifecycle.md).
3. **Adopted and proposed are told apart, and authority is named**, because readers take an unmarked proposal as policy.
   *Check:* each proposal reads as one. When code, configuration, or an original source decides, the page links it.
   *Source:* [authority](../layout.md#authority).
4. **Each fact has one home**, because copies drift.
   *Check:* the page links tasks, records, and other pages instead of restating them. No second page covers the
   same subject.
   *Source:* [write once, link elsewhere](../workflow.md#persistence-and-checkpoints).

## Shape

The [wiki template](../../templates/wiki.md) is a suggestion, not a checklist. The page is named by its title,
and no `title` field or `#` heading repeats the name ([naming](../layout.md#naming)). A note created empty from
an Obsidian link gets the template's frontmatter at its next edit.

## Leave out

- Not needed: a heading for every aspect, or the history of how understanding changed. Git and the cited
  records keep it.
- Never: a copied task list, because it is stale at the next status change.

## When to revisit

[Update the page in place, or mark it outdated](../workflow.md#durable-notes) until you can, when:

- a source it cites changes, or new evidence contradicts it;
- its `stale_after` date passes;
- a newer decision on its subject is recorded.

## Sources

- [Work-memory workflow: durable notes](../workflow.md#durable-notes)

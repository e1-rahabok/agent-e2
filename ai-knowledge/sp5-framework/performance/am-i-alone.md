# Am I alone: reading the siblings

## Definition
- A sibling is another child of the same parent, of the same object type. The step "Am I alone?" of a flow names the counter, the siblings, the hand-offs and the settings of its object, and links this file for the reading.
- Name the counter and the object in every sentence: VM CPU Ready of the VMs of one ESXi host, never "high" alone.
- Window: the last 2 hours up to now, or of a finished slow period, at the 5-minute points. A sibling is affected at a point when the counter is above the first level of its row. Leave out an idle sibling (green at every point, consumption low); a blocked one counts. Read each parent apart. No background rate is taken: many siblings with a high counter is never normal.

## The group test
- Siblings that take turns count: a different VM above the first level at each point of an hour makes 12 affected VMs, and the parent is their cause.
- Weigh three things together, with no cut value:
  - persistence: at how many points at least one other sibling is affected; a parent problem fills most, noise a few;
  - spread: how many different siblings, and what share of that parent's siblings;
  - depth: how far above the first level; second level or worse counts more.
- Then look for what the affected siblings share: a parent, then a setting a cause step reads, then the start time. A share alone decides nothing.
- Place the case among these, VM CPU Ready on one ESXi host, and take the nearest reading; a case that fits none is weak:
  - 1 of 60 VMs, 1 point of 24: alone.
  - 12 of 60, one at a time, 12 of 12 points: strong, shared parent.
  - 4 of 5 for the whole 2 hours: strong. 3 of 5: weak group.
  - 3 of 60, 1 point each, apart: alone; at second level or worse: weak.
  - 30 of 60 together for the whole 2 hours: most siblings. For 20 minutes only: strong, shared parent; the host flow checks for a spike.
  - 2 of 1,000 on one cluster, other hosts and pools: alone.

## The six readings
- Alone: no hand-off. The own cause runs.
- Weak group, outlier in a group (this object clearly worse): the parent's flow opens, and the own cause runs too.
- Group with a shared parent: the parent's flow opens. The own cause runs when it finds no cause, or one that does not explain this object.
- Group with a shared setting, no shared parent: no hand-off. The own cause runs and reads the setting on the affected siblings too.
- Most siblings: the parent's flow opens. The own cause runs only when it finds no cause.
- If the parent's flow opened this flow, use its result and do not open it again. Alone does not clear the parent: its limit, shares or placement can hit one child.

## Metadata
```yaml
id: sp5-framework/performance/am-i-alone
retriever_guide: how-it-works
scope: sp5-framework
technology:
- cpu
- memory
- storage
- network
pillar:
- performance
product:
- vsphere
internal_derive: []
related: []
source:
  document: Knowledge base
  path: 'Performance Management > Troubleshooting flows > Am I alone'
corrections: []
review_notes: []
status: draft
```

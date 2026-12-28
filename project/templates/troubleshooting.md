# <Symptom: what is down or slow, on which object>

<!-- Troubleshooting always has object(s) as context. Two types only: the object(s) is down (availability troubleshooting, which focuses on logs), or the object(s) is slow (performance troubleshooting, which focuses on metrics). -->

<!-- Sections: Symptom, Flow, Checks, Misconceptions, then Metadata (R-E2-093). A step has no `Reason:` or `Example:` line; the theory is in the file it links (R-E2-101). No Order rationale and no Interpretation: the model reads the whole file, and a second statement of a step can go stale. -->

<!-- A Level 2 flow of an object follows the standard of project/knowledge-rules/flow-standard.md, which owns the order of its steps. The same page states what an arrow and a step number mean, for Level 2 and Level 3. -->

## Symptom
- What is observed, on which object. The known problem that starts it: a user complaint, an alert, or a failed health check step.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 <metric>"]
    S12["1.2 <metric>"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 <setting>"]
    S22["2.2 <metric>"]
  end
  S12 -->|above its limit| Cause
  S22 -->|busy| S221["2.2.1 <follow-up>"]
```
![<what the author's diagram shows>](../../images/<name>.png)

## Checks
Steps of one phase, such as 2.1 and 2.2, are independent: do them together. A longer number is a follow-up: 2.2.1 follows 2.2 only.

### 1. Problem

1.1 <Metric> (<object>).
   - Read <metric> in the slow period. The limit is the row <row> of <catalog file>.
   - See `<file that explains why this step finds the cause>`.

1.2 <Metric> (<object>).
   - If <metric> is above the limit, → phase 2.
   - If <metric> is not above the limit, <what that proves>.

### 2. Cause
Do this phase only when <name of step 1.2> is above its limit.

2.1 <Setting> (<object>).
   - Read <setting>.

2.2 <Metric> (<object>).
   - If <metric> is busy, → step 2.2.1.

2.2.1 <Follow-up> (<object>).
   - Do this step only when <name of step 2.2> is busy.

<!-- Performance troubleshooting: contention first, then consumption, then context (the Triple See Method; context is typically configuration). Availability troubleshooting: the availability order of [`project/knowledge-rules/flows.md`](../knowledge-rules/flows.md). -->

<!-- A Level 3 flow (a technology flow, <object> <technology> slow) ends with one line, after its last step:
Return to the parent flow: [`<Level 2 flow id>`](<relative path>), the <Level 2 title> flow. Continue there at <step name>, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.
No box in the chart, no Stop box (R-E2-068). -->

## Misconceptions
- Wrong choice of step or reading of the flow → correct choice. Only a line that fixes a wrong step choice in this flow. A line about one metric goes in that metric's file.

## Metadata
```yaml
id: vsphere/technology/<technology>/troubleshooting/<slug>   # no troubleshooting/ folder while it would hold 1 file
retriever_guide: troubleshooting
scope: vsphere
technology: [cpu]
pillar: [performance]
product: [vsphere]
object: [VirtualMachine]
internal_derive: []                # ids of concept and metric files the checks rely on
related: []
images:  # one entry per image linked in the body; omit when none
  - path: ../../images/<name>.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['<metric name>']   # and/or topic: '<concept>'
    image_type: timeline         # diagram, table, timeline, distribution, scatter, screenshot
    sample: '<optional: fleet size and period>'
source:
  document: <document name, version, revision>
  path: <heading path and pages>
corrections: []
review_notes: []
status: draft
```

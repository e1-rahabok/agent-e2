# <Symptom: what is down or slow, on which object>

<!-- A Level 2 flow of an object follows the standard of project/knowledge-rules/flow-standard.md: a Problem group of metric steps, then the causes with alerts first, then the same closing steps. -->

## Symptom
- What is observed, on which object. The known problem that starts it: a user complaint, an alert, or a failed health check step.

## Flow
```mermaid
flowchart TD
  S1[1. <metric> above <threshold>?] -->|yes| S2[2. <next check>]
  S1 -->|no| S4[4. <next check>]
```
![<what the author's diagram shows>](../../images/<name>.png)

## Checks, in order
1. <Metric> (<object>).
   - Read <metric> in the slow period. The limit is the row <row> of <catalog file>.
   - If <metric> is above the limit, → step 2.
   - If <metric> is not above the limit, → step 4.
   - Reason: <why this step finds the cause>.
2. Performance troubleshooting: contention first, then consumption, then context (the Triple See Method; context is typically configuration). Availability troubleshooting: the availability order of [`project/knowledge-rules/flows.md`](../knowledge-rules/flows.md).

<!-- A Level 3 flow (a technology flow, <object> <technology> slow) ends with one line, after its last step:
Return to the parent flow: [`<Level 2 flow id>`](<relative path>), the <Level 2 title> flow. Continue there at <step name>, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.
No box in the chart, no Stop box (R-E2-068). -->

## Order rationale
- <Reason for each step's position.>

## Interpretation
- Value pattern → meaning → next check.

## Misconceptions
- Wrong conclusion → correct conclusion.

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

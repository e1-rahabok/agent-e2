# <Symptom: object and what is wrong>

<!-- Troubleshooting always has object(s) as context. Two types only: the object(s) is down (availability troubleshooting, which focuses on logs), or the object(s) is slow (performance troubleshooting, which focuses on metrics). -->

<!-- Sections: Symptom, Flow, Checks, then Metadata (R-E2-093). No Misconceptions: a wrong belief is a line of the knowledge file that owns the fact, with its `up_front` marker (R-E2-102). A step has no `Reason:` or `Example:` line; the theory is in the file it links (R-E2-101). No Order rationale and no Interpretation: the model reads the whole file, and a second statement of a step can go stale. -->

<!-- A Level 2 flow of an object follows the standard of project/knowledge-rules/flow-standard.md, which owns the order of its steps. The same page states what an arrow and a step number mean, for Level 2 and Level 3. -->

## Symptom
- What is observed, on which object. The known problem that starts it: a user complaint, an alert, or a failed health check step.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 <metric>"]
    S12["1.2 <metric>"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 <setting>"]
    S32["3.2 <metric>"]
  end
  S11 -->|speed effect of the parent| Alone
  S12 -->|above its limit| Alone
  S21 -->|a group with a shared parent, an outlier in a group, a weak group, or most siblings| TP(["Next object: <parent> <technology> slow"])
  S21 -->|alone, a shared setting, or an outlier: the own cause| Cause
  S32 -->|busy| S321["3.2.1 <follow-up>"]
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/<parent flow id>.md" "<parent> <technology> slow" _blank
  class TP detail
```
![<what the author's diagram shows>](../../images/<name>.png)

## Checks
Steps of one phase, such as 3.1 and 3.2, are independent: do them together. A longer number is a follow-up: 3.2.1 follows 3.2 only.

### 1. Problem

1.1 <Metric> (<object>).
   - Read <metric> in the slow period. The limit is the row <row> of <catalog file>.
   - See `<file that explains why this step finds the cause>`.

1.2 <Metric> (<object>).
   - If <metric> is above the limit, → phase 2.
   - If <metric> is not above the limit, <what that proves>.

<!-- "Am I alone?" is asked once, for every counter of the problem phase (R-E2-103; flow-standard.md, rule 8).
- It follows a confirmed problem. Whether this object has a problem does not depend on its siblings, so the check is not part of the problem phase.
- Level 3 flow: the check is the only step of its own phase, named "Am I alone?" like its step (the heading below is a placeholder, because the style check flags a question), between the problem and the cause. Its first line: "Do this phase only when <name of step 1.1> or <name of step 1.2> finds <a contention or speed effect>." Every problem step that finds one has an arrow to the phase. A consumption, size or placement finding has none: a parent never raises the consumption of its children.
- Level 2 flow: the check is step 3.1, the first step of the cause phase. The phase keeps the line "Do this phase in every case."
- Windows slow and Linux slow start from a complaint: the check is a follow-up of the step that measures the complaint.
- Counters of the check: a wait, a latency, a drop, an error, a balloon, the speed of a host. Consumption, size and placement of this object are not.
- Several parents (a VM has a host, a pool, a datastore and a port group): one line and one arrow for each parent of this technology.
- The parent's flow reads the same counter. If it does not, add the reading there in the same change.
- Leave the step out when the object has no parent, the object is a group, or the technology flows of this flow ask. -->

### 2. <Phase named like the step>
Do this phase only when <name of step 1.1> or <name of step 1.2> finds <a contention or speed effect that the <parent> can cause>.

2.1 Am I alone? (<object>).
   - Read each counter that is not green on the siblings: the other <objects> of the same <parent>, over the same period, against the same row. Leave out an idle sibling: its counter is green and its consumption is low. A sibling with a counter that is not green and low consumption can be blocked, so it counts.
   - Place each sibling and this <object> on the levels of the row. In a set of more than five, most siblings are affected when more than half of those that count are above the first level. In a large set the concentration decides the group. Below that, the affected siblings are a group when more of them are affected than the background gives by chance on a normal day, they sit under one <parent> or share one setting, and they start in the same window. A share alone defines no group.
   - A set of up to five siblings is small, whatever share is affected: say so. With a shared <parent>, open the <parent> flow and also look for the own cause. With a shared setting only, go to phase 3.
   - If a group sits under one <parent>, or most siblings are affected, or this <object> is an outlier in a group, → `<parent flow id>`, the <parent> <technology> slow flow. If that flow opened this one, use its result and do not open it again.
   - If the affected siblings share a setting that a cause step reads, → phase 3, and read that setting on the affected siblings too.
   - If this <object> is alone, or the <parent> flow found no cause, or the <parent> flow does not explain the level of this <object>, → phase 3. Alone does not clear the <parent>.

### 3. Cause
Do this phase only when Am I alone? leaves a cause in this <object>.

3.1 <Setting> (<object>).
   - Read <setting>.

3.2 <Metric> (<object>).
   - If <metric> is busy, → step 3.2.1.

3.2.1 <Follow-up> (<object>).
   - Do this step only when <name of step 3.2> is busy.

<!-- Performance troubleshooting: contention first, then consumption, then context (the Triple See Method; context is typically configuration). Availability troubleshooting: the availability order of [`project/knowledge-rules/flows.md`](../knowledge-rules/flows.md). -->

<!-- A Level 3 flow (a technology flow, <object> <technology> slow) ends with one line, after its last step:
Return to the parent flow: [`<Level 2 flow id>`](<relative path>), the <Level 2 title> flow. Continue there at <step name>, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.
No box in the chart, no Stop box (R-E2-068). -->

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

# <The operational question, as users ask it>

## Question
- <The question: can it, should it, how much; on which object.>
- The answer is <the choice to act: yes or no, a size, a date>, with <the limiting resource or the evidence> and the reason.
- An operational question, answered by a decision tree; not a health check. <If an object health check reads its result: name the health check and its step.>

## Flow
```mermaid
flowchart TD
  S1[1. <check>?] -->|no| E1[No: <reason>]
  S1 -->|yes| S2[2. <check>?]
  S2 --> E2[Yes, with <what limits it>]
```

## Checks, in order
If a value is not given, name it, where a person reads it, and what it decides. Do not give a verdict that depends on it.
1. <Metric, KPI or model> (<object>). <Threshold, with source> → step 2. Otherwise → no: <reason>.
   - See `<file that explains what this step rules out>`.
2. <Next check> (<object>). <Band> → <answer>.

## Verdicts
- <Where the tree stopped> → <the choice to act on and what limits it>. A line here holds the choice the tree ends in, and does not repeat a step. A change is advice: "Advise the VMware admin to ...".

## Misconceptions
- Wrong choice of step or reading of the tree → correct choice. A line about one metric goes in that metric's file.

## Metadata
```yaml
id: vsphere/object-types/<object>/decision-tree/<slug>   # one technology: vsphere/technology/<tech>/decision-tree/<slug>; no decision-tree/ folder while it would hold 1 file
retriever_guide: decision-tree
scope: vsphere
technology: [cpu, memory]
pillar: [capacity]
product: [vsphere, vcf-operations]
object: [<ManagedObjectType>]
internal_derive: []                # KPI, model and metric ids the steps name
related: [sp5-framework/concepts/health-check]
source:
  document: <document name, version, revision>
  path: <heading path and pages>
corrections: []
review_notes: []
status: draft
```

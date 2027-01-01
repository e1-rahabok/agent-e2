# <Object>: health check

## Purpose
- A scheduled or on-demand check of one object across every pillar: is it healthy or at risk? The what, not the why. What a health check is: [`sp5-framework/concepts/health-check`](../../ai-knowledge/sp5-framework/concepts/health-check.md).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S1[1. Availability Check] --> S2[2. Performance Check]
  S2 --> S3[3. Security and Compliance Check]
  S3 --> S4[4. Capacity Check]
  S4 --> S5[5. Configuration Check]
  S2 --> P2(["Details: <Object> performance health check"])
  click P2 "<link to the performance health check file>" "<Object>: performance health check" _blank
  class P2 detail
```
A link box opens another flow. It is dashed (`classDef detail`), starts with "Details:" (a hand-over to another object starts with "Next object:"), sits off the steps, and has no arrow out. No arrow has a label: the box says it (R-E2-100).

## Checks, in order
Order: availability first, because a system that is down has no performance problem; then performance, security and compliance, capacity, configuration; within each pillar the what before the why ([`sp5-framework/concepts/health-check`](../../ai-knowledge/sp5-framework/concepts/health-check.md)). Cost, value and sustainability are not part of a health check. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it.
1. Availability. <What is checked; read it in the object's availability file.> → step 2.
2. Performance: <KPI> (<object>). Green → step 3. Otherwise → `<troubleshooting id>`.
3. Security and compliance. <What is checked, or: future, after 1.0.> → step 4.
4. Capacity: <model> (<object>). <Band, with source; read it in the object's capacity file.> → step 5.
5. Configuration: `<configuration review id>`. The minor items the first four checks do not cover; also read it when an earlier step failed.

## Misconceptions
- Wrong choice of step or reading of the check → correct choice. Present health and future health are read separately, never as one score.

## Metadata
```yaml
id: vsphere/object-types/<object>/<object>-health-check
retriever_guide: health-check
scope: vsphere
technology: [cpu, memory, storage, network]
pillar: [availability, performance, capacity]
product: [vsphere, vcf-operations]
object: [<ManagedObjectType>]
internal_derive: []                # KPI, model and flow ids the steps name
related: [sp5-framework/concepts/health-check]
source:
  document: <document name, version, revision>
  path: <heading path and pages>
corrections: []
review_notes: []
status: draft
```

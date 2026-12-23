# <Object>: health check

## Purpose
- A scheduled or on-demand check of one object across every pillar: is it healthy or at risk? The what, not the why. What a health check is: [`sp5-framework/concepts/health-check`](../../ai-knowledge/sp5-framework/concepts/health-check.md).

## Flow
```mermaid
flowchart TD
  S1[1. Availability Check] --> S2[2. Performance Check]
  S2 --> S3[3. Security and Compliance Check]
  S3 --> S4[4. Capacity Check]
  S4 --> S5[5. Configuration Check]
```

## Checks, in order
Order: availability, performance, security and compliance, capacity, configuration; within each pillar the what before the why ([`sp5-framework/concepts/health-check`](../../ai-knowledge/sp5-framework/concepts/health-check.md)). Cost, value and sustainability are not part of a health check.
1. Availability. <What is checked; read it in the object's availability file.> → step 2.
2. Performance: <KPI> (<object>). Green → step 3. Otherwise → `<troubleshooting id>`.
3. Security and compliance. <What is checked, or: future, after 1.0.> → step 4.
4. Capacity: <model> (<object>). <Band, with source; read it in the object's capacity file.> → step 5.
5. Configuration: `<configuration review id>`. The minor items the first four checks do not cover; also read it when an earlier step failed.

## Order rationale
- Availability first: a system that is down has no performance problem. Then performance, then security and compliance, then capacity, then configuration.

## Interpretation
- Present health and future health are read separately, never as one score.

## Misconceptions
- Wrong conclusion → correct conclusion.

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

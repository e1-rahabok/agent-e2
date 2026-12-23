# <Object>: health check

## Purpose
- A scheduled or on-demand check of one object across every pillar: is it healthy, at risk, or wasteful? The what, not the why. What a health check is: [`sp5-framework/concepts/health-check`](../../ai-knowledge/sp5-framework/concepts/health-check.md).

## Flow
```mermaid
flowchart TD
  S0([Health check]) --> A1
  subgraph AV["1. Is it up? Availability"]
    A1[Log] --> A2[Saturation] --> A3[Configuration] --> A4[Known bug]
  end
  subgraph PF["2. Is it fast? Performance"]
    P1[Contention] --> P2[Consumption] --> P3[Configuration] --> P4[Known bug] --> P5[Log]
  end
  subgraph SC["3. Is it safe? Security and compliance"]
    S1[Configuration] --> S2[Known bug] --> S3[Log]
  end
  subgraph CP["Capacity, future health: efficiency"]
    C1[Consumption] --> C2[Configuration] --> C3[Inventory] --> C4[Efficiency]
  end
  A4 --> P1
  P5 --> S1
  A4 --> C1
  C4 --> D([Done: a failed step opens its troubleshooting flow])
```

## Checks, in order
Order: availability, performance, safe; capacity is read as future health, not as a step after safe; within each pillar the what before the why ([`sp5-framework/concepts/health-check`](../../ai-knowledge/sp5-framework/concepts/health-check.md)).
1. Availability. <What is checked, or: future, after 1.0.> → step 2.
2. Performance: <KPI> (<object>). Green → step 3. Otherwise → `<troubleshooting id>`.
3. Capacity: <model> (<object>). <Band, with source> → step 4.
4. Configuration: `<configuration review id>`. Also the drill-down when step 1 or 2 failed: configuration can cause both.
5. Efficiency: <waste check>.
- Not checked in 1.0: security and compliance (future phase).

## Order rationale
- Availability first: a system that is down has no performance problem. Then performance, then risk, then efficiency.

## Interpretation
- Present health, risk and efficiency are read separately, never as one score.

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

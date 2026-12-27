# Does this ESXi host have CPU headroom?

## Question
- Can this ESXi host run more vCPUs without its VMs waiting?
- The answer is yes or no, with the free cores or threads and the contention that confirms it.
- An operational question, answered by a decision tree; not a health check. The ESXi health check reads it in its capacity step ([`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md), step 4).

```mermaid
flowchart TD
  S1[1. Contention: Ready and Co-stop per vCPU] --> S2[2. Core Utilization]
  S2 --> S3[3. Thread Utilization]
  S3 --> S4[4. Usage MHz]
  S4 --> S5[5. Peak Core Usage and Imbalance]
  S5 --> E5[Headroom: yes or no, see Verdicts]
```

## Checks, in order
1. Contention first: VM Ready and Co-stop on the host's VMs, per vCPU. → step 2.
2. Core Utilization (%), a primary counter ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)). → step 3.
3. Thread Utilization (%), the other primary counter. Two worked hosts, one busy and one lightly loaded: [`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md). → step 4.
4. Usage (MHz), for performance. It complements the two primary counters. → step 5.
5. Peak Core Usage and Imbalance.

## Verdicts
- Core Utilization below 100% or Thread Utilization below 50% → physical cores are still free. New VMs can go on.
- Core Utilization at 100% (Thread Utilization at least 50%) → watch Thread Utilization. Keep it around 80%-90% per host. Check contention.
- The level to keep for a cluster is lower than the level per host, because of the HA host.

## Misconceptions
- "Demand 130% and Usage at or above 100%, so the host is overloaded" → Usage above 100% is Turbo against base frequency; check Core Utilization, Thread Utilization and Ready.

## Metadata
```yaml
id: vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom
retriever_guide: decision-tree
scope: vsphere
technology:
- cpu
pillar:
- capacity
- performance
product:
- vsphere
- vcf-operations
object:
- HostSystem
internal_derive:
- vsphere/technology/cpu/metrics/comparisons/host-consumption-metrics
- vsphere/technology/cpu/concepts/hyper-threading
related:
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/cpu/metrics/host/utilization
- vsphere/technology/cpu/metrics/host/usage
- vsphere/technology/cpu/metrics/host/demand
- vsphere/technology/cpu/metrics/host/imbalance
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
source:
  document: Knowledge base
  path: CPU > ESXi > Consumption Metrics > Summary > Recommendation; Real World Samples
corrections: []
review_notes: []
status: draft
```

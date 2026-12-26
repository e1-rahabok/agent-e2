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
  S5 --> E5[Headroom: yes or no, see Interpretation]
```

## Checks, in order
1. Contention first: VM Ready and Co-stop on the host's VMs, per vCPU. → step 2.
2. Core Utilization (%). → step 3.
3. Thread Utilization (%). → step 4.
4. Usage (MHz), for performance. → step 5.
5. Peak Core Usage and Imbalance.

## Interpretation
- Primary counters: Core Utilization and Thread Utilization. Complement with Usage (MHz) for performance.
- Core Utilization below 100% or Thread Utilization below 50%: physical cores are still free. New VMs can go on.
- Core Utilization at 100% (Thread Utilization at least 50%): watch Thread Utilization. Keep it around 80%-90% per host; cluster level is lower because of the HA host. Check contention.
- Drive by contention.

## Example: busy host
- 40 cores, 80 threads. Demand about 130%. Usage flat at 100%: an ESXi 7 host, where Usage was capped. From vSphere 8.0 Update 3 Usage is not capped and reads above 100% when Turbo runs cores above base frequency (Broadcom KB 417702; [`vsphere/technology/cpu/metrics/host/usage`](../metrics/host/usage.md)).
- Core Utilization 85%: about 6 cores free, unless limits apply.
- Thread Utilization 62%: about 30 threads free.
- Host Ready peaked at 128 s with 250 vCPUs: 514 ms per vCPU, about 2.5%.
- Per VM over 7 hours: Ready about 2%, Co-stop below 0.1%. VMs average 15.29 vCPUs. Some had limits.
- Conclusion: no CPU performance problem despite Demand 130% and Usage at the 100% cap.

## Example: lightly loaded host
- Core Utilization 48%. Usage below Core Utilization: the clock speed dropped to save power: ESXi asked for a lower frequency and the processor set it.

## Misconceptions
- "Demand 130% and Usage at or above 100%, so the host is overloaded" → Usage above 100% is Turbo against base frequency; check Core Utilization, Thread Utilization and Ready.
- "Thread Utilization below 50% means half the capacity is free" → cores may already be busy.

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

# Does this ESXi host have CPU headroom?

## Question
- Can this ESXi host run more vCPUs without its VMs waiting?
- The answer is yes or no, with the free cores or threads and the contention that confirms it.
- An operational question, answered by a decision tree; not a health check. The ESXi health check reads it in its capacity step ([`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md), step 4).

```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S1[1. Contention: Ready and Co-stop] -->|90th percentile not green| E1(["Details: ESXi CPU slow"])
  S1 -->|green, or only one VM waits| S2[2. Core Utilization]
  S2 --> S3[3. Thread Utilization]
  S3 --> S4[4. Usage MHz]
  S4 --> S5[5. Free threads of each NUMA node]
  S5 --> E5[Headroom: yes, at lower speed, or no]
  click E1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  class E1 detail
```

## Checks, in order
If a value is not given, name it, where a person reads it, and what it decides. Do not give a verdict that depends on it.
1. Contention first: worst and 90th percentile VM CPU Ready and Co-stop of the host's VMs, per vCPU.
   - 90th percentile not green → no headroom until [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../troubleshooting/esxi-cpu-slow.md) has found the cause.
   - Only one VM not green → name VM CPU slow as the flow for that VM, and do the next steps too. → step 2.
2. Core Utilization (%), a primary counter ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)). Read it in the busy hours. An average below 100% is true for nearly every host, so it is no test by itself. Keep the number of free cores for the verdict. → step 3.
3. Thread Utilization (%), the other primary counter. Two worked hosts, one busy and one lightly loaded: [`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md). For the state now, use the table of step 3.2 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../troubleshooting/vm-cpu-slow.md). → step 4.
4. Usage (MHz), only for a VM that comes from a host with another clock: it gives the size of its demand in MHz. → step 5.
5. Free threads of each NUMA node. Compare the largest free node with the vCPUs of the new VM. One full node beside free nodes means that the new VM fits only on a free node ([`vsphere/technology/cpu/metrics/host/imbalance`](../metrics/host/imbalance.md)).

## Verdicts
- Yes: the 90th percentile of Ready and Co-stop is green, one node has free threads for the size of the VM, and there is unreserved CPU for its reservation: a VM powers on only if its reservation fits.
- Yes, at lower speed: free threads and no free cores. A new vCPU shares a core.
- No: the 90th percentile is not green, or no node has enough free threads.
- Thread Utilization: the level to plan is around 80%-90% per host. Above it, the contention of step 1 decides if the host is full now.
- The level to keep for a cluster is lower than the level per host, because of the HA host. In a cluster with DRS, the question belongs to the cluster, because DRS places the VM.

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
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/cpu/metrics/host/utilization
- vsphere/technology/cpu/metrics/host/imbalance
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
related:
- vsphere/technology/cpu/metrics/comparisons/host-consumption-metrics
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/technology/cpu/metrics/host/usage
- vsphere/technology/cpu/metrics/host/demand
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
source:
  document: Knowledge base
  path: CPU > ESXi > Consumption Metrics > Summary > Recommendation; Real World Samples
corrections: []
review_notes: []
status: draft
```

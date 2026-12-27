# Cluster CPU slow

## Symptom
- Many VMs of one cluster wait for CPU: the Worst or 90th Percentile VM CPU Ready or Co-Stop rows of Cluster Performance (%) are yellow or worse.
- Started from step 2.1 of [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md) (the host is busy, or busier than its peers) or from step 2.2 of [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md).
- A cluster is a set of ESXi hosts and is not performing when its VMs face CPU contention, the same definition as a host ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md), section ESXi and cluster performing). The flow reads that first, then looks for why. The native cluster counters average over hosts and VMs, so one suffering VM or one hot host is hidden; the worst VM and the 90th percentile rows of Cluster Performance (%) are not averaged ([`vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention`](../../../object-types/cluster/concepts/cluster-utilization-vs-contention.md)). The cluster is the lowest layer of this drill down: no flow of a lower layer follows it.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 VM Ready and Co-stop: worst and 90th percentile"]
    S12["1.2 Host speed"]
    S13["1.3 vSAN CPU Ready"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Hot hosts: inter-host imbalance"]
    S22["2.2 Cluster-wide Thread Utilization against usable capacity"]
    S23["2.3 DRS: score, threshold, rules"]
    S24["2.4 Monster VMs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24
  S11 -->|many VMs wait| Cause
```

## Checks

Steps such as 2.1 and 2.2 are independent: do them together.

### 1. Problem

1.1 VM Ready and Co-stop (ClusterComputeResource, VirtualMachine).
   - Read the worst VM and the 90th percentile: the rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of ClusterComputeResource in `catalog/thresholds-performance` (kb [`vsphere/object-types/cluster/cluster-performance`](../../../object-types/cluster/cluster-performance.md)).
   - If all four rows are green, no VM waits because of the cluster. If Host speed is not far below the base frequency either, the cluster is not the cause.
   - If a worst VM row is not green and the 90th percentile rows are green, one VM or a few VMs wait. The cluster is not the cause of that wait. A low Host speed still counts. Open the flow of that VM: [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If a 90th percentile row is not green, many VMs wait. → phase 2.

1.2 Host speed (HostSystem).
   - Read the host speed of each host: its actual frequency in the slow period, against the base and the maximum frequency of its CPU. It shows as the gap between VM CPU Used and VM CPU Run, and as %A/MPERF of each physical CPU in esxtop. See [`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md) and [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md).
   - If the host speed is far below the base frequency, every VM on that host runs slower with no contention, and the KPI of the cluster stays green.

1.3 vSAN CPU Ready (HostSystem).
   - If the cluster has vSAN, read the vSAN CPU Ready: the CPU Ready of the vSAN system worlds on each host. Reason: a kernel service that waits for CPU slows the storage of every VM.

### 2. Cause
Do this phase only when VM Ready and Co-stop shows that many VMs wait. Do all the steps, also when one of them finds a cause.

2.1 Hot hosts (ClusterComputeResource, HostSystem).
   - Read Cluster Inter-Host Imbalance: the count of high hosts divided by the count of low hosts. The metric file defines high and low. See [`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md).
   - If it is red, there is a high host and no low host to move VMs to. It is possible that VMs must leave the cluster.
   - If there are more high hosts than low hosts, it is possible that the cluster does not have enough capacity to balance.
   - If there are fewer high hosts than low hosts, DRS can still balance the cluster.
   - Read the rows Highest ESXi CPU Thread Utilization and Worst ESXi CPU Imbalance in `catalog/thresholds-risk` for the same hosts. See [`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md).

2.2 Cluster-wide Thread Utilization against usable capacity (ClusterComputeResource).
   - Read the row Cluster-wide ESXi CPU Thread Utilization in `catalog/thresholds-capacity` (kb [`vsphere/object-types/cluster/models/cluster-consumption`](../../../object-types/cluster/models/cluster-consumption.md)).
   - The usable capacity is the total capacity minus the capacity that HA and the buffer keep for a host failure. A cluster can thus be full below its total.
   - If this row shows room and VMs wait, the cause is a hot host, DRS or a VM that does not fit. Reason: the total of the cluster hides one full host.
   - If this row shows no room, the cluster needs capacity.

2.3 DRS (ClusterComputeResource).
   - Read the Cluster DRS Score and the lowest VM DRS Scores.
   - Read the migration threshold level and the automation level. Level 1 moves VMs only for rules and maintenance. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../../object-types/cluster/configuration/drs-migration-levels.md).
   - Look for the things that block migrations: affinity and anti-affinity rules, VM-host rules, CPU compatibility between hosts, a host device that is attached to a VM, and powered-on idle VMs. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../../object-types/cluster/concepts/drs-overview.md).
   - If a busy host is beside idle hosts and DRS does not move VMs, this is the cause.

2.4 Monster VMs (VirtualMachine, ClusterComputeResource).
   - Read the row Highest CPU Monster VM to Host Ratio in `catalog/thresholds-risk`. A monster VM is a VM above half the threads of its host divided by the threads per core (2 with Hyper-Threading). See [`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md), section Monster VM.
   - Count the monster VMs. Reason: a few wide VMs can each fill a host, so the size and the count are both important.
   - A monster VM causes contention even when the utilization is low. See [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU.

Return to the parent flow: [`vsphere/object-types/cluster/cluster-slow`](../../../object-types/cluster/cluster-slow.md), the Cluster slow flow. Continue there at What the affected VMs share, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- The VMs first: the cluster has no wait of its own, so its VMs score it, at the worst VM and the 90th percentile.
- Read the hot hosts beside the cluster total: the total stays low while one host is full.
- The steps of phase 2 do not depend on each other. A person who does one step at a time reads DRS before monster VMs: DRS fixes placement at no cost, and a monster VM needs a change of the VM.

## Interpretation
- Many VMs wait, one host high and hosts low: DRS does not move VMs. Read the blockers.
- Many VMs wait, no high host, cluster total high: capacity. Add hosts or move VMs.
- Many VMs wait, no high host, cluster total low: monster VMs, or a limit on a pool (the pool flow).
- Cluster DRS Score good and a few VMs wait: the average hides the VMs with a low score.

## Misconceptions
- "Cluster utilization is low, so contention cannot come from load" → one host is full while the cluster total is low.
- "Few VMs affected means the cluster is fine" → depth matters: one VM can be badly hit.
- "A good Cluster DRS Score means no VM suffers" → the score is a weighted average of the VMs; a few low scores hide in it.

## Metadata
```yaml
id: vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- cpu
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
internal_derive:
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/models/cluster-consumption
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/object-types/cluster/concepts/drs-overview
- sp5-framework/performance/noisy-neighbour
- vsphere/architecture/log-files
- vsphere/object-types/cluster/cluster-slow
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows; project/sources/technology-slow-flows.md > Log lines'
corrections: []
review_notes:
status: draft
```

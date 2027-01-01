# Cluster CPU slow

## Symptom
- Many VMs of one cluster wait for CPU: the Worst or 90th Percentile VM CPU Ready or Co-Stop rows of Cluster Performance (%) are yellow or worse.
- Started from step 2.1 or step 3.1 of [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md) (other hosts are affected too, or the host is busy or busier than its peers), or from step 2.1 or step 3.2 of [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md).
- A cluster is a set of ESXi hosts and is not performing when its VMs face CPU contention, the same definition as a host ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md), section ESXi and cluster performing). The flow reads that first, then looks for why. The native cluster counters average over hosts and VMs, so one suffering VM or one hot host is hidden; the worst VM and the 90th percentile rows of Cluster Performance (%) are not averaged ([`vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention`](../../../object-types/cluster/concepts/cluster-utilization-vs-contention.md)). The cluster is the lowest layer of this drill down: no flow of a lower layer follows it.

- Past slow period: vCenter level 1 keeps only Ready; read VCF Operations.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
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
  S11 -->|the waiting VMs are on one host| TE(["Next object: ESXi CPU slow"])
  S11 -->|the waiting VMs are in one pool or limited| TP(["Next object: Resource pool CPU slow"])
  S13 -->|clearly above its usual level| TS(["Details: Cluster Storage slow"])
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md" "Cluster Storage slow" _blank
  S12 -->|one host is slow| TE
  S21 -->|no host of the waiting VMs is busy| TE
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  class TE,TP,TS detail
```

## Checks

Do not reopen the flow that opened this one; return to it with the result. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

Steps such as 2.1 and 2.2 are independent: do them together.

### 1. Problem

1.1 VM Ready and Co-stop (ClusterComputeResource, VirtualMachine).
   - Read the worst VM and the 90th percentile: the rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of ClusterComputeResource in `catalog/thresholds-performance` (kb [`vsphere/object-types/cluster/cluster-performance`](../../../object-types/cluster/cluster-performance.md)).
   - If all four rows are green, no VM waits because of the cluster. If Host speed is not far below the base frequency either, the cluster is not the cause.
   - If a worst VM row is not green and the 90th percentile rows are green, one VM or a few VMs wait. The cluster is not the cause of that wait. A low Host speed still counts. Open the flow of that VM: [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If a 90th percentile row is not green, many VMs wait. Group the waiting VMs by host and by pool.
   - If they are on one host, → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md).
   - If they are in one pool, or their Max Limited is above 0, → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md). A limit is part of Ready, so it raises these rows on an idle cluster.
   - If they are spread over hosts and pools, → phase 2.

1.2 Host speed (HostSystem).
   - Read the host speed of each host in the slow period: %A/MPERF of its busy processors in esxtop. See [`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md) and [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md).
   - If the speed is 100 or more on every host, the host speed is not the cause.
   - If one host is clearly below 100, every VM on it runs slower with no contention, and the KPI of the cluster stays green. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), at its power policy and BIOS steps, for that host.
   - If all hosts are slow, read the BIOS profile and the power cap of each host. If one server profile lowers the clock on all of them, it is a possible cause. Advise the VMware admin to correct that profile.

1.3 vSAN CPU Ready (HostSystem).
   - If the cluster has vSAN, read the vSAN CPU Ready: the CPU Ready of the vSAN system worlds on each host. See [`vsphere/architecture/overhead`](../../../architecture/overhead.md), section CPU metrics.
   - A VM sees this wait as storage latency, not as VM CPU Ready. No source gives a limit: compare with the other hosts and with a normal period.
   - If it is clearly above its usual level, the vSAN worlds wait for CPU. Open the flow → [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../../storage/troubleshooting/cluster-storage-slow.md) with this result, and read step 2.1 for the busy host.
   - If it is at its usual level and not above the other hosts, the vSAN worlds do not explain a slowness that is new.

### 2. Cause
Do this phase only when VM Ready and Co-stop shows that many VMs wait. Do all the steps, also when one of them finds a cause. If no host is high and the total of the cluster is low, the cause can be monster VMs, a limit, affinity, Latency Sensitivity, a full NUMA node or the Side-Channel-Aware Scheduler. If you do one step at a time, do DRS before Monster VMs. Recommend another size for a VM only when DRS cannot fix the placement.

2.1 Hot hosts (ClusterComputeResource, HostSystem).
   - Read Cluster Inter-Host Imbalance: the count of high hosts divided by the count of low hosts. The metric file defines high and low. See [`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md).
   - If it is red, there is a high host and no low host to move VMs to. Read step 2.2. If the cluster is full, the advice to the VMware admin is to move VMs out of the cluster.
   - If there are more high hosts than low hosts, the cluster may not have the capacity to balance. Read step 2.2.
   - If there are fewer high hosts than low hosts, DRS can still balance the cluster. Read step 2.3.
   - A high host needs Thread Utilization above 80%, so also read the Thread Utilization of the hosts of the waiting VMs. Busy is the row flow-host-cpu-busy.
   - If a host of the waiting VMs is busy and others are cool, read step 2.3 for what keeps the VMs there. Advise the VMware admin to move a VM by hand, which helps at once. It does not last when DRS has a reason to move the VM back.
   - If all hosts are busy, the capacity is a possible cause. Read step 2.2.
   - If no host of the waiting VMs is busy, open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), for their settings and their VMs.
   - Read the rows Highest ESXi CPU Thread Utilization and Worst ESXi CPU Imbalance in `catalog/thresholds-risk` for the same hosts. See [`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md).
   - If these rows are not green, report a risk. They do not prove that a VM waits.

2.2 Cluster-wide Thread Utilization against usable capacity (ClusterComputeResource).
   - Read the row Cluster-wide ESXi CPU Thread Utilization in `catalog/thresholds-capacity` (kb [`vsphere/object-types/cluster/models/cluster-consumption`](../../../object-types/cluster/models/cluster-consumption.md)).
   - The usable capacity is the total capacity minus the capacity that HA and the buffer keep for a host failure. A cluster can thus be full below its total.
   - Read it two ways. Against the threads of the running hosts: full means that the cluster is short now.
   - Against the usable capacity: full is a capacity risk, such as a host failure. The VMs of today still use every running host, so report the risk and go on with the search for the cause.
   - If threads are free in total, the capacity is not the cause. The cause is a hot host, DRS or a VM that does not fit: use the results of steps 2.1, 2.3 and 2.4.
   - If the cluster is short now, advise the VMware admin to add a host, which takes days. Until then, the advice is to reduce oversized VMs, to move VMs to another cluster, or to raise the shares of the important VMs.

2.3 DRS (ClusterComputeResource).
   - Read the Cluster DRS Score and the lowest VM DRS Scores. A score below 80% points to a possible loss of performance. The cluster score is a weighted average that also covers memory and network, so a high score does not clear one waiting VM.
   - Read the recommendations that wait for a person, which can also stop DRS from making new ones, and the VMs with an automation level of their own.
   - Read the migration threshold level and the automation level. Level 1 moves VMs only for rules and maintenance, so it is a possible cause when a busy host is beside idle hosts. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../../object-types/cluster/configuration/drs-migration-levels.md).
   - Read the things that block migrations: affinity and anti-affinity rules, VM-host rules, CPU compatibility between hosts, a host device that is attached to a VM. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../../object-types/cluster/concepts/drs-overview.md), section DRS blockers.
   - If many VMs wait and a busy host is beside idle hosts, the cause is that DRS does not move VMs. Advise the VMware admin to apply the waiting recommendations, which works at once, and then to remove the rule or override that is not needed. Recommend a migration threshold of 4 or 5 only for bursty loads, because it gives more vMotions.
   - If no busy host is beside idle hosts, DRS is not the cause.

2.4 Monster VMs (VirtualMachine, ClusterComputeResource).
   - Read the row Highest CPU Monster VM to Host Ratio in `catalog/thresholds-risk`. A monster VM is a VM above half the threads of its host divided by the threads per core (2 with Hyper-Threading). See [`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md), section Monster VM.
   - Count the monster VMs and name them. If there is none, no VM is too large for its host. This does not clear a large VM that uses few of its vCPUs: read its waits too.
   - Read the CPU Co-stop and Ready of each large VM. If they are green, the ratio is only a risk.
   - If a large VM waits, open the flow [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), step 3.3. If it is large and little used, open the tree [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../decision-tree/oversized-vm-downsizing.md). Advise the VMware admin to ask its owner first: a smaller VM needs a power-off.
   - Do not clear a monster VM because the utilization is low: it causes contention then too. See [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU.

Return to the parent flow: [`vsphere/object-types/cluster/cluster-slow`](../../../object-types/cluster/cluster-slow.md), the Cluster slow flow. Continue there at What the affected VMs share, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- vsphere/object-types/cluster/cluster-slow
- vsphere/architecture/overhead
- vsphere/architecture/provider-consumer
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
- vsphere/tools/esxtop/cpu
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
- vsphere/technology/storage/troubleshooting/cluster-storage-slow
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
status: draft
```

# Cluster CPU slow

## Symptom
- Many VMs of one cluster wait for CPU: the Worst or 90th Percentile VM CPU Ready or Co-Stop rows of Cluster Performance (%) are yellow or worse.
- Started from step 2 of [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md) (the host is busy, or busier than its peers) or from step 3 of [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md).
- A cluster is a provider, and its contention is the contention of its VMs. Cluster metrics average over hosts and VMs, so one suffering VM or one hot host is hidden ([`vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention`](../../../object-types/cluster/concepts/cluster-utilization-vs-contention.md)). The cluster is the lowest layer of this drill down: no flow follows it.

## Flow
```mermaid
flowchart TD
  S1[1. Worst and 90th percentile VM Ready and Co-stop, host speed, vSAN CPU Ready] -->|green, or one VM only| E1[Stop: the cluster is not the cause]
  S1 -->|many VMs wait| S2[2. Hot hosts: inter-host imbalance]
  S2 --> S3[3. Cluster-wide Thread Utilization against usable capacity]
  S3 --> S4[4. DRS: score, threshold, rules]
  S4 --> S5[5. Monster VMs]
  S5 --> S6[6. vCenter events]
  S6 --> S7[7. Logs of vCenter and the hosts]
  S7 --> S8[8. Broadcom KB articles]
```

## Checks, in order
1. Worst and 90th percentile VM CPU Ready and Co-stop, host speed and vSAN CPU Ready (ClusterComputeResource, HostSystem, VirtualMachine).
   - Read the rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of ClusterComputeResource in `catalog/thresholds-performance` (kb [`vsphere/object-types/cluster/cluster-performance`](../../../object-types/cluster/cluster-performance.md)).
   - Read the host speed of each host: its actual frequency in the slow period, against the base and the maximum frequency of its CPU. It shows as the gap between VM CPU Used and VM CPU Run, and as %A/MPERF of each physical CPU in esxtop. See [`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md) and [`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](run-vs-used-gap.md).
   - If the host speed is far below the base frequency, every VM on that host runs slower with no contention, and the KPI of the cluster stays green.
   - If the cluster has vSAN, read the vSAN CPU Ready: the CPU Ready of the vSAN system worlds on each host. Reason: a kernel service that waits for CPU slows the storage of every VM.
   - If all four rows are green, stop: the cluster is not the cause.
   - If a worst VM row is not green and the 90th percentile rows are green, one VM or a few VMs wait. Stop: the cluster is not the cause. Open the flow of that VM: [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If a 90th percentile row is not green, many VMs wait. → step 2.
2. Hot hosts (ClusterComputeResource, HostSystem).
   - Read Cluster Inter-Host Imbalance: the count of high hosts divided by the count of low hosts. The metric file defines high and low. See [`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md).
   - If it is red, there is a high host and no low host to move VMs to. It is possible that VMs must leave the cluster.
   - If there are more high hosts than low hosts, it is possible that the cluster does not have enough capacity to balance.
   - If there are fewer high hosts than low hosts, DRS can still balance the cluster.
   - Read the rows Highest ESXi CPU Thread Utilization and Worst ESXi CPU Imbalance in `catalog/thresholds-risk` for the same hosts. See [`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md).
   - Go to → step 3.
3. Cluster-wide Thread Utilization against usable capacity (ClusterComputeResource).
   - Read the row Cluster-wide ESXi CPU Thread Utilization in `catalog/thresholds-capacity` (kb [`vsphere/object-types/cluster/models/cluster-consumption`](../../../object-types/cluster/models/cluster-consumption.md)).
   - The usable capacity is the total capacity minus the capacity that HA and the buffer keep for a host failure. A cluster can thus be full below its total.
   - If this row shows room and VMs wait, the cause is a hot host, DRS or a VM that does not fit. Reason: the total of the cluster hides one full host.
   - If this row shows no room, the cluster needs capacity.
   - Go to → step 4.
4. DRS (ClusterComputeResource).
   - Read the Cluster DRS Score and the lowest VM DRS Scores.
   - Read the migration threshold level and the automation level. Level 1 moves VMs only for rules and maintenance. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../../object-types/cluster/configuration/drs-migration-levels.md).
   - Look for the things that block migrations: affinity and anti-affinity rules, VM-host rules, CPU compatibility between hosts, a host device that is attached to a VM, and powered-on idle VMs. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../../object-types/cluster/concepts/drs-overview.md).
   - If a busy host is beside idle hosts and DRS does not move VMs, this is the cause.
   - Go to → step 5.
5. Monster VMs (VirtualMachine, ClusterComputeResource).
   - Read the row Highest CPU Monster VM to Host Ratio in `catalog/thresholds-risk`. A monster VM is a VM above half the physical cores of its host. See [`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md), section Monster VM.
   - Count the monster VMs. Reason: a few wide VMs can each fill a host, so the size and the count are both important.
   - A monster VM causes contention even when the utilization is low. See [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU.
   - Go to → step 6.
6. vCenter events (ClusterComputeResource).
   - Search the events of the cluster in the slow period for performance entries, especially about CPU.
   - Search for DRS migrations, a change of the DRS settings or rules, hosts that enter maintenance mode or disconnect, and HA restarts.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 7.
7. Logs of vCenter and the hosts (ClusterComputeResource, HostSystem).
   - A cluster has no log of its own. Search vpxd.log of the vCenter Server for the migrations that DRS ran and for a change of its automation level. See [`vsphere/architecture/log-files`](../../../architecture/log-files.md).
   - Search fdm.log of the hosts for an HA restart.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 8.
8. Broadcom KB articles (ClusterComputeResource).
   - Search for known bugs of the vCenter and ESXi builds, with DRS balancing and CPU compatibility.
   - Use this search term: "intermittent VM performance differences in a cluster".
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- The VMs first: the cluster has no wait of its own, so its VMs score it, at the worst VM and the 90th percentile.
- Hot hosts before the cluster total: the total stays low while one host is full.
- DRS before monster VMs: DRS fixes placement at no cost, and a monster VM needs a change of the VM.
- Events, logs and KB last: they add what the counters do not show. A cluster has no log of its own, so the log step reads vCenter and the hosts.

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
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows; project/sources/technology-slow-flows.md > Log lines'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'', steps 6 to 8: the cluster events and log words worth searching, against field practice; the log words of step 7 and the search term of step 8 come from project/sources/technology-slow-flows.md, sections Log lines and CPU: open points of the four existing flows, which rest on search summaries of Broadcom KB articles, not read in full.'
status: draft
```

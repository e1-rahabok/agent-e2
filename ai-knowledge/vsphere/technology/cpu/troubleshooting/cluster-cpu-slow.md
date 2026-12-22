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
1. Worst and 90th percentile VM CPU Ready and Co-stop, host speed and vSAN CPU Ready (ClusterComputeResource, HostSystem, VirtualMachine). Host speed is the actual frequency of each host in the window against the base and maximum frequency of its CPU: the gap between VM CPU Used and VM CPU Run, and esxtop %A/MPERF per physical CPU ([`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md), [`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](run-vs-used-gap.md)); a host held well below its base frequency runs every VM on it slower with no contention, so the cluster KPI stays green. vSAN CPU Ready is the CPU Ready of the vSAN system worlds on each host, where vSAN runs: a kernel service that waits for CPU slows the storage of every VM. The rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of ClusterComputeResource in `catalog/thresholds-performance` (kb [`vsphere/object-types/cluster/cluster-performance`](../../../object-types/cluster/cluster-performance.md)). All green → stop: the cluster is not the cause. The worst VM not green and the 90th percentile green: one VM or a few wait, and the cluster is not the cause → stop; that VM's own flow is [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md). The 90th percentile not green: many VMs wait → step 2.
2. Hot hosts (ClusterComputeResource, HostSystem). Cluster Inter-Host Imbalance: the count of high hosts divided by the count of low hosts, with the definitions of high and low in the metric file ([`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md)). Red: a high host and no low host to move VMs to, so VMs may have to leave the cluster. More high hosts than low hosts: maybe not enough capacity to balance. Fewer high hosts than low hosts: DRS can still balance. The rows Highest ESXi CPU Thread Utilization and Worst ESXi CPU Imbalance in `catalog/thresholds-risk` read the same hosts ([`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md)). → step 3.
3. Cluster-wide Thread Utilization against usable capacity (ClusterComputeResource). The row Cluster-wide ESXi CPU Thread Utilization in `catalog/thresholds-capacity` (kb [`vsphere/object-types/cluster/models/cluster-consumption`](../../../object-types/cluster/models/cluster-consumption.md)). Usable capacity is the total less the capacity that HA and the buffer keep for a host failure, so a cluster can be full below its total. A cluster with room in this row and VMs that wait: the cause is a hot host, DRS or a VM that does not fit, because one full host stays hidden in the cluster total. A cluster out of room in this row: the cluster needs capacity. → step 4.
4. DRS (ClusterComputeResource). The Cluster DRS Score and the lowest VM DRS Scores; the migration threshold level (level 1 moves VMs only for rules and maintenance) and the automation level ([`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../../object-types/cluster/configuration/drs-migration-levels.md)). Blockers of migrations: affinity and anti-affinity rules, VM-host rules, CPU compatibility between hosts, a host device attached to a VM, powered-on idle VMs ([`vsphere/object-types/cluster/concepts/drs-overview`](../../../object-types/cluster/concepts/drs-overview.md)). A busy host beside idle hosts, and DRS not moving VMs → the cause. → step 5.
5. Monster VMs (VirtualMachine, ClusterComputeResource). The row Highest CPU Monster VM to Host Ratio in `catalog/thresholds-risk`: a VM above half the physical cores of its host. A monster VM causes contention despite low utilization. A few wide VMs can each fill a host, so both the size and the count count ([`vsphere/object-types/cluster/models/cluster-risk`](../../../object-types/cluster/models/cluster-risk.md), section Monster VM; [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU). → step 6.
6. vCenter events (ClusterComputeResource). Search the events of the cluster in the window for performance entries, especially CPU: DRS migrations, a change of the DRS settings or rules, hosts entering maintenance mode or disconnecting, HA restarts. The chance of a hit is low, because slowness does not typically cause an event. → step 7.
7. Logs of vCenter and the hosts (ClusterComputeResource, HostSystem). A cluster writes no log of its own. Search vpxd.log of the vCenter Server for the migrations that DRS ran and for a change of its automation level, and fdm.log of the hosts for an HA restart ([`vsphere/architecture/log-files`](../../../architecture/log-files.md)). The chance of a hit is low, because slowness rarely leaves a log line. → step 8.
8. Broadcom KB articles (ClusterComputeResource). Search for known bugs of the vCenter and ESXi builds with DRS balancing and CPU compatibility. Search term: "intermittent VM performance differences in a cluster". The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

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

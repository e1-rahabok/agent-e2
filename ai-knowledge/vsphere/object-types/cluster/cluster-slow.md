# Cluster is slow

## Symptom
- Cluster Performance (%) is yellow or worse, or several VMs of one cluster are slow in the same window, with or without contention ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md)).
- The cluster KPI quantifies contention, the work that waits. It does not measure speed, the work that runs slower. A cluster can be slow with the KPI green: the VMs run with no Ready or Co-stop, at a lower CPU frequency.
- This flow finds which VMs and which shared cause, of contention or of speed.

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. Cluster Performance (%)]
    S2[2. Depth: Worst VM CPU Ready]
    S3[3. Depth: Worst VM CPU Co-stop]
    S4[4. Depth: Worst VM memory latency]
    S5[5. Depth: Worst VM disk latency]
    S6[6. Breadth: 90th percentile of VM CPU Ready]
    S7[7. Breadth: 90th percentile of VM CPU Co-stop]
    S8[8. Breadth: 90th percentile of VM memory latency]
    S9[9. Breadth: 90th percentile of VM disk latency]
    S10[10. Host speed]
    S11[11. Inter-host imbalance]
    S12[12. vSAN CPU Ready]
    S13[13. ESXi error packets]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 & S10 & S11 & S12 & S13 --> S14[14. Active alerts]
  S14 --> S15[15. What the affected VMs share, then the child flow]
  S15 -.-> H1[ESXi host flow]
  S15 -.-> H2[Resource pool flow]
  S15 --> S16[16. ESXi power policy of the hosts]
  S16 --> S17[17. BIOS power profile and C-states]
  S17 --> S18[18. DRS settings and rules]
  S18 --> S19[19. Host differences]
  S19 --> S20[20. Events and tasks of known impact]
  S20 --> S21[21. Catch-all events and tasks]
  S21 --> S22[22. Log]
  S22 --> S23[23. Known bug]
  S23 --> END[Stop: the cause is outside the cluster, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
```

## Checks, in order
Steps 1 to 13 are independent: read them in any order, then read every result before step 14. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. Cluster Performance (%) (ClusterComputeResource). Read Cluster Performance (%). The score of the cluster and its colour bands ([`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md)). → step 14.
2. Depth: Worst VM CPU Ready (ClusterComputeResource). Read VM CPU Ready. Depth: the worst peak among all the VMs, Row `ClusterComputeResource/Worst VM CPU Ready`. Note the worst VM. → step 14.
3. Depth: Worst VM CPU Co-stop (ClusterComputeResource). Read VM CPU Co-stop. Depth: the worst peak among all the VMs, Row `ClusterComputeResource/Worst VM CPU Co-Stop`. Note the worst VM. → step 14.
4. Depth: Worst VM memory latency (ClusterComputeResource). Read VM Memory Latency. Depth: the worst peak among all the VMs, Row `ClusterComputeResource/Worst VM Memory Latency`. Note the worst VM. → step 14.
5. Depth: Worst VM disk latency (ClusterComputeResource). Read VM Disk Latency. Depth: the worst peak among all the VMs, Row `ClusterComputeResource/Worst VM Disk Latency`. Note the worst VM. → step 14.
6. Breadth: 90th percentile of VM CPU Ready (ClusterComputeResource). Read VM CPU Ready. Breadth: the 90th percentile of the peaks among the VMs, Row `ClusterComputeResource/90th Percentile VM CPU Ready`. The breadth limit is lower than the depth limit. → step 14.
7. Breadth: 90th percentile of VM CPU Co-stop (ClusterComputeResource). Read VM CPU Co-stop. Breadth: the 90th percentile of the peaks among the VMs, Row `ClusterComputeResource/90th Percentile VM CPU Co-Stop`. The breadth limit is lower than the depth limit. → step 14.
8. Breadth: 90th percentile of VM memory latency (ClusterComputeResource). Read VM Memory Latency. Breadth: the 90th percentile of the peaks among the VMs, Row `ClusterComputeResource/90th Percentile VM Memory Latency`. The breadth limit is lower than the depth limit. → step 14.
9. Breadth: 90th percentile of VM disk latency (ClusterComputeResource). Read VM Disk Latency. Breadth: the 90th percentile of the peaks among the VMs, Row `ClusterComputeResource/90th Percentile VM Disk Latency`. The breadth limit is lower than the depth limit. → step 14.
10. Host speed (HostSystem). Read VM CPU Used. The actual frequency of each host in the window against the base and maximum frequency of its CPU: the gap between VM CPU Used and VM CPU Run, and esxtop %A/MPERF per physical CPU ([`vsphere/tools/esxtop/cpu`](../../tools/esxtop/cpu.md), [`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](../../technology/cpu/troubleshooting/run-vs-used-gap.md)). A host held well below its base frequency runs every VM on it slower with no contention, so the cluster KPI stays green. → step 14.
11. Inter-host imbalance (ClusterComputeResource). Read Cluster Inter-Host Imbalance. The spread of CPU load among the hosts ([`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../../technology/cpu/metrics/cluster/inter-host-imbalance.md)). Cluster utilization is rarely high (HA and buffer), so look for hot hosts: the hottest host and the monster VMs are in Cluster Risk (%) ([`vsphere/object-types/cluster/models/cluster-risk`](models/cluster-risk.md)). → step 14.
12. vSAN CPU Ready (HostSystem). Read VM CPU Ready. The CPU Ready of the vSAN system worlds on each host, where vSAN runs. A kernel service that waits for CPU slows the storage of every VM. → step 14.
13. ESXi error packets (HostSystem). Read ESXi Network Error Packets and Unknown Protocol Frames. The error and dropped packets of each host ([`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md)). Row `ClusterComputeResource/Highest ESXi Bad Network Packets`. → step 14.
14. Active alerts (ClusterComputeResource). The vCenter alarms and the VCF Operations alerts on the cluster, its hosts and its datastores in the window. The platform has already drawn a conclusion; read it before the settings. → step 15.
15. What the affected VMs share (ClusterComputeResource). Breadth and depth are the two ends of one spectrum: read where the case falls. Depth rows not green with breadth rows green, under 10% of the VMs: the worst VMs are the cause, open the flow of their host → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md) or of their resource pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md). Breadth rows not green: look for what the slow VMs share before the hand-off: one host, one datastore, one resource pool, one port group, one setting. A shared host → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md); a shared pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md). No row not green and the VMs still slow: contention does not explain it, go on with the speed of the hosts in step 10. → step 16.
16. ESXi power policy (HostSystem). Low Power, or a Custom policy that lowers frequency, held a host below its base frequency in step 10. Balanced is the default and usually costs little or no performance, so it is a cause only for a latency-sensitive workload that needs High Performance ([`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md)). Hosts of one cluster that differ show as one host slower than its peers. → step 17.
17. BIOS power profile and C-state settings (HostSystem). A profile that lowers frequency or sleeps cores adds latency ([`vsphere/object-types/esxi/configuration/bios-settings`](../esxi/configuration/bios-settings.md), [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md)). A power cap set in the management controller, possible when a power supply has failed, has the same effect (not yet confirmed from a vendor article, see review_notes). → step 18.
18. DRS settings and rules (ClusterComputeResource). The automation level and migration threshold, VM-host and VM-VM affinity rules that pin VMs together or apart, and unbalanced shares of VMs that are siblings of a resource pool ([`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md)). → step 19.
19. Host configuration differences (HostSystem). Storage or network not present on all hosts, and hosts that differ in BIOS, power policy, drivers or firmware ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../esxi/configuration/esxi-configuration-review.md)). A VM performs differently after a move to a different host. → step 20.
20. Events and tasks of known impact (ClusterComputeResource). An HA failover or restart, a burst of DRS migrations, a host in maintenance mode or disconnected, a host that lost a path. Each has a documented impact; read it against the time of the slowness. → step 21.
21. Catch-all events and tasks (ClusterComputeResource). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a cluster reconfiguration, a host added or removed. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 22.
22. Log (ClusterComputeResource). Search the vCenter Server log for the DRS and HA entries of the cluster, and the HA agent log of the hosts, in the window. A cluster has no log of its own. The chance of a hit is low because slowness rarely leaves a log line. → step 23.
23. Known bug (ClusterComputeResource). Search Broadcom knowledge base articles for known bugs of the vCenter and ESXi builds, DRS and HA, with the symptom words, and the driver and firmware versions of the hosts. Nothing found in any step → the cause is outside the cluster: say so.

## Order rationale
- The depth and breadth rows are two ends of one spectrum, so they are read together, as independent metrics, with no order between them. The score of the cluster does not measure speed, so the host speed and the other host metrics are problem steps too.
- Alerts first among the causes, then what the affected VMs share and the hand-off to the host or pool: the cluster finds the shared cause, and the child flow takes one instance.
- The settings come next, one for each: the power policy and the BIOS profile explain a slow host; DRS rules and host differences explain a shared cause.
- Catch-all events, the log and the knowledge base come last, the same for every object.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Many VMs affected | VMs that are siblings of a resource pool make pool VMs suffer | Fix the resource pool hierarchy. |
| Many VMs affected | Unbalanced shares: some VMs with large shares | Review shares. |
| Many VMs affected | High ESXi utilization on some hosts | Check imbalance causes: DRS settings, VM-host or VM-VM affinity, resource pools, inconsistent configuration (storage or network not on all hosts). |
| VMs slow, KPI green, no Ready or Co-stop; host frequency far below base | ESXi power policy Low Power or Custom, or a BIOS power profile that holds the CPU at a low frequency | Move the policy back to Balanced, the default, and the BIOS to OS controlled; High Performance only for a workload that needs it; re-read %A/MPERF. |
| One host slower than its peers in the cluster | That host differs in power policy, BIOS profile or firmware | Make the host identical to its peers. |
| vSAN CPU Ready | Kernel scheduling | Only changeable through ESXi advanced settings. |
| ESXi error packets | NIC | Check vmnic driver and firmware. |

## Misconceptions
- "Few VMs affected means the cluster is fine" → depth matters: one VM can be badly hit.
- "Cluster Performance (%) is green, so the cluster is not slow" → the KPI measures contention only. A host held at a low frequency runs its VMs slower with no Ready or Co-stop.
- "Cluster utilization is low, so contention cannot come from load" → one hot host is full while the cluster total is low.

## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-slow
retriever_guide: troubleshooting
up_front: 'Cluster Performance (%) is green, so the cluster is not slow'
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
steps:
- step: 1
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: Cluster Performance (%)
  test: {compare: the colour bands of Cluster Performance (%)}
  then: {done: 14}
- step: 2
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM CPU Ready
  test: ClusterComputeResource/Worst VM CPU Ready
  then: {done: 14}
- step: 3
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM CPU Co-stop
  test: ClusterComputeResource/Worst VM CPU Co-Stop
  then: {done: 14}
- step: 4
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Memory Latency
  test: ClusterComputeResource/Worst VM Memory Latency
  then: {done: 14}
- step: 5
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Disk Latency
  test: ClusterComputeResource/Worst VM Disk Latency
  then: {done: 14}
- step: 6
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM CPU Ready
  test: ClusterComputeResource/90th Percentile VM CPU Ready
  then: {done: 14}
- step: 7
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM CPU Co-stop
  test: ClusterComputeResource/90th Percentile VM CPU Co-Stop
  then: {done: 14}
- step: 8
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Memory Latency
  test: ClusterComputeResource/90th Percentile VM Memory Latency
  then: {done: 14}
- step: 9
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Disk Latency
  test: ClusterComputeResource/90th Percentile VM Disk Latency
  then: {done: 14}
- step: 10
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM CPU Used
  test: {compare: 'the base and maximum frequency of the CPU, and the other hosts of the cluster'}
  then: {done: 14}
- step: 11
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: Cluster Inter-Host Imbalance
  test: {compare: the other hosts of the cluster}
  then: {done: 14}
- step: 12
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM CPU Ready
  test: {compare: the other hosts of the cluster}
  then: {done: 14}
- step: 13
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Error Packets and Unknown Protocol Frames
  test: ClusterComputeResource/Highest ESXi Bad Network Packets
  then: {done: 14}
- step: 14
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the cluster, its hosts and its datastores in the window
  object: ClusterComputeResource
  then: {otherwise: 15}
- step: 15
  phase: cause
  kind: handoff
  flow: vsphere/object-types/esxi/esxi-slow
  relationship: cluster-esxi
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: cluster-rp}
  then: {otherwise: 16}
- step: 16
  phase: cause
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  compare: the other hosts of the cluster
  then: {otherwise: 17}
- step: 17
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  compare: the other hosts of the cluster
  then: {otherwise: 18}
- step: 18
  phase: cause
  kind: setting
  object: ClusterComputeResource
  path: DRS configuration and rules
  compare: the cluster configuration review
  then: {otherwise: 19}
- step: 19
  phase: cause
  kind: setting
  object: HostSystem
  path: Storage and network connectivity, BIOS, drivers and firmware
  compare: the other hosts of the cluster
  then: {otherwise: 20}
- step: 20
  phase: cause
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: HA failover or restart, DRS migrations, host maintenance mode or disconnect, lost path
  then: {otherwise: 21}
- step: 21
  phase: closing
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: a change after a vCenter or ESXi update, a cluster reconfiguration, a host added or removed
  then: {otherwise: 22}
- step: 22
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the cluster and the HA agent log of its hosts
  object: ClusterComputeResource
  keywords: DRS and HA entries with the cluster name, in the window
  unlikely: true
  then: {otherwise: 23}
- step: 23
  phase: closing
  kind: known-bug
  terms: vCenter and ESXi build, DRS, HA, driver, firmware
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/technology/cpu/troubleshooting/run-vs-used-gap
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/technology/cpu/concepts/power-states
- vsphere/tools/esxtop/cpu
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- vsphere/technology/network/metrics/host/errors
- sp5-framework/observability/aggregation
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/resource-pool/resource-pool-slow
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: Provider Objects > Performance > Cluster Performance (%) > Troubleshooting
corrections: []
review_notes:
- 'To check: step 3, a power cap in the host''s management controller. Source to read in full and cite: Broadcom KB article "All hosts are running at a reduced CPU clock speed" (https://knowledge.broadcom.com/external/article/431738, found by search on 2026-12-21; the page did not load for the fetch, so it is not read). Then add the cause to vsphere/technology/cpu/configuration/host-power-management with its version and date.'
- 'To check: the log file names of the closing log step (vmware.log, vmkernel, hostd, vobd, vpxd and the HA agent log) and the log sources of each object, against Broadcom TechDocs, section vSphere log files. No Agent E2 file names them yet; they are the usual files and have not been verified from a vendor page.'
status: draft
```

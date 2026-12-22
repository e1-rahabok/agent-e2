# Cluster is slow

## Symptom
- Cluster Performance (%) is yellow or worse, or several VMs of one cluster are slow in the same window, with or without contention ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md)).
- The cluster KPI quantifies contention, the work that waits. It does not measure speed, the work that runs slower. A cluster can be slow with the KPI green: the VMs run with no Ready or Co-stop, at a lower CPU frequency.
- This flow finds which VMs and which shared cause, of contention or of speed.

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1["1. Cluster Performance (%)"]
    S2[2. CPU slow]
    S3[3. Depth: Worst VM memory latency]
    S4[4. Depth: Worst VM disk latency]
    S5[5. Breadth: 90th percentile of VM memory latency]
    S6[6. Breadth: 90th percentile of VM disk latency]
    S7[7. ESXi error packets]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 --> S8[8. Active alerts]
  S2 -.-> H0[Cluster CPU slow]
  S8 --> S9[9. What the affected VMs share, then the child flow]
  S9 -.-> H1[ESXi host flow]
  S9 -.-> H2[Resource pool flow]
  S9 --> S10[10. ESXi power policy of the hosts]
  S10 --> S11[11. BIOS power profile and C-states]
  S11 --> S12[12. DRS settings and rules]
  S12 --> S13[13. Host differences]
  S13 --> S14[14. Events and tasks of known impact]
  S14 --> S15[15. Catch-all events and tasks]
  S15 --> S16[16. Log]
  S16 --> S17[17. Known bug]
  S17 --> END[Stop: the cause is outside the cluster, say so]
  click H0 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
```

## Checks, in order
Steps 1 to 7 are independent: read them in any order, then read every result before step 8. Steps 1 and 3 to 7 are metrics. Step 2 opens the Level 3 flow of the CPU, where the CPU metrics are read; the cluster has no memory or storage flow of its own yet, so the memory and disk latency rows stay here. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. Cluster Performance (%) (ClusterComputeResource). Read Cluster Performance (%). The score of the cluster and its colour bands ([`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md)). → step 8.
2. CPU slow (ClusterComputeResource). Open the flow → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](../../technology/cpu/troubleshooting/cluster-cpu-slow.md). It reads the worst and the 90th percentile VM CPU Ready and Co-stop, the host speed, the inter-host imbalance and the vSAN CPU Ready, and holds the other CPU causes. → step 8.
3. Depth: Worst VM memory latency (ClusterComputeResource). Read VM Memory Latency. Depth: the worst peak among all the VMs, Row `ClusterComputeResource/Worst VM Memory Latency`. Note the worst VM. → step 8.
4. Depth: Worst VM disk latency (ClusterComputeResource). Read VM Disk Latency. Depth: the worst peak among all the VMs, Row `ClusterComputeResource/Worst VM Disk Latency`. Note the worst VM. → step 8.
5. Breadth: 90th percentile of VM memory latency (ClusterComputeResource). Read VM Memory Latency. Breadth: the 90th percentile of the peaks among the VMs, Row `ClusterComputeResource/90th Percentile VM Memory Latency`. The breadth limit is lower than the depth limit. → step 8.
6. Breadth: 90th percentile of VM disk latency (ClusterComputeResource). Read VM Disk Latency. Breadth: the 90th percentile of the peaks among the VMs, Row `ClusterComputeResource/90th Percentile VM Disk Latency`. The breadth limit is lower than the depth limit. → step 8.
7. ESXi error packets (HostSystem). Read ESXi Network Error Packets and Unknown Protocol Frames. The error and dropped packets of each host ([`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md)). Row `ClusterComputeResource/Highest ESXi Bad Network Packets`. → step 8.
8. Active alerts (ClusterComputeResource). The vCenter alarms and the VCF Operations alerts on the cluster, its hosts and its datastores in the window. The platform has already drawn a conclusion; read it before the settings. → step 9.
9. What the affected VMs share (ClusterComputeResource). Breadth and depth are the two ends of one spectrum: read where the case falls. Depth rows not green with breadth rows green, under 10% of the VMs: the worst VMs are the cause, open the flow of their host → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md) or of their resource pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md). Breadth rows not green: look for what the slow VMs share before the hand-off: one host, one datastore, one resource pool, one port group, one setting. A shared host → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md); a shared pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md). No row not green and the VMs still slow: contention does not explain it, go on with the host speed, read in the CPU step 2. → step 10.
10. ESXi power policy (HostSystem). Low Power, or a Custom policy that lowers frequency, held a host below its base frequency, which the host speed in the Cluster CPU slow flow shows. Balanced is the default and usually costs little or no performance, so it is a cause only for a latency-sensitive workload that needs High Performance ([`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md)). Hosts of one cluster that differ show as one host slower than its peers. → step 11.
11. BIOS power profile and C-state settings (HostSystem). A profile that lowers frequency or sleeps cores adds latency ([`vsphere/object-types/esxi/configuration/bios-settings`](../esxi/configuration/bios-settings.md), [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md)). A power cap set in the management controller, possible when a power supply has failed, has the same effect (not yet confirmed from a vendor article, see review_notes). → step 12.
12. DRS settings and rules (ClusterComputeResource). The automation level and migration threshold, VM-host and VM-VM affinity rules that pin VMs together or apart, and unbalanced shares of VMs that are siblings of a resource pool ([`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md)). → step 13.
13. Host configuration differences (HostSystem). Storage or network not present on all hosts, and hosts that differ in BIOS, power policy, drivers or firmware ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../esxi/configuration/esxi-configuration-review.md)). A VM performs differently after a move to a different host. → step 14.
14. Events and tasks of known impact (ClusterComputeResource). An HA failover or restart, a burst of DRS migrations, a host in maintenance mode or disconnected, a host that lost a path. Each has a documented impact; read it against the time of the slowness. → step 15.
15. Catch-all events and tasks (ClusterComputeResource). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a cluster reconfiguration, a host added or removed. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 16.
16. Log (ClusterComputeResource). Search the vCenter Server log for the DRS and HA entries of the cluster, and the HA agent log of the hosts, in the window. A cluster has no log of its own. The chance of a hit is low because slowness rarely leaves a log line. → step 17.
17. Known bug (ClusterComputeResource). Search Broadcom knowledge base articles for known bugs of the vCenter and ESXi builds, DRS and HA, with the symptom words, and the driver and firmware versions of the hosts. Nothing found in any step → the cause is outside the cluster: say so.

## Order rationale
- The problem steps are independent: the cluster score, the CPU step that opens the Cluster CPU slow flow, the memory and disk latency rows (depth and breadth, which have no Level 3 flow of the cluster yet), and the error packets of the hosts.
- Depth and breadth are the two ends of one spectrum, so they are read together with no order between them.
- Alerts first among the causes, then the look for what the affected VMs share, before the hand-off to a child flow.
- The settings come next, one for each: the power policy, the BIOS profile, DRS and the host differences.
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
  then: {done: 8}
- step: 2
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
  then: {done: 8}
- step: 3
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Memory Latency
  test: ClusterComputeResource/Worst VM Memory Latency
  then: {done: 8}
- step: 4
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Disk Latency
  test: ClusterComputeResource/Worst VM Disk Latency
  then: {done: 8}
- step: 5
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Memory Latency
  test: ClusterComputeResource/90th Percentile VM Memory Latency
  then: {done: 8}
- step: 6
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: VM Disk Latency
  test: ClusterComputeResource/90th Percentile VM Disk Latency
  then: {done: 8}
- step: 7
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Error Packets and Unknown Protocol Frames
  test: ClusterComputeResource/Highest ESXi Bad Network Packets
  then: {done: 8}
- step: 8
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the cluster, its hosts and its datastores in the window
  object: ClusterComputeResource
  then: {otherwise: 9}
- step: 9
  phase: cause
  kind: handoff
  flow: vsphere/object-types/esxi/esxi-slow
  relationship: cluster-esxi
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: cluster-rp}
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  compare: the other hosts of the cluster
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  compare: the other hosts of the cluster
  then: {otherwise: 12}
- step: 12
  phase: cause
  kind: setting
  object: ClusterComputeResource
  path: DRS configuration and rules
  compare: the cluster configuration review
  then: {otherwise: 13}
- step: 13
  phase: cause
  kind: setting
  object: HostSystem
  path: Storage and network connectivity, BIOS, drivers and firmware
  compare: the other hosts of the cluster
  then: {otherwise: 14}
- step: 14
  phase: cause
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: HA failover or restart, DRS migrations, host maintenance mode or disconnect, lost path
  then: {otherwise: 15}
- step: 15
  phase: closing
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: a change after a vCenter or ESXi update, a cluster reconfiguration, a host added or removed
  then: {otherwise: 16}
- step: 16
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the cluster and the HA agent log of its hosts
  object: ClusterComputeResource
  keywords: DRS and HA entries with the cluster name, in the window
  unlikely: true
  then: {otherwise: 17}
- step: 17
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
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: Provider Objects > Performance > Cluster Performance (%) > Troubleshooting
corrections: []
review_notes:
- 'To check: step 10, a power cap in the host''s management controller. Source to read in full and cite: Broadcom KB article "All hosts are running at a reduced CPU clock speed" (https://knowledge.broadcom.com/external/article/431738, found by search on 2026-12-21; the page did not load for the fetch, so it is not read). Then add the cause to vsphere/technology/cpu/configuration/host-power-management with its version and date.'
status: draft
```

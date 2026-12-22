# ESXi host is slow

## Symptom
- The VMs of one host are slow, or ESXi Performance (%) is yellow or worse ([`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md)). The VMs of other hosts in the cluster are fine.
- ESXi is a provider with no contention of its own: its contention is the contention of its VMs. A host can also be slow with no contention: every VM runs, at a lower speed ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md)).
- Several hosts or the whole cluster are slow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1["1. ESXi Performance (%)"]
    S2[2. CPU slow]
    S3[3. Memory slow]
    S4[4. Storage slow]
    S5[5. ESXi bad network packets]
    S6[6. ESXi error packets]
  end
  S1 & S2 & S3 & S4 & S5 & S6 --> S7[7. Active alerts]
  S2 -.-> H1[ESXi CPU slow]
  S3 -.-> H2[ESXi Memory slow]
  S4 -.-> H3[ESXi Storage slow]
  S7 --> S8[8. What the affected VMs share, and the children]
  S8 -.-> H4[VM Memory slow]
  S8 -.-> H5[Resource pool flow]
  S8 -.-> H6[Datastore flow]
  S8 -.-> H7[Port group flow]
  S8 -.-> H8[VM flow]
  S8 --> S9[9. ESXi power policy]
  S9 --> S10[10. BIOS power profile and C-states]
  S10 --> S11[11. Host against its peers]
  S11 --> S12[12. Events and tasks of known impact]
  S12 --> S13[13. Catch-all events and tasks]
  S13 --> S14[14. Log]
  S14 --> S15[15. Known bug]
  S15 --> END[Stop: the cause is outside the host, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click H7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click H8 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
Steps 1 to 6 are independent: read them in any order, then read every result before step 7. Steps 1, 5 and 6 are metrics. Steps 2 to 4 each open the Level 3 flow of one technology, where the metrics of that technology are read. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. ESXi Performance (%) (HostSystem). Read ESXi Performance (%). The score of the host and its colour bands ([`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md)). → step 7.
2. CPU slow (HostSystem). Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). It reads the worst and the 90th percentile VM CPU Ready and Co-stop, the host speed and the Core Utilization, and holds the other CPU causes. → step 7.
3. Memory slow (HostSystem). Open the flow → [`vsphere/technology/memory/esxi-memory-slow`](../../technology/memory/esxi-memory-slow.md). It reads the worst and the 90th percentile VM memory latency, the memory state and the memory reclaimed, and holds the other memory causes. → step 7.
4. Storage slow (HostSystem). Open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md). It reads the worst and the 90th percentile VM disk latency, the kernel and device latency and the throughput, and holds the other storage causes. → step 7.
5. ESXi bad network packets (HostSystem). Read ESXi Network Packets Dropped. The dropped packets of the host ([`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md)). Row `HostSystem/ESXi Bad Network Packets`. → step 7.
6. ESXi error packets (HostSystem). Read ESXi Network Error Packets and Unknown Protocol Frames. The error packets of the host ([`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md)). Row `HostSystem/ESXi Bad Network Packets`. → step 7.
7. Active alerts (HostSystem). The vCenter alarms and the VCF Operations alerts on the host, its datastores and its network in the window, including the hardware alarms. The platform has already drawn a conclusion; read it before the settings. → step 8.
8. What the affected VMs share, and the children (HostSystem). Bad network packets: read [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md) for the cause; the host has no network flow of its own. Before the hand-off to a child, look for what the affected VMs share (a resource pool, a datastore, a port group). Breadth points to the shared object: one pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md); one datastore across hosts → [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md); one port group across hosts → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md). Depth points to one VM: memory latency → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md); any other complaint → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). → step 9.
9. ESXi power policy (HostSystem). Low Power, or a Custom policy that lowers frequency, held the host below its base frequency, which the host speed of step 2 shows. Balanced is the default and usually costs little or no performance, so it is a cause only for a latency-sensitive workload that needs High Performance ([`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md)). → step 10.
10. BIOS power profile and C-state settings (HostSystem). A profile that lowers frequency or sleeps cores adds latency ([`vsphere/object-types/esxi/configuration/bios-settings`](configuration/bios-settings.md), [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md)). → step 11.
11. The host against its peers in the cluster (HostSystem). BIOS version, drivers and firmware ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md)). A host that differs from its peers makes the same VM perform differently after a move. → step 12.
12. Events and tasks of known impact (HostSystem). The host in or out of maintenance mode, a lost path or a lost datastore connection, a hardware sensor event, a driver or firmware change. Each has a documented impact; read it against the time of the slowness. → step 13.
13. Catch-all events and tasks (HostSystem). Search the vCenter events and tasks of the window for changes no step above covers: a change after an ESXi update, a host reconfiguration, a hardware replacement. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 14.
14. Log (HostSystem). Search the vmkernel log, the hostd log and the vobd log of the host for errors and warnings in the window. The chance of a hit is low because slowness rarely leaves a log line. → step 15.
15. Known bug (HostSystem). Search Broadcom knowledge base articles for known bugs of the ESXi build, the drivers and the firmware, with the symptom words. Nothing found in any step → the cause is outside the host: say so.

## Order rationale
- The problem steps are independent: the host score, one step for each technology that has a Level 3 flow (CPU, memory, storage), and the two network packet metrics, which have no Level 3 flow yet. The Level 3 flow of a technology reads the depth rows (the worst VM) and the breadth rows (the 90th percentile of the VMs) together, with the host speed, utilization, memory state and device latency of that technology.
- Alerts first among the causes, then the look for what the affected VMs share, before the hand-off to a child flow.
- The settings come next, one for each: the power policy, the BIOS profile and the host against its peers.
- Catch-all events, the log and the knowledge base come last, the same for every object.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Many VMs wait, one sub-metric red | Contention of that resource | The detail flow of that sub-metric. |
| VMs slow, KPI green, host frequency far below base | ESXi power policy Low Power or Custom, or a BIOS profile that holds the CPU at a low frequency | Move the policy back to Balanced and the BIOS to OS controlled; re-read %A/MPERF. |
| One host slower than its peers | The host differs in power policy, BIOS profile, drivers or firmware | Make the host identical to its peers. |

## Misconceptions
- "ESXi Performance (%) is green, so the host is not slow" → the KPI measures contention only. A host held at a low frequency runs its VMs slower with no Ready or Co-stop.
- "The host's average Ready is low, so no VM waits" → the average hides the worst VM; read the worst VM and the 90th percentile.

## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-slow
retriever_guide: troubleshooting
up_front: 'ESXi Performance (%) is green, so the host is not slow'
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
- HostSystem
steps:
- step: 1
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Performance (%)
  test: {compare: the colour bands of ESXi Performance (%)}
  then: {done: 7}
- step: 2
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
  then: {done: 7}
- step: 3
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/esxi-memory-slow
  then: {done: 7}
- step: 4
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
  then: {done: 7}
- step: 5
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
  then: {done: 7}
- step: 6
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Error Packets and Unknown Protocol Frames
  test: HostSystem/ESXi Bad Network Packets
  then: {done: 7}
- step: 7
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the host, its datastores and its network in the window
  object: HostSystem
  then: {otherwise: 8}
- step: 8
  phase: cause
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  relationship: esxi-vm
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: esxi-rp}
  - {flow: vsphere/object-types/datastore/datastore-slow, relationship: esxi-ds}
  - {flow: vsphere/object-types/distributed-port-group/port-group-slow, relationship: esxi-pg}
  - {flow: vsphere/object-types/vm/troubleshooting/vm-slow, relationship: esxi-vm}
  then: {otherwise: 9}
- step: 9
  phase: cause
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  compare: the other hosts of the cluster
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  compare: the other hosts of the cluster
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS version, drivers and firmware
  compare: the other hosts of the cluster and the compatibility guide
  then: {otherwise: 12}
- step: 12
  phase: cause
  kind: event
  object: HostSystem
  window: the slow window
  search: maintenance mode, lost path, lost datastore connection, hardware sensor, driver or firmware change
  then: {otherwise: 13}
- step: 13
  phase: closing
  kind: event
  object: HostSystem
  window: the slow window
  search: a change after an ESXi update, a host reconfiguration, a hardware replacement
  then: {otherwise: 14}
- step: 14
  phase: closing
  kind: log
  file: vmkernel log, hostd log and vobd log of the host
  object: HostSystem
  keywords: errors and warnings, link, path and driver lines, in the window
  unlikely: true
  then: {otherwise: 15}
- step: 15
  phase: closing
  kind: known-bug
  terms: ESXi build, driver, firmware, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/object-types/esxi/esxi-performance
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/object-types/datastore/datastore-slow
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/host/errors
- vsphere/tools/esxtop/cpu
- vsphere/technology/cpu/troubleshooting/run-vs-used-gap
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/technology/cpu/concepts/power-states
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/memory/metrics/host/state
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/technology/memory/metrics/host/ballooned
- vsphere/technology/memory/metrics/host/swap-used
- vsphere/technology/storage/metrics/host/adapter-and-path
- vsphere/technology/storage/metrics/host/datastore
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
status: draft
```

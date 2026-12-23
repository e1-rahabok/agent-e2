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
    S5[5. Network slow]
  end
  S1 & S2 & S3 & S4 & S5 --> S6[6. Active alerts]
  S2 -.-> H1[ESXi CPU slow]
  S3 -.-> H2[ESXi Memory slow]
  S4 -.-> H3[ESXi Storage slow]
  S5 -.-> H9[ESXi Network slow]
  S6 --> S7[7. What the affected VMs share, and the children]
  S7 -.-> H4[VM Memory slow]
  S7 -.-> H5[Resource pool flow]
  S7 -.-> H6[Datastore flow]
  S7 -.-> H7[Port group flow]
  S7 -.-> H8[VM flow]
  S7 --> S8[8. ESXi power policy]
  S8 --> S9[9. BIOS power profile and C-states]
  S9 --> S10[10. Host against its peers]
  S10 --> S11[11. Events and tasks of known impact]
  S11 --> S12[12. Catch-all events and tasks]
  S12 --> S13[13. Log]
  S13 --> S14[14. Known bug]
  S14 --> END[Stop: the cause is outside the host, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click H9 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click H7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click H8 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
Do steps 1 to 5 in any order, because no step depends on another. Read all their results before you start step 6. Step 1 reads a metric. Steps 2 to 5 each open the flow of one technology. That flow compares the metrics of the technology with the `kpi` rows of `catalog/thresholds-performance`. When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. ESXi Performance (%) (HostSystem).
   - Read ESXi Performance (%), the score of the host, and its colour band. See [`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md).
   - After steps 1 to 5, go to → step 6.
2. CPU slow (HostSystem).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). It reads the worst and the 90th percentile VM CPU Ready and VM CPU Co-stop, the host speed and the ESXi CPU Core Utilization. It also checks the other CPU causes.
   - After steps 1 to 5, go to → step 6.
3. Memory slow (HostSystem).
   - Open the flow → [`vsphere/technology/memory/esxi-memory-slow`](../../technology/memory/esxi-memory-slow.md). It reads the worst and the 90th percentile VM Memory Latency, the ESXi Memory State and the reclaimed memory. It also checks the other memory causes.
   - After steps 1 to 5, go to → step 6.
4. Storage slow (HostSystem).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md). It reads the worst and the 90th percentile VM Disk Latency, the kernel latency, the device latency and the throughput. It also checks the other storage causes.
   - After steps 1 to 5, go to → step 6.
5. Network slow (HostSystem).
   - Open the flow → [`vsphere/technology/network/esxi-network-slow`](../../technology/network/esxi-network-slow.md). It reads the dropped packets, the error packets and the throughput of each physical adapter. It also checks the network causes.
   - After steps 1 to 5, go to → step 6.
6. Active alerts (HostSystem).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the host, its datastores and its network. Include the hardware alarms.
   - Read the alerts before you read the settings. Reason: an alert is a conclusion that the platform has already made.
   - Go to → step 7.
7. What the affected VMs share, and the children (HostSystem).
   - Before you open another flow, find what the affected VMs share: a resource pool, a datastore or a port group. Many affected VMs (breadth) point to an object that they share.
   - If the affected VMs share one resource pool, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - If they share one datastore and run on several hosts, open the flow → [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md).
   - If they share one port group and run on several hosts, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md).
   - If only one VM is affected (depth) and its memory latency is high, open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md).
   - If only one VM is affected and it has any other complaint, open the flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md).
   - Go to → step 8.
8. ESXi power policy (HostSystem).
   - Read the power policy of the host. See [`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md).
   - If the policy is Low Power, or a Custom policy that lowers the frequency, look at the host speed from step 2. A host speed below the base frequency shows that the policy held the host back.
   - If the policy is Balanced, it is a cause only for a latency-sensitive workload that needs High Performance. Reason: Balanced is the default, and it usually costs little or no performance.
   - Go to → step 9.
9. BIOS power profile and C-state settings (HostSystem).
   - Read the power profile and the C-state settings in the BIOS. See [`vsphere/object-types/esxi/configuration/bios-settings`](configuration/bios-settings.md) and [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md).
   - Reason: a profile that lowers the frequency or puts cores to sleep adds latency.
   - Go to → step 10.
10. The host against its peers in the cluster (HostSystem).
   - Compare the BIOS version, the drivers and the firmware of the host with the other hosts of the cluster. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md).
   - Reason: on a host that differs from its peers, the same VM performs differently after a move.
   - Go to → step 11.
11. Events and tasks of known impact (HostSystem).
   - Search the events and tasks of the host for a change into or out of maintenance mode, and for a lost path or a lost datastore connection.
   - Search for a hardware sensor event, and for a change of a driver or the firmware.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance.
   - Go to → step 12.
12. Catch-all events and tasks (HostSystem).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after an ESXi update, a host reconfiguration, a hardware replacement.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.
   - Go to → step 13.
13. Log (HostSystem).
   - Search the vmkernel log, the hostd log and the vobd log of the host for errors and warnings in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 14.
14. Known bug (HostSystem).
   - Search the Broadcom knowledge base for known bugs of the ESXi build, the drivers and the firmware. Add the words of the complaint.
   - If no step found a cause, say that the cause is outside the host.

## Order rationale
- The problem steps are independent: the host score, and one step for each technology. The flow of a technology reads the depth rows (the worst VM) and the breadth rows (the 90th percentile of the VMs) together, with the host speed, utilization, memory state, device latency and adapter errors of that technology.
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
  then: {done: 6}
- step: 2
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
  then: {done: 6}
- step: 3
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/esxi-memory-slow
  then: {done: 6}
- step: 4
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
  then: {done: 6}
- step: 5
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/esxi-network-slow
  then: {done: 6}
- step: 6
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the host, its datastores and its network in the window
  object: HostSystem
  then: {otherwise: 7}
- step: 7
  phase: cause
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  relationship: esxi-vm
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: esxi-rp}
  - {flow: vsphere/object-types/datastore/datastore-slow, relationship: esxi-ds}
  - {flow: vsphere/object-types/distributed-port-group/port-group-slow, relationship: esxi-pg}
  - {flow: vsphere/object-types/vm/troubleshooting/vm-slow, relationship: esxi-vm}
  then: {otherwise: 8}
- step: 8
  phase: cause
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  compare: the other hosts of the cluster
  then: {otherwise: 9}
- step: 9
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  compare: the other hosts of the cluster
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS version, drivers and firmware
  compare: the other hosts of the cluster and the compatibility guide
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: event
  object: HostSystem
  window: the slow window
  search: maintenance mode, lost path, lost datastore connection, hardware sensor, driver or firmware change
  then: {otherwise: 12}
- step: 12
  phase: closing
  kind: event
  object: HostSystem
  window: the slow window
  search: a change after an ESXi update, a host reconfiguration, a hardware replacement
  then: {otherwise: 13}
- step: 13
  phase: closing
  kind: log
  file: vmkernel log, hostd log and vobd log of the host
  object: HostSystem
  keywords: errors and warnings, link, path and driver lines, in the window
  unlikely: true
  then: {otherwise: 14}
- step: 14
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
- vsphere/technology/network/esxi-network-slow
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
status: draft
```

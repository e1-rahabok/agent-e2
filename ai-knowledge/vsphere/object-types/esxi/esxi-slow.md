# ESXi host is slow

## Symptom
- The VMs of one host are slow, or ESXi Performance (%) is yellow or worse ([`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md)). The VMs of other hosts in the cluster are fine.
- ESXi is a provider with no contention of its own: its contention is the contention of its VMs. A host can also be slow with no contention: every VM runs, at a lower speed ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md)).
- Several hosts or the whole cluster are slow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. ESXi Performance (%)]
    S2[2. Depth: Worst VM CPU Ready]
    S3[3. Depth: Worst VM CPU Co-stop]
    S4[4. Depth: Worst VM memory latency]
    S5[5. Depth: Worst VM disk latency]
    S6[6. Breadth: 90th percentile of VM CPU Ready]
    S7[7. Breadth: 90th percentile of VM CPU Co-stop]
    S8[8. Breadth: 90th percentile of VM memory latency]
    S9[9. Breadth: 90th percentile of VM disk latency]
    S10[10. Memory reclaimed]
    S11[11. ESXi bad network packets]
    S12[12. ESXi error packets]
    S13[13. Disk kernel latency]
    S14[14. Disk device latency]
    S15[15. Host speed]
    S16[16. Core Utilization]
    S17[17. Memory state]
    S18[18. Device and path throughput]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 & S10 & S11 & S12 & S13 & S14 & S15 & S16 & S17 & S18 --> S19[19. Active alerts]
  S19 --> S20[20. Technology flows and the children]
  S20 -.-> H1[CPU flow]
  S20 -.-> H2[VM memory flow]
  S20 -.-> H3[Memory pressure flow]
  S20 -.-> H4[Storage latency flow]
  S20 -.-> H5[Resource pool flow]
  S20 -.-> H6[Datastore flow]
  S20 -.-> H7[Port group flow]
  S20 -.-> H8[VM flow]
  S20 --> S21[21. ESXi power policy]
  S21 --> S22[22. BIOS power profile and C-states]
  S22 --> S23[23. Host against its peers]
  S23 --> S24[24. Events and tasks of known impact]
  S24 --> S25[25. Catch-all events and tasks]
  S25 --> S26[26. Log]
  S26 --> S27[27. Known bug]
  S27 --> END[Stop: the cause is outside the host, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high.md" "ESXi CPU contention is high" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-latency-high.md" "VM memory latency (contention) is high" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-pressure.md" "ESXi memory pressure reclaims memory from VMs" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/host-storage-latency.md" "ESXi storage latency is high" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click H7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click H8 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
Steps 1 to 18 are independent: read them in any order, then read every result before step 19. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. ESXi Performance (%) (HostSystem). Read ESXi Performance (%). The score of the host and its colour bands ([`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md)). → step 19.
2. Depth: Worst VM CPU Ready (HostSystem). Read VM CPU Ready. Depth: the worst peak among the VMs, never the host average, which hides the VM that suffers. Row `HostSystem/Worst VM CPU Ready`. → step 19.
3. Depth: Worst VM CPU Co-stop (HostSystem). Read VM CPU Co-stop. Depth: the worst peak among the VMs, never the host average, which hides the VM that suffers. Row `HostSystem/Worst VM CPU Co-Stop`. → step 19.
4. Depth: Worst VM memory latency (HostSystem). Read VM Memory Latency. Depth: the worst peak among the VMs, never the host average, which hides the VM that suffers. Row `HostSystem/Worst VM Memory Latency`. → step 19.
5. Depth: Worst VM disk latency (HostSystem). Read VM Disk Latency. Depth: the worst peak among the VMs, never the host average, which hides the VM that suffers. Row `HostSystem/Worst VM Disk Latency`. → step 19.
6. Breadth: 90th percentile of VM CPU Ready (HostSystem). Read VM CPU Ready. Breadth: the 90th percentile of the peaks among the VMs, Row `HostSystem/90th Percentile VM CPU Ready`. The breadth limit is lower than the depth limit. → step 19.
7. Breadth: 90th percentile of VM CPU Co-stop (HostSystem). Read VM CPU Co-stop. Breadth: the 90th percentile of the peaks among the VMs, Row `HostSystem/90th Percentile VM CPU Co-Stop`. The breadth limit is lower than the depth limit. → step 19.
8. Breadth: 90th percentile of VM memory latency (HostSystem). Read VM Memory Latency. Breadth: the 90th percentile of the peaks among the VMs, Row `HostSystem/90th Percentile VM Memory Latency`. The breadth limit is lower than the depth limit. → step 19.
9. Breadth: 90th percentile of VM disk latency (HostSystem). Read VM Disk Latency. Breadth: the 90th percentile of the peaks among the VMs, Row `HostSystem/90th Percentile VM Disk Latency`. The breadth limit is lower than the depth limit. → step 19.
10. Memory reclaimed (HostSystem). Read ESXi Memory Ballooned. Memory the host reclaims from its VMs by ballooning ([`vsphere/technology/memory/metrics/host/ballooned`](../../technology/memory/metrics/host/ballooned.md)), with the compressed and swapped memory of the host ([`vsphere/technology/memory/metrics/host/swap-used`](../../technology/memory/metrics/host/swap-used.md)). → step 19.
11. ESXi bad network packets (HostSystem). Read ESXi Network Packets Dropped. The dropped packets of the host ([`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md)). Row `HostSystem/ESXi Bad Network Packets`. → step 19.
12. ESXi error packets (HostSystem). Read ESXi Network Error Packets and Unknown Protocol Frames. The error packets of the host ([`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md)). Row `HostSystem/ESXi Bad Network Packets`. → step 19.
13. Disk kernel latency (HostSystem). Read ESXi Disk (device) metrics. The kernel latency of each device and datastore on the host ([`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md)). High kernel latency is queuing inside ESXi. → step 19.
14. Disk device latency (HostSystem). Read ESXi Disk (device) metrics. The device latency of each device and datastore on the host. High device latency is the array or the fabric. → step 19.
15. Host speed (HostSystem). Read VM CPU Used. The actual frequency of each physical CPU against the base and maximum frequency of the CPU: the gap between VM CPU Used and VM CPU Run, and esxtop %A/MPERF ([`vsphere/tools/esxtop/cpu`](../../tools/esxtop/cpu.md), [`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](../../technology/cpu/troubleshooting/run-vs-used-gap.md)). A host held well below its base frequency runs every VM on it slower with no contention. → step 19.
16. Core Utilization (HostSystem). Read ESXi CPU Core Utilization. The utilization of the physical cores ([`vsphere/technology/cpu/metrics/host/core-utilization`](../../technology/cpu/metrics/host/core-utilization.md)). A full host explains contention found in the Ready and Co-stop steps. → step 19.
17. Memory state (HostSystem). Read ESXi Memory State. The memory state of the host ([`vsphere/technology/memory/metrics/host/state`](../../technology/memory/metrics/host/state.md)). A state below high means the host reclaims memory. → step 19.
18. Device and path throughput (HostSystem). Read ESXi Datastore metrics (host view). The throughput of each datastore and path of the host ([`vsphere/technology/storage/metrics/host/adapter-and-path`](../../technology/storage/metrics/host/adapter-and-path.md)). → step 19.
19. Active alerts (HostSystem). The vCenter alarms and the VCF Operations alerts on the host, its datastores and its network in the window, including the hardware alarms. The platform has already drawn a conclusion; read it before the settings. → step 20.
20. Technology flows (HostSystem). The metrics that are not green point to a flow. CPU Ready or Co-stop → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high`](../../technology/cpu/troubleshooting/esxi-cpu-contention-high.md). Memory latency → [`vsphere/technology/memory/vm-memory-latency-high`](../../technology/memory/vm-memory-latency-high.md); memory reclaimed → [`vsphere/technology/memory/esxi-memory-pressure`](../../technology/memory/esxi-memory-pressure.md). Disk latency → [`vsphere/technology/storage/troubleshooting/host-storage-latency`](../../technology/storage/troubleshooting/host-storage-latency.md). Bad network packets: read [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md) for the cause. Before the hand-off to a child, look for what the affected VMs share (a resource pool, a datastore, a port group). Breadth points to the shared object: one pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md); one datastore across hosts → [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md); one port group across hosts → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md). Depth points to one VM → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). → step 21.
21. ESXi power policy (HostSystem). Low Power, or a Custom policy that lowers frequency, held the host below its base frequency in step 15. Balanced is the default and usually costs little or no performance, so it is a cause only for a latency-sensitive workload that needs High Performance ([`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md)). → step 22.
22. BIOS power profile and C-state settings (HostSystem). A profile that lowers frequency or sleeps cores adds latency ([`vsphere/object-types/esxi/configuration/bios-settings`](configuration/bios-settings.md), [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md)). → step 23.
23. The host against its peers in the cluster (HostSystem). BIOS version, drivers and firmware ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md)). A host that differs from its peers makes the same VM perform differently after a move. → step 24.
24. Events and tasks of known impact (HostSystem). The host in or out of maintenance mode, a lost path or a lost datastore connection, a hardware sensor event, a driver or firmware change. Each has a documented impact; read it against the time of the slowness. → step 25.
25. Catch-all events and tasks (HostSystem). Search the vCenter events and tasks of the window for changes no step above covers: a change after an ESXi update, a host reconfiguration, a hardware replacement. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 26.
26. Log (HostSystem). Search the vmkernel log, the hostd log and the vobd log of the host for errors and warnings in the window. The chance of a hit is low because slowness rarely leaves a log line. → step 27.
27. Known bug (HostSystem). Search Broadcom knowledge base articles for known bugs of the ESXi build, the drivers and the firmware, with the symptom words. Nothing found in any step → the cause is outside the host: say so.

## Order rationale
- The depth and breadth rows are two ends of one spectrum, so they are read together with no order between them. The host score does not measure speed, so the frequency step is a problem step too.
- Alerts first among the causes, then the technology flows and the look for what the affected VMs share, before the hand-off to a child flow.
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
  then: {done: 19}
- step: 2
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM CPU Ready
  test: HostSystem/Worst VM CPU Ready
  then: {done: 19}
- step: 3
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM CPU Co-stop
  test: HostSystem/Worst VM CPU Co-Stop
  then: {done: 19}
- step: 4
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM Memory Latency
  test: HostSystem/Worst VM Memory Latency
  then: {done: 19}
- step: 5
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM Disk Latency
  test: HostSystem/Worst VM Disk Latency
  then: {done: 19}
- step: 6
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM CPU Ready
  test: HostSystem/90th Percentile VM CPU Ready
  then: {done: 19}
- step: 7
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM CPU Co-stop
  test: HostSystem/90th Percentile VM CPU Co-Stop
  then: {done: 19}
- step: 8
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM Memory Latency
  test: HostSystem/90th Percentile VM Memory Latency
  then: {done: 19}
- step: 9
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM Disk Latency
  test: HostSystem/90th Percentile VM Disk Latency
  then: {done: 19}
- step: 10
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Memory Ballooned
  test: {compare: the memory state of the host (step 17) and the other hosts}
  then: {done: 19}
- step: 11
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
  then: {done: 19}
- step: 12
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Error Packets and Unknown Protocol Frames
  test: HostSystem/ESXi Bad Network Packets
  then: {done: 19}
- step: 13
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-kernel-latency
  then: {done: 19}
- step: 14
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-device-latency
  then: {done: 19}
- step: 15
  phase: problem
  kind: metric
  object: HostSystem
  metric: VM CPU Used
  test: {compare: the base and maximum frequency of the CPU}
  then: {done: 19}
- step: 16
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi CPU Core Utilization
  test: {compare: the other hosts of the cluster}
  then: {done: 19}
- step: 17
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Memory State
  test: {compare: the memory state bands of the host}
  then: {done: 19}
- step: 18
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Datastore metrics (host view)
  test: {compare: the other hosts of the cluster and the link speed}
  then: {done: 19}
- step: 19
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the host, its datastores and its network in the window
  object: HostSystem
  then: {otherwise: 20}
- step: 20
  phase: cause
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high
  handoffs:
  - {flow: vsphere/technology/memory/vm-memory-latency-high, relationship: esxi-vm}
  - {flow: vsphere/technology/memory/esxi-memory-pressure}
  - {flow: vsphere/technology/storage/troubleshooting/host-storage-latency}
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: esxi-rp}
  - {flow: vsphere/object-types/datastore/datastore-slow, relationship: esxi-ds}
  - {flow: vsphere/object-types/distributed-port-group/port-group-slow, relationship: esxi-pg}
  - {flow: vsphere/object-types/vm/troubleshooting/vm-slow, relationship: esxi-vm}
  then: {otherwise: 21}
- step: 21
  phase: cause
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  compare: the other hosts of the cluster
  then: {otherwise: 22}
- step: 22
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  compare: the other hosts of the cluster
  then: {otherwise: 23}
- step: 23
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS version, drivers and firmware
  compare: the other hosts of the cluster and the compatibility guide
  then: {otherwise: 24}
- step: 24
  phase: cause
  kind: event
  object: HostSystem
  window: the slow window
  search: maintenance mode, lost path, lost datastore connection, hardware sensor, driver or firmware change
  then: {otherwise: 25}
- step: 25
  phase: closing
  kind: event
  object: HostSystem
  window: the slow window
  search: a change after an ESXi update, a host reconfiguration, a hardware replacement
  then: {otherwise: 26}
- step: 26
  phase: closing
  kind: log
  file: vmkernel log, hostd log and vobd log of the host
  object: HostSystem
  keywords: errors and warnings, link, path and driver lines, in the window
  unlikely: true
  then: {otherwise: 27}
- step: 27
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
- vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high
- vsphere/technology/memory/vm-memory-latency-high
- vsphere/technology/memory/esxi-memory-pressure
- vsphere/technology/storage/troubleshooting/host-storage-latency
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
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: the log file names of the closing log step (vmware.log, vmkernel, hostd, vobd, vpxd and the HA agent log) and the log sources of each object, against Broadcom TechDocs, section vSphere log files. No Agent E2 file names them yet; they are the usual files and have not been verified from a vendor page.'
status: draft
```

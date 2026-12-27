# ESXi host is slow

## Symptom
- The VMs of one host are slow, or ESXi Performance (%) is yellow or worse ([`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md)). The VMs of other hosts in the cluster are fine.
- The host is not performing when one of its VMs faces contention. ESXi is a provider with no contention of its own: its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). The score says what, and the steps below look for why: the cause may lie outside the host.
- A host can also be slow with no contention: every VM runs, at a lower speed.
- Several hosts or the whole cluster are slow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  subgraph Entry["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Problem["2. Problem"]
    S21["2.1 ESXi Performance (%)"]
    S22["2.2 CPU slow"]
    S23["2.3 Memory slow"]
    S24["2.4 Storage slow"]
    S25["2.5 Network slow"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 What the affected VMs share, and the children"]
    S32["3.2 Host against its peers"]
    S33["3.3 Events and tasks of known impact"]
  end
  subgraph Closing["4. Closing"]
    S41["4.1 Catch-all events and tasks"]
    S42["4.2 Log"]
    S43["4.3 Known bug"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S41 ~~~ S42 ~~~ S43
  S31 -->|one VM, memory latency high| TA["VM Memory slow"]
  S31 -->|one resource pool| TB["Resource pool is slow"]
  S31 -->|one datastore, several hosts| TC["Datastore is slow"]
  S31 -->|one port group, several hosts| TD["Port group is slow"]
  S31 -->|one VM, other complaint| TE["Users say the VM is slow"]
  click S22 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click S23 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click S24 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click S25 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click TD "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.1 reads a metric. Steps 2.2 to 2.5 each open the flow of one technology. That flow compares the metrics of the technology with the `kpi` rows of `catalog/thresholds-performance`.

### 1. Alerts

1.1 Active alerts (HostSystem).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the host, its datastores and its network. Include the hardware alarms.
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.

### 2. Problem
Do this phase in every case.

2.1 ESXi Performance (%) (HostSystem).
   - Read ESXi Performance (%), the score of the host, and its colour band. See [`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md).

2.2 CPU slow (HostSystem).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). It reads the worst and the 90th percentile VM CPU Ready and VM CPU Co-stop, the host speed and the ESXi CPU Core Utilization. It also checks the other CPU causes.

2.3 Memory slow (HostSystem).
   - Open the flow → [`vsphere/technology/memory/esxi-memory-slow`](../../technology/memory/esxi-memory-slow.md). It reads the worst and the 90th percentile VM Memory Latency, the ESXi Memory State and the reclaimed memory. It also checks the other memory causes.

2.4 Storage slow (HostSystem).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md). It reads the worst and the 90th percentile VM Disk Latency, the kernel latency, the device latency and the throughput. It also checks the other storage causes.

2.5 Network slow (HostSystem).
   - Open the flow → [`vsphere/technology/network/esxi-network-slow`](../../technology/network/esxi-network-slow.md). It reads the dropped packets, the error packets and the throughput of each physical adapter. It also checks the network causes.

### 3. Cause
Do this phase in every case. Read the results of phase 2 first.

3.1 What the affected VMs share, and the children (HostSystem).
   - Before you open another flow, find what the affected VMs share: a resource pool, a datastore or a port group. Many affected VMs (breadth) point to an object that they share.
   - If the affected VMs share one resource pool, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - If they share one datastore and run on several hosts, open the flow → [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md).
   - If they share one port group and run on several hosts, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md).
   - If only one VM is affected (depth) and its memory latency is high, open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md).
   - If only one VM is affected and it has any other complaint, open the flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md).

3.2 The host against its peers in the cluster (HostSystem).
   - Compare the BIOS version, the drivers and the firmware of the host with the other hosts of the cluster. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md).
   - Reason: on a host that differs from its peers, the same VM performs differently after a move.

3.3 Events and tasks of known impact (HostSystem).
   - Search the events and tasks of the host for a change into or out of maintenance mode, and for a lost path or a lost datastore connection.
   - Search for a hardware sensor event, and for a change of a driver or the firmware.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance.

### 4. Closing
Do this phase in every case.

4.1 Catch-all events and tasks (HostSystem).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after an ESXi update, a host reconfiguration, a hardware replacement.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.

4.2 Log (HostSystem).
   - Search the vmkernel log, the hostd log and the vobd log of the host for errors and warnings in the slow period.
   - Search the vmkernel log for "TSC disabled as reference timer", from the last start of the host and not only in the slow period. The TSC is the time stamp counter of the CPU.
   - If the vmkernel log has this line, it is a possible cause and no proof. Reads of the TSC in the VMs of this host can be slower, and an application that reads the time very often can become slow. Compare the ESXi release and the hardware with Broadcom KB 321363.
   - The chance of a hit is low, because slowness rarely leaves a log line.

4.3 Known bug (HostSystem).
   - Search the Broadcom knowledge base for known bugs of the ESXi build, the drivers and the firmware. Add the words of the complaint.
   - If no step found a cause, say that the cause is outside the host.

## Order rationale
- The active alerts come first: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
- The problem steps are independent: the host score, and one step for each technology. The flow of a technology reads the depth rows (the worst VM) and the breadth rows (the 90th percentile of the VMs) together, with the host speed, utilization, memory state, device latency and adapter errors of that technology.
- After the problem steps, the look for what the affected VMs share, before the hand-off to a child flow.
- The setting of this host comes next: the host against its peers. The power policy, the BIOS power profile and Hyper-Threading are read in ESXi CPU slow, because they are CPU settings.
- Catch-all events, the log and the knowledge base come last, the same for every object.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Many VMs wait, and only one sub-metric is red | Contention of that resource | The detail flow of that sub-metric. |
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
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the host, its datastores and its network in the window
  object: HostSystem
- step: '2.1'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Performance (%)
  test: {compare: the colour bands of ESXi Performance (%)}
- step: '2.2'
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- step: '2.3'
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/esxi-memory-slow
- step: '2.4'
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
- step: '2.5'
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/esxi-network-slow
- step: '3.1'
  phase: cause
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  relationship: esxi-vm
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: esxi-rp}
  - {flow: vsphere/object-types/datastore/datastore-slow, relationship: esxi-ds}
  - {flow: vsphere/object-types/distributed-port-group/port-group-slow, relationship: esxi-pg}
  - {flow: vsphere/object-types/vm/troubleshooting/vm-slow, relationship: esxi-vm}
- step: '3.2'
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS version, drivers and firmware
  compare: the other hosts of the cluster and the compatibility guide
- step: '3.3'
  phase: cause
  kind: event
  object: HostSystem
  window: the slow window
  search: maintenance mode, lost path, lost datastore connection, hardware sensor, driver or firmware change
- step: '4.1'
  phase: closing
  kind: event
  object: HostSystem
  window: the slow window
  search: a change after an ESXi update, a host reconfiguration, a hardware replacement
- step: '4.2'
  phase: closing
  kind: log
  file: vmkernel log, hostd log and vobd log of the host
  object: HostSystem
  keywords: errors and warnings, link, path and driver lines, in the window; "TSC disabled as reference timer" since the last start of the host
  unlikely: true
- step: '4.3'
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
- vsphere/object-types/esxi/esxi-performance-health-check
source:
  document: Knowledge base; Broadcom KB 321363
  path: 'Step 4.2, TSC disabled as reference timer: https://knowledge.broadcom.com/external/article/321363'
corrections: []
review_notes:
- 'To check: Section ''Checks'', step 4.2 (TSC disabled as reference timer) comes from a search summary of Broadcom KB 321363, not read in full (https://knowledge.broadcom.com/external/article/321363). The summary names ESXi 5.5 to 6.7, says a read can be about 100 times slower, and says that most HPE Superdome machines are affected. To check for ESXi 9.1: that the line still exists, and when ESXi writes it.'
status: draft
```

# ESXi host is slow

## Symptom
- The VMs of one host are slow, or ESXi Performance (%) is yellow or worse ([`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md)). The VMs of other hosts in the cluster are fine.
- The host is not performing when one of its VMs faces contention. ESXi is a provider with no contention of its own: its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). The score says what, and the steps below look for why: the cause may lie outside the host.
- A host can also be slow with no contention: every VM runs, at a lower speed.
- Several hosts or the whole cluster are slow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Score["2. Performance (%)"]
    S21["2.1 ESXi Performance (%)"]
  end
  subgraph Metrics["3. Metrics"]
    S31["3.1 Check CPU of the host"]
    S32["3.2 Check memory of the host"]
    S33["3.3 Check storage of the host"]
    S34["3.4 Check network of the host"]
  end
  subgraph Scope["4. Scope"]
    S41["4.1 What the affected VMs share, and the children"]
  end
  subgraph Config["5. Configuration"]
    S51["5.1 Host against its peers"]
  end
  subgraph Events["6. Events, logs and known bugs"]
    S61["6.1 Events and tasks of known impact"]
    S62["6.2 Catch-all events and tasks"]
    S63["6.3 Log"]
    S64["6.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S41 ~~~ S51 ~~~ S61 ~~~ S62 ~~~ S63 ~~~ S64
  S41 -->|one VM, memory wait| TA(["Next object: VM Memory slow"])
  S41 -->|one resource pool| TB(["Next object: Resource pool is slow"])
  S41 -->|one datastore, several hosts| TC(["Next object: Datastore is slow"])
  S41 -->|one port group, several hosts| TD(["Next object: Port group is slow"])
  S41 -->|one VM, other complaint| TE(["Next object: Users say the VM is slow"])
  click LS31 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click LS32 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click LS33 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click LS34 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click TD "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-slow.md" "Users say the VM is slow" _blank
  S31 -->|always| LS31(["Details: ESXi CPU slow"])
  S32 -->|always| LS32(["Details: ESXi Memory slow"])
  S33 -->|always| LS33(["Details: ESXi Storage slow"])
  S34 -->|always| LS34(["Details: ESXi Network slow"])
  class LS31,LS32,LS33,LS34,TA,TB,TC,TD,TE detail
```

## Checks
Steps of one section, such as 3.1 and 3.2, are independent: do them together. Step 2.1 reads a metric. Steps 3.1 to 3.4 each open the flow of one technology. That flow compares the metrics of the technology with the `kpi` rows of `catalog/thresholds-performance`. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Alerts

1.1 Active alerts (HostSystem).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the host, its datastores and its network. Include the hardware alarms.
   - Read the hardware health of the memory. If it shows a storm of corrected errors in the slow period, a DIMM is the cause. Advise the VMware admin to replace it, with the host in maintenance mode and powered off. See [`vsphere/technology/memory/configuration/memory-hardware`](../../technology/memory/configuration/memory-hardware.md).
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the host.

### 2. Performance (%)
Do this phase in every case.

2.1 ESXi Performance (%) (HostSystem).
   - Read ESXi Performance (%), the score of the host, and its colour band. See [`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md).
   - If many VMs wait and only one sub-metric is red, contention of that resource is the probable cause.
   - Read the band of each of its counters, and note each counter that is not green. Report the result of that technology first. Do steps 3.1 to 3.4 in every case, also when all the bands are green.

### 3. Metrics
Do this phase in every case.

3.1 CPU slow (HostSystem).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). It reads the worst and the 90th percentile VM CPU Ready and VM CPU Co-stop, the host speed, the ESXi CPU Thread Utilization and Core Utilization, and the load of each NUMA node. It also checks the other CPU causes: the power policy, the BIOS power profile and Hyper-Threading.
   - If the VMs are slow, the score is green and the host frequency is far below the base, a Low Power or Custom policy or a BIOS profile is the probable cause. Advise the VMware admin to set the policy back to Balanced and the BIOS to OS controlled, and then to read %A/MPERF again.

3.2 Memory slow (HostSystem).
   - Open the flow → [`vsphere/technology/memory/esxi-memory-slow`](../../technology/memory/esxi-memory-slow.md). It reads the worst and the 90th percentile memory wait of the VMs, NVMe wait included, the guests that page under a balloon, the ESXi Memory State and the reclaimed memory. It also checks the other memory causes.

3.3 Storage slow (HostSystem).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md). It reads the worst and the 90th percentile VM Disk Latency, the kernel latency, the device latency and the throughput. It also checks the other storage causes.

3.4 Network slow (HostSystem).
   - Open the flow → [`vsphere/technology/network/esxi-network-slow`](../../technology/network/esxi-network-slow.md). It reads the dropped packets, the error packets and the throughput of each physical adapter. It also checks the network causes.

### 4. Scope
Do this phase in every case. Read the results of sections 2 and 3 first.

4.1 What the affected VMs share, and the children (HostSystem).
   - Before you open another flow, read the resource pool, the datastore and the port group of each affected VM. What most of them have in common is what they share. Many affected VMs (breadth) point to an object that they share.
   - If the affected VMs share one resource pool, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - If they share one datastore and run on several hosts, open the flow → [`vsphere/object-types/datastore/datastore-slow`](../datastore/datastore-slow.md).
   - If they share one port group and run on several hosts, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md).
   - If only one VM is affected (depth) and its memory wait is not green or its guest pages under a balloon, open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md).
   - If only one VM is affected and it has any other complaint, open the flow → [`vsphere/object-types/vm/vm-slow`](../vm/vm-slow.md).

### 5. Configuration
Do this phase in every case.

5.1 The host against its peers in the cluster (HostSystem).
   - Compare the BIOS version, the drivers, the firmware, the DIMM population and the BIOS memory settings of the host with the other hosts of the cluster. If the DIMMs are not balanced across the channels and the sockets, advise the VMware admin to balance them ([`vsphere/technology/memory/configuration/memory-hardware`](../../technology/memory/configuration/memory-hardware.md), [`vsphere/object-types/esxi/configuration/bios-settings`](configuration/bios-settings.md)). See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md).
   - If the host is slower than its peers and its power policy, BIOS profile, drivers or firmware are different, advise the VMware admin to make the host identical to its peers.
   - If the host is the same as its peers in all of these, a difference between the hosts is not the cause.

### 6. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps.

6.1 Events and tasks of known impact (HostSystem).
   - Search the events and tasks of the host for a change into or out of maintenance mode, and for a lost path or a lost datastore connection.
   - Search for a hardware sensor event, and for a change of a driver or the firmware.
   - Compare the time of each event or task with the slow period. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If one is at the start of the slow period, it is a possible cause. Report it with its time and its documented remediation.

6.2 Catch-all events and tasks (HostSystem).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after an ESXi update, a host reconfiguration, a hardware replacement.
   - If there is a change, report it and its time, for the VMware admin to interpret. Do not recommend a remediation for it.
   - If there is none, report that no change was found.

6.3 Log (HostSystem).
   - Search the vmkernel log, the hostd log and the vobd log of the host for errors and warnings in the slow period.
   - Search the vmkernel log for memory error lines and `ApeiPageRetire`. If there is one, a failing DIMM is a possible cause. Read the hardware health of step 1.1, and advise the VMware admin to test the DIMM.
   - Search the vmkernel log for "TSC disabled as reference timer", from the last start of the host and not only in the slow period. The TSC is the time stamp counter of the CPU.
   - If the vmkernel log has this line, it is a possible cause and no proof. Reads of the TSC in the VMs of this host can be slower, and an application that reads the time very often can become slow. Compare the ESXi release and the hardware with Broadcom KB 321363.
   - If there is an entry, report it and its time. If there is none, the log does not rule out a cause.

6.4 Known bug (HostSystem).
   - Search the Broadcom knowledge base for known bugs of the ESXi build, the drivers and the firmware. Add the words of the complaint.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If no step found a cause, say that the cause is outside the host.
## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-slow
retriever_guide: troubleshooting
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
- step: '3.1'
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- step: '3.2'
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/esxi-memory-slow
- step: '3.3'
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
- step: '3.4'
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/esxi-network-slow
- step: '4.1'
  phase: cause
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  relationship: esxi-vm
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: esxi-rp}
  - {flow: vsphere/object-types/datastore/datastore-slow, relationship: esxi-ds}
  - {flow: vsphere/object-types/distributed-port-group/port-group-slow, relationship: esxi-pg}
  - {flow: vsphere/object-types/vm/vm-slow, relationship: esxi-vm}
- step: '5.1'
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS version, drivers, firmware, DIMM population and BIOS memory settings
  compare: the other hosts of the cluster and the compatibility guide
- step: '6.1'
  phase: cause
  kind: event
  object: HostSystem
  window: the slow window
  search: maintenance mode, lost path, lost datastore connection, hardware sensor, driver or firmware change
- step: '6.2'
  phase: closing
  kind: event
  object: HostSystem
  window: the slow window
  search: a change after an ESXi update, a host reconfiguration, a hardware replacement
- step: '6.3'
  phase: closing
  kind: log
  file: vmkernel log, hostd log and vobd log of the host
  object: HostSystem
  keywords: errors and warnings, link, path and driver lines, in the window; memory error and ApeiPageRetire lines; "TSC disabled as reference timer" since the last start of the host
  unlikely: true
- step: '6.4'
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
- vsphere/object-types/vm/vm-slow
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/tools/esxtop/cpu
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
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
- vsphere/technology/memory/configuration/memory-hardware
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
- vsphere/object-types/esxi/esxi-performance-health-check
source:
  document: Knowledge base; Broadcom KB 321363
  path: 'Step 6.3, TSC disabled as reference timer: https://knowledge.broadcom.com/external/article/321363'
corrections: []
review_notes:
- 'To check: Section ''Checks'', step 6.3 (ApeiPageRetire) comes from a search summary of Broadcom KB 434881, not read in full (https://knowledge.broadcom.com/external/article/434881).'
- 'To check: Section ''Checks'', step 6.3 (TSC disabled as reference timer) comes from a search summary of Broadcom KB 321363, not read in full (https://knowledge.broadcom.com/external/article/321363). The summary names ESXi 5.5 to 6.7, says a read can be about 100 times slower, and says that most HPE Superdome machines are affected. To check for ESXi 9.1: that the line still exists, and when ESXi writes it.'
status: draft
```

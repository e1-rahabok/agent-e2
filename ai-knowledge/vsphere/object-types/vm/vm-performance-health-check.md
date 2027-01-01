# VM: performance health check

## Purpose
- Prevents slowness of one VM. No user complains and no problem is known. The check looks for what can make the VM slow later.
- It is the performance check of [`vsphere/object-types/vm/vm-health-check`](vm-health-check.md), which covers the other pillars. It also runs on its own.
- If users say that the VM is slow, do not start here. Open [`vsphere/object-types/vm/vm-slow`](vm-slow.md), which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 VM Performance (%)"]
    S13["1.3 CPU problem"]
    S14["1.4 Memory problem"]
    S15["1.5 Storage problem"]
    S16["1.6 Network problem"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the score"]
    S22["2.2 Trend of CPU Run"]
    S23["2.3 Ballooned memory"]
    S24["2.4 Compressed and swapped memory"]
    S25["2.5 Snapshots"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 Limits"]
    S32["3.2 Shares"]
    S33["3.3 Reservations"]
    S34["3.4 VM size"]
    S35["3.5 CPU Hot Add"]
    S36["3.6 CPU affinity"]
    S37["3.7 Latency Sensitivity"]
    S38["3.8 Virtual adapters"]
    S39["3.9 VMware Tools"]
    S310["3.10 Virtual hardware version"]
    S311["3.11 EVC mode of the VM"]
    S312["3.12 Fault Tolerance"]
    S313["3.13 Virtualization-based security (Windows VM)"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S15 ~~~ S16 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S37 ~~~ S38 ~~~ S39 ~~~ S310 ~~~ S311 ~~~ S312 ~~~ S313 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T(["Details: Users say the VM is slow"])
  S12 -->|not green| T
  S13 -->|problem| T
  S14 -->|problem| T
  S15 -->|problem| T
  S16 -->|problem| T
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-slow.md" "Users say the VM is slow" _blank
  class T detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Report in this order: the problem and what the slow flow found, the early signs, the settings, then the tasks, events, logs and known bugs. Say that the VM is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked. This flow has no Guest OS step.

### 1. Rule out a problem
Steps 1.3 to 1.6 each read the first phase of a technology flow, and only its readings. Do not open the flows that it names, and do not go to its next phase. If a step finds a problem, open the VM slow flow once, whatever the number of steps that find one. Then do phases 2 to 4 of this flow.

1.1 Active alerts (VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the VM, its host and its datastores.
   - If an alert is about performance, open the flow → [`vsphere/object-types/vm/vm-slow`](vm-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 VM Performance (%) (VirtualMachine).
   - Read VM Performance (%) and its colour band. See [`vsphere/object-types/vm/vm-performance`](vm-performance.md).
   - If it is not green, open the flow → [`vsphere/object-types/vm/vm-slow`](vm-slow.md).
   - If it is green, still do steps 1.3 to 1.6.

1.3 CPU problem (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../technology/cpu/troubleshooting/vm-cpu-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, or VM CPU Usage is far below VM CPU Run, there is a problem. Open the flow → [`vsphere/object-types/vm/vm-slow`](vm-slow.md).

1.4 Memory problem (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading leads to the next phase of that flow, there is a problem. Open the flow → [`vsphere/object-types/vm/vm-slow`](vm-slow.md).
   - If the paging of the Guest OS is not known, the balloon alone is no problem yet. Report that the paging is not known, and read the balloon in Ballooned memory.

1.5 Storage problem (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../technology/storage/troubleshooting/vm-storage-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading leads to the next phase of that flow, there is a problem. Open the flow → [`vsphere/object-types/vm/vm-slow`](vm-slow.md).
   - If the disk latency in the Guest OS is not known, judge by the latency of the virtual disks, and report that the other one is not known.

1.6 Network problem (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/network/vm-network-slow`](../../technology/network/vm-network-slow.md), the phase Problem. It names the readings, and how to confirm a receive drop.
   - If there are transmit drops or confirmed receive drops, there is a problem. Open the flow → [`vsphere/object-types/vm/vm-slow`](vm-slow.md).
   - If there are no drops, there is no problem. The throughput alone is not one.

### 2. Early signs
Do this phase in every case. An early sign is a reading that is still good and moves the wrong way. Compare the time since the last check with a longer period of the same VM, such as the last month. On the first check of a VM, or when the date of the last check is not known, read the last month. Where no limit is named, report the trend and give no number as a limit. Read the signs before the settings.

2.1 Trend of the score (VirtualMachine).
   - Read VM Performance (%) over the longer period. Compare the present value with the median of the period, by the row change-vm-performance.
   - If the score dropped by the row or more, report the drop, the date when it started, and the counters that pull it down.
   - If the score is steady, read the trend of its contention counters: VM CPU Ready, VM CPU Co-stop, VM Memory Latency, VM Disk Latency and the transmit drops. A counter that keeps rising inside its green band is an early sign. Report it with its trend.

2.2 Trend of CPU Run (VirtualMachine).
   - Read VM CPU Run over the longer period. The limit is the row `VirtualMachine/CPU Run`, whose first level is 95%.
   - If VM CPU Run rises towards its row, report that the VM itself becomes too small. See [`vsphere/object-types/vm/vm-performance`](vm-performance.md), section Reasons.

2.3 Ballooned memory (VirtualMachine).
   - Read VM Memory Ballooned. The limit is the row `VirtualMachine/Memory Ballooned`.
   - If it is above the first level of its row or keeps rising, it is an early sign, also when the score is green. See [`vsphere/technology/memory/metrics/comparisons/vm-memory-metrics`](../../technology/memory/metrics/comparisons/vm-memory-metrics.md).

2.4 Compressed and swapped memory (VirtualMachine).
   - Read VM Memory Compressed and VM Memory Swapped, and add them. The limit is the row `VirtualMachine/Memory Zip Swap`, a percentage of the memory that the Guest OS uses. See [`vsphere/object-types/vm/vm-performance`](vm-performance.md), section Reasons.
   - If the sum is above the first level of its row or keeps rising, it is an early sign, also when the score is green. See [`vsphere/technology/memory/metrics/comparisons/vm-memory-metrics`](../../technology/memory/metrics/comparisons/vm-memory-metrics.md).

2.5 Snapshots (VirtualMachine).
   - Read the age and the size of each snapshot of the VM.
   - If a snapshot is older than one day after its change request, it is a finding. Advise the VMware admin to remove it in a quiet hour, when no backup uses it. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section Storage, and [`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md).

### 3. Settings
Do this phase in every case. Each step asks if the setting can make the VM slow when the load grows or the VM moves. The VM slow flow asks if the same setting explains the slowness. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded. If there is no problem now, give the advice as a normal planned change, and do not call the setting a cause.

3.1 Limits (VirtualMachine).
   - Read the CPU limit and the memory limit of the VM and of every resource pool above it, the IOPS limit of each virtual disk, and the bandwidth limit of each network adapter.
   - If the VM has a limit, it is a finding, also when it does not bind today. Advise the VMware admin to remove it, and to rightsize the VM instead. See [`vsphere/object-types/vm/configuration/resource-settings-guidance`](configuration/resource-settings-guidance.md), section Limit.
   - If a resource pool above the VM has a limit, ask the VMware admin if it is the size that the tenant bought. A limit with no such reason is a finding. Advise the VMware admin to raise it, or to remove it.
   - If an early sign of phase 2 is on the same resource as a setting of this phase, such as rising CPU Ready and a CPU limit, give the advice for the setting first.

3.2 Shares (VirtualMachine).
   - Read the CPU shares for each vCPU and the memory shares for each GB. Compare them with the normal values or the values of the class of service.
   - If they differ, it is a finding. Advise the VMware admin to give the VM the values of its class. See [`vsphere/object-types/vm/configuration/resource-settings-guidance`](configuration/resource-settings-guidance.md), section Share audit.

3.3 Reservations (VirtualMachine).
   - Read the CPU reservation and the memory reservation of the VM.
   - If the VM has a reservation and is not an important VM, it is a finding. Advise the VMware admin to remove it, and to protect the class of the VM with shares. See [`vsphere/object-types/vm/configuration/resource-settings-guidance`](configuration/resource-settings-guidance.md), section Reservation.

3.4 VM size (VirtualMachine).
   - Read the number of vCPUs and the memory of the VM. Compare them with the smallest ESXi host of the cluster, its NUMA node and its L3 domain.
   - If the VM is larger than its host, its NUMA node or its L3 domain, it is a finding. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section Compute, and [`sp5-framework/capacity/vm-size`](../../../sp5-framework/capacity/vm-size.md).
   - Advise the VMware admin to do the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md) first. If the VM needs its size, report the cost of the size and do not recommend a smaller VM.

3.5 CPU Hot Add (VirtualMachine).
   - Read the setting CPU Hot Add.
   - If it is on and nobody plans to add a vCPU to the running VM, it is a finding. Advise the VMware admin to turn it off at the next power-off of the VM. Virtual hardware version 20 and later can keep the layout with an advanced setting. See [`vsphere/technology/cpu/concepts/virtual-numa`](../../technology/cpu/concepts/virtual-numa.md), section CPU Hot Add.

3.6 CPU affinity (VirtualMachine).
   - Read Scheduling Affinity in the CPU settings of the VM.
   - If it is set, it is a finding. Advise the VMware admin to clear the list. See [`vsphere/technology/cpu/configuration/cpu-affinity`](../../technology/cpu/configuration/cpu-affinity.md).

3.7 Latency Sensitivity (VirtualMachine).
   - Read the setting Latency Sensitivity.
   - If it is not Normal, ask the application owner if the workload needs it. If it does not, it is a finding. Advise the VMware admin to set it to Normal.
   - If the workload needs it, read the CPU reservation and the memory reservation. If one is below 100%, it is a finding. Advise the VMware admin to reserve both in full. See [`vsphere/technology/cpu/configuration/latency-sensitivity`](../../technology/cpu/configuration/latency-sensitivity.md).

3.8 Virtual adapters (VirtualMachine).
   - Read the type of each network adapter and of each storage controller.
   - If an adapter is an emulated one and the Guest OS supports the paravirtual one, it is a finding. Advise the VMware admin to change the adapter after its driver is in the Guest OS. See [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](configuration/vmware-tools-and-paravirtual-devices.md).

3.9 VMware Tools (VirtualMachine).
   - Read the version and the running status of VMware Tools.
   - If VMware Tools is missing or stopped, it is a finding. Advise the admin of the Guest OS to install or start it.
   - If it is older than the version that the ESXi build supports, it is a finding. Advise the VMware admin to update it. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section VMware Tools.

3.10 Virtual hardware version (VirtualMachine).
   - Read the virtual hardware version. Compare it with the ESXi version and with the other VMs of the cluster.
   - If it is behind, it is a finding. Advise the VMware admin to plan the upgrade, to a version that every host of the cluster supports. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section VM hardware and settings.

3.11 EVC mode of the VM (VirtualMachine).
   - Read the EVC mode that the VM runs with. Compare it with the mode of the cluster.
   - If it is older, it is a finding. If the VM has a mode of its own, advise the VMware admin to raise it, but not above the mode of the cluster. If it has none, the VM was not powered off and on since the cluster got its mode: advise the VMware admin to do that in a planned window. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](../cluster/configuration/cluster-configuration-review.md), section EVC mode.

3.12 Fault Tolerance (VirtualMachine).
   - Read the Fault Tolerance state of the VM.
   - If it is on, ask the VMware admin if the VM is meant to have it. If it is not, it is a finding. Advise the VMware admin to turn it off.
   - If it is meant to have it, compare the CPU speed, the load and the power policy of the hosts of the Primary VM and the Secondary VM. Read the link speed of the logging network. If the hosts differ, or the link is below 10 Gbps, it is a finding. Advise the VMware admin to place the two VMs on similar hosts, with a logging network of at least 10 Gbps. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section Fault Tolerance.

3.13 Virtualization-based security (VirtualMachine).
   - Do this step only when the Guest OS is Windows.
   - Read the state in Windows and the setting of the VM. How to read them: [`vsphere/object-types/vm/vm-slow`](vm-slow.md), step 5.4.
   - If Windows shows Running or Enabled but not running, and the VM setting is off, it is a finding. Advise the Windows admin to turn it off in Windows too, or the VMware admin to turn the VM setting on again.
   - If Windows shows Not enabled, and the VM setting is on, it is a finding. Ask the Windows admin if the protection is meant to be on. If it is not, advise the VMware admin to clear the VM setting at the next power-off.
   - If Windows shows Enabled but not running, and the VM setting is on, it is a finding: Windows does not have the protection that its policy asks for. Report it to the Windows admin.
   - If Windows shows Running and the VM setting is on, it is a normal security setup. Report it as a known cost, and do not advise to turn it off.
   - If the VM opted in to memory tiering (`sched.mem.enableNestedTiering` is TRUE), it is a finding. vSphere 9.1 does not support the two together. Advise the VMware admin to remove the opt-in.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check of a VM, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. A task records an operation, and an event records something that happened. Not every operation leaves an event, so read both. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (VirtualMachine).
   - Search the vCenter tasks of the VM for a change: a reconfiguration, a disk extension, a snapshot, an upgrade of VMware Tools or the virtual hardware.
   - If a change was not planned, it is a finding.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.
   - If the score or a counter started to move after a change, report the two together. The same time is a hint, and no proof.

4.2 vCenter events (VirtualMachine).
   - Search the vCenter events of the VM for what happened to it: an HA restart, a vMotion, a power operation that nobody asked for.
   - Leave out the harmless events: a planned vMotion, a planned snapshot, a planned power on. See [`sp5-framework/outputs/daily-health-check-dashboards`](../../../sp5-framework/outputs/daily-health-check-dashboards.md).
   - If the VM was restarted by HA, it is a finding.
   - If the VM moves by vMotion much more often than before, or its downtime in a vMotion grows, it is an early sign. The downtime is a metric of VCF Operations Log Management, see [`vsphere/object-types/vm/vmotion`](vmotion.md).

4.3 Logs (VirtualMachine).
   - Search vmware.log of the VM, in its folder on the datastore, and the vmkernel log of its host, for errors and warnings that contain the name of the VM. If the VM moved, search the vmkernel log of each host that ran it. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report. A line that was always there is not.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, or no search result is given, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - Do not read the log of the Guest OS here. The Guest OS has a check of its own.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof that the VM is healthy.

4.4 Known bugs (VirtualMachine).
   - Search the Broadcom knowledge base for performance bugs of the VMware Tools version, the virtual hardware version and the ESXi build that the VM uses.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a known bug fits the versions and the settings of the VM, it is a finding, also when the VM shows no sign of it. Give the documented remediation.

## Misconceptions
- "The VM has a CPU limit, so it is slow" → a limit that the load does not reach slows nothing today. It is a risk, and the readings of phase 1 show if it is a problem.
- "VM Performance (%) is green, so there is nothing to check" → the score shows the present. Settings, snapshots and known bugs do not show in it until they hurt.
- "The VM is slow: run its health check" → start with the VM slow flow. Most steps here explain no slowness.
- "Every setting that differs from the default is wrong" → somebody can have a reason. Ask for the reason before a change.
- "The performance health check passed, so the VM is healthy" → it is one of five checks. Availability, security and capacity are read in the VM health check.

## Metadata
```yaml
id: vsphere/object-types/vm/vm-performance-health-check
retriever_guide: health-check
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
- VirtualMachine
steps:
- step: '1.1'
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the VM, its host and its datastores
  object: VirtualMachine
  handoffs:
  - {flow: vsphere/object-types/vm/vm-slow}
- step: '1.2'
  phase: rule-out
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
  handoffs:
  - {flow: vsphere/object-types/vm/vm-slow}
- step: '1.3'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/cpu/troubleshooting/vm-cpu-slow
  flow_phase: 1. Problem
  handoffs:
  - {flow: vsphere/object-types/vm/vm-slow}
- step: '1.4'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/memory/vm-memory-slow
  flow_phase: 1. Problem
  handoffs:
  - {flow: vsphere/object-types/vm/vm-slow}
- step: '1.5'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/storage/troubleshooting/vm-storage-slow
  flow_phase: 1. Problem
  handoffs:
  - {flow: vsphere/object-types/vm/vm-slow}
- step: '1.6'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/network/vm-network-slow
  flow_phase: 1. Problem
  handoffs:
  - {flow: vsphere/object-types/vm/vm-slow}
- step: '2.1'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: change-vm-performance
- step: '2.2'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM CPU Run
  test: VirtualMachine/CPU Run
- step: '2.3'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM Memory Ballooned
  test: VirtualMachine/Memory Ballooned
- step: '2.4'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM Memory Compressed
  test: VirtualMachine/Memory Zip Swap
- step: '2.5'
  phase: early-sign
  kind: setting
  object: VirtualMachine
  path: the snapshots of the VM, with their date and size
  expected: removed within one day of the change request
- step: '3.1'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: config.cpuAllocation.limit and config.memoryAllocation.limit of the VM and its resource pools, the IOPS limit of each virtual disk, the limit of each network adapter
  expected: no limit on the VM
- step: '3.2'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: config.cpuAllocation.shares and config.memoryAllocation.shares
  compare: the normal values, or the values of the class of service
- step: '3.3'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: config.cpuAllocation.reservation and config.memoryAllocation.reservation
  expected: none, except on an important VM
- step: '3.4'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: the number of vCPUs and the memory (Edit Settings)
  compare: the smallest host of the cluster, its NUMA node and its L3 domain
- step: '3.5'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: vcpu.hotadd
  expected: off, unless vCPUs are added to the running VM
- step: '3.6'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: Scheduling Affinity (Edit Settings, CPU)
  expected: not set
- step: '3.7'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: Latency Sensitivity (a setting of the VM)
  expected: Normal, unless the workload needs High
- step: '3.8'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: the type of each network adapter and storage controller
  expected: VMXNET3 and VMware Paravirtual, where the Guest OS supports them
- step: '3.9'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: guest.toolsVersionStatus2 and guest.toolsRunningStatus
  compare: the version supported by the ESXi build
- step: '3.10'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: config.version
  compare: the ESXi version and the other VMs of the cluster
- step: '3.11'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: EVC CPU Mode (column of the VMs tab; runtime.minRequiredEVCModeKey is the nearest property of the vSphere API)
  compare: the EVC mode of the cluster
- step: '3.12'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: runtime.faultToleranceState
  expected: off, unless the VM is meant to have it
- step: '3.13'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: config.flags.vbsEnabled (Edit Settings > VM Options > Virtualization Based Security)
  compare: the state of Virtualization-based security in System Information (msinfo32) of Windows
- step: '4.1'
  phase: change
  kind: event
  object: VirtualMachine
  window: since the last health check
  search: vCenter tasks of the VM - a reconfiguration, a disk extension, a snapshot, a VMware Tools or virtual hardware upgrade, and every task that ended in error
- step: '4.2'
  phase: change
  kind: event
  object: VirtualMachine
  window: since the last health check
  search: vCenter events of the VM - an HA restart, an unplanned power operation, vMotion more often or with a longer downtime than before
- step: '4.3'
  phase: change
  kind: log
  file: vmware.log of the VM and the vmkernel log of each host that ran it
  object: VirtualMachine
  keywords: errors and warnings that contain the name of the VM, new or more frequent since the last health check
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: VMware Tools version, virtual hardware version, ESXi build, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/vm/vm-performance
- vsphere/object-types/vm/configuration/vm-configuration-review
- vsphere/object-types/vm/configuration/resource-settings-guidance
- vsphere/object-types/vm/vm-slow
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/network/vm-network-slow
- vsphere/technology/memory/metrics/comparisons/vm-memory-metrics
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/architecture/tasks-and-events
- vsphere/architecture/log-files
- vsphere/object-types/vm/vmotion
- sp5-framework/outputs/daily-health-check-dashboards
- vsphere/technology/cpu/concepts/virtual-numa
- vsphere/technology/cpu/configuration/cpu-affinity
- vsphere/technology/cpu/configuration/latency-sensitivity
- vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- sp5-framework/capacity/vm-size
related:
- vsphere/object-types/vm/vm-slow
- vsphere/object-types/vm/vm-health-check
- sp5-framework/concepts/health-check
- vsphere/architecture/vm-vs-guest-os
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```

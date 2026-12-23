# Users say the VM is slow

## Symptom
- Users or the application owner report that a VM (and its application) is slow. A complaint starts the reactive process: no health check first.
- No metric has been named yet, and users rarely tell the Guest OS from the VM. Establish the facts first, then explain them; do not jump to a cause.
- Unreachable or failing is down: the availability process, not this flow.

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1["1. VM Performance (%)"]
    S2[2. CPU slow]
    S3[3. Memory slow]
    S4[4. Storage slow]
    S5[5. Network slow]
  end
  S1 & S2 & S3 & S4 & S5 --> S6[6. Active alerts]
  S2 -.-> H1[VM CPU slow]
  S3 -.-> H2[VM Memory slow]
  S4 -.-> H3[VM Storage slow]
  S5 -.-> H4[VM Network slow]
  S6 --> S7[7. Guest OS flows]
  S7 -.-> H5[Windows flow]
  S7 -.-> H6[Linux flow]
  S7 --> S8[8. VMware Tools]
  S8 --> S9[9. Virtual hardware version]
  S9 --> S10[10. Guest OS version]
  S10 --> S11[11. Events and tasks of known impact]
  S11 --> S12[12. Catch-all events and tasks]
  S12 --> S13[13. Log]
  S13 --> S14[14. Known bug]
  S14 --> END[Stop: the cause is outside the VM, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks, in order
Do steps 1 to 5 in any order, because no step depends on another. Read all their results before you start step 6. Step 1 reads a metric. Steps 2 to 5 each open the flow of one technology, and that flow reads the metrics of the technology. When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. VM Performance (%) (VirtualMachine).
   - Read VM Performance (%) and its colour band. See [`vsphere/object-types/vm/vm-performance`](../vm-performance.md). The band shows how bad the VM is.
   - Find which of its counters makes the score low.
   - After steps 1 to 5, go to → step 6.
2. CPU slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../../technology/cpu/troubleshooting/vm-cpu-slow.md). It reads VM CPU Ready, Co-stop, Run and Usage. It also checks the limits, the shares and the other CPU causes.
   - After steps 1 to 5, go to → step 6.
3. Memory slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../../technology/memory/vm-memory-slow.md). It reads VM Memory Latency and VM Memory Consumed. It also checks the other memory causes.
   - After steps 1 to 5, go to → step 6.
4. Storage slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../../technology/storage/troubleshooting/vm-storage-slow.md). It reads the disk latency, the outstanding IO, the IOPS and the throughput. It also checks the other storage causes.
   - After steps 1 to 5, go to → step 6.
5. Network slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/network/vm-network-slow`](../../../technology/network/vm-network-slow.md). It reads the transmit drops, the receive drops and the throughput. It also checks the other network causes.
   - After steps 1 to 5, go to → step 6.
6. Active alerts (VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the VM, its host and its datastores.
   - Read the alerts before you read the settings. Reason: an alert is a conclusion that the platform has already made.
   - An alert on the VM is a symptom. Its text can name the cause.
   - Go to → step 7.
7. Guest OS flows (VirtualMachine).
   - Do this step only if the counters of the four technology steps are green. Reason: the wait can then be inside the Guest OS.
   - If the counters are green and the Guest OS is Windows, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md).
   - If the counters are green and the Guest OS is Linux, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - Each of these two flows is a side step. After that flow, continue with step 8 of this flow.
   - Go to → step 8.
8. VMware Tools (VirtualMachine).
   - Read the version and the running status of VMware Tools.
   - Compare the version with the version that the ESXi build supports. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: an old or stopped VMware Tools slows the virtual devices and the memory reclaim.
   - Go to → step 9.
9. Virtual hardware version (VirtualMachine).
   - Read the virtual hardware version of the VM. Compare it with the ESXi version and with the other VMs of the cluster. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: a VM on an old version does not have the newer virtual devices. A VM with a version above the version of the host cannot move to that host.
   - Go to → step 10.
10. Guest OS version (VirtualMachine).
   - Read the type and the version of the Guest OS. Compare them with the VMware compatibility guide. See [`vsphere/architecture/vm-vs-guest-os`](../../../architecture/vm-vs-guest-os.md).
   - Reason: a Guest OS that is not supported can run without the drivers that the virtual hardware needs.
   - Go to → step 11.
11. Events and tasks of known impact (VirtualMachine).
   - Search the events and tasks of the VM for a snapshot that was taken or consolidated ([`vsphere/technology/storage/concepts/snapshot-impact`](../../../technology/storage/concepts/snapshot-impact.md)).
   - Search for a vMotion and its stun time ([`vsphere/object-types/vm/vmotion`](../vmotion.md)), an HA restart, and an upgrade of VMware Tools or the virtual hardware.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance.
   - Go to → step 12.
12. Catch-all events and tasks (VirtualMachine).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a reconfiguration, a power operation.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.
   - Go to → step 13.
13. Log (VirtualMachine).
   - Search the log of the VM for errors and warnings in the slow period. The log is vmware.log, in the VM folder on its datastore.
   - Search the vmkernel log of its host for errors and warnings in the slow period that contain the name of the VM.
   - Do not read the vCenter Server log. Reason: vCenter runs no VM.
   - Do not read the log of the Guest OS here. The Guest OS flows read it.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 14.
14. Known bug (VirtualMachine).
   - Search the Broadcom knowledge base for known bugs of the VMware Tools version, the virtual hardware version and the ESXi build. Add the words of the complaint.
   - Most known bugs are about configuration: an older version or an incompatible setting.
   - If no step found a cause, say that the cause is outside the VM and its host: the application, a dependency, or the network beyond the host. vSphere has no counter for these.

## Order rationale
- The window and the Guest OS quantification are the symptom's input, not steps: no vSphere counter is read before the application team has named the window.
- The problem steps are independent: the VM's own score, and one step for each technology. Each technology step opens its technology flow, which reads the metrics of that technology, from contention to consumption.
- Alerts come first among the causes: the platform has already reached a conclusion, which is cheaper to read than to rebuild.
- The Guest OS flows come next, for a wait inside the Guest OS with the technology steps green. They are flows of their own.
- The VM settings that cut across technologies follow, one for each: Tools, hardware version, Guest OS version. Events and tasks of known impact come after the settings, because the settings are cheaper to read.
- Catch-all events, the log and the knowledge base come last, the same for every object. Their chance of a hit is low, and an expert reads them.
- Many VMs slow at once is a question of the parent flow (host, cluster, pool, datastore, port group), because this flow is for one VM.

## Interpretation
- Contention on one resource → that resource's flow, then configuration, known bug and log for the cause.
- No VM contention, and the Guest OS flow found a wait inside the Guest OS → the Guest OS is short of vCPU or memory, or the application is the bottleneck.
- Contention and a configuration finding (a limit, an old version) → fix the configuration first.
- No contention, queues normal, configuration clean, no known bug, nothing in the logs → not a vSphere cause.

## Misconceptions
- "The VM's CPU Usage is 95%, so it is short of CPU" → Usage is consumption and includes Turbo; check Ready, Co-stop and Run first.
- "The daily chart is flat, so nothing happened" → read the 20-second peak in the complaint window.
- "The Guest OS run queue is high, so the host is overloaded" → the run queue is inside the Guest OS; check VM contention first.
- "Our SLA is met, so the VM is not slow" → an SLA is a monthly contract number, often on the wrong object (the cluster, not the VM); troubleshoot with the KPI.
- "Contention found, so the cause is the host" → a limit or an old version on the VM can cause it; check configuration and known bugs.
- "No vSphere counter is high, so the users are wrong" → the cause can be outside the VM; say what was checked and what is not visible.

## Metadata
```yaml
id: vsphere/object-types/vm/troubleshooting/vm-slow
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
- windows
- linux
object:
- VirtualMachine
steps:
- step: 1
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
  then: {done: 6}
- step: 2
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/vm-cpu-slow
  then: {done: 6}
- step: 3
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  then: {done: 6}
- step: 4
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/vm-storage-slow
  relationship: vm-ds
  then: {done: 6}
- step: 5
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/vm-network-slow
  relationship: vm-esxi
  then: {done: 6}
- step: 6
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the VM, its host and its datastores in the window
  object: VirtualMachine
  then: {otherwise: 7}
- step: 7
  phase: cause
  kind: handoff
  flow: guest-os/system/troubleshooting/ms-windows-slow
  relationship: vm-gos
  handoffs:
  - {flow: guest-os/system/troubleshooting/linux-os-slow, relationship: vm-gos}
  then: {otherwise: 8}
- step: 8
  phase: cause
  kind: setting
  object: VirtualMachine
  path: guest.toolsVersionStatus2 and guest.toolsRunningStatus
  compare: the version supported by the ESXi build
  then: {otherwise: 9}
- step: 9
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.version
  compare: the ESXi version and the other VMs of the cluster
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.guestId and guest.guestFullName
  compare: the VMware compatibility guide
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: event
  object: VirtualMachine
  window: the slow window
  search: snapshot created or consolidated, vMotion, HA restart, VMware Tools or virtual hardware upgrade
  then: {otherwise: 12}
- step: 12
  phase: closing
  kind: event
  object: VirtualMachine
  window: the slow window
  search: a change after a vCenter or ESXi update, a reconfiguration, a power operation
  then: {otherwise: 13}
- step: 13
  phase: closing
  kind: log
  file: vmware.log of the VM and the vmkernel log of its host
  object: VirtualMachine
  keywords: errors and warnings with the VM name, in the window
  unlikely: true
  then: {otherwise: 14}
- step: 14
  phase: closing
  kind: known-bug
  terms: VMware Tools, virtual hardware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/object-types/vm/configuration/vm-configuration-review
- vcf-operations/features/peak-20-second-metrics
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/object-types/datastore/datastore-slow
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/object-types/vm/vm-performance
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/network/vm-network-slow
- vsphere/technology/cpu/metrics/comparisons/consumption-metrics
- guest-os/system/troubleshooting/ms-windows-slow
- guest-os/system/troubleshooting/linux-os-slow
- vsphere/architecture/resource-controls
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/object-types/vm/vmotion
- vsphere/architecture/vm-vs-guest-os
- vsphere/technology/network/metrics/virtual-motherboard/packets-dropped
- vsphere/technology/storage/metrics/virtual-motherboard/disk-latency
- vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io
related:
- vsphere/architecture/log-files
- vsphere/object-types/vm/vm-health-check
- vsphere/architecture/vm-vs-guest-os
source:
  document: Knowledge base
  path: n/a
corrections: []
review_notes:
status: draft
```

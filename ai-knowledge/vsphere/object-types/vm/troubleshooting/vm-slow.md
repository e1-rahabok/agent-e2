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
Steps 1 to 5 are independent: read them in any order, then read every result before step 6. Step 1 is a metric. Steps 2 to 5 each open the Level 3 flow of one technology, where the metrics of that technology are read.

1. VM Performance (%) (VirtualMachine). Read VM Performance (%). Start from the KPI and its colour bands ([`vsphere/object-types/vm/vm-performance`](../vm-performance.md)): it shows how bad the VM is, and which counter pulls it down. → step 6.
2. CPU slow (VirtualMachine). Open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../../technology/cpu/troubleshooting/vm-cpu-slow.md). It reads CPU Ready, Co-stop, Run and Usage, and holds the limits, shares and the other CPU causes. → step 6.
3. Memory slow (VirtualMachine). Open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../../technology/memory/vm-memory-slow.md). It reads Memory Latency and Memory Consumed, and holds the other memory causes. → step 6.
4. Storage slow (VirtualMachine). Open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../../technology/storage/troubleshooting/vm-storage-slow.md). It reads disk latency, outstanding IO, IOPS and throughput, and holds the other storage causes. → step 6.
5. Network slow (VirtualMachine). Open the flow → [`vsphere/technology/network/vm-network-slow`](../../../technology/network/vm-network-slow.md). It reads transmit drops, receive drops and throughput, and holds the other network causes. → step 6.
6. Active alerts (VirtualMachine). The vCenter alarms and the VCF Operations alerts on the VM, its host and its datastores in the window. The platform has already drawn a conclusion; read it before the settings. An alert on the VM is a symptom, and its text may name the cause. → step 7.
7. Guest OS flows (VirtualMachine). A wait inside the Guest OS, with the counters of the four technology steps green: on Windows → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md); on Linux → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md). These are Level 2 flows of their own, opened from here as a side step. → step 8.
8. VMware Tools (VirtualMachine). Version and running status against the version the ESXi build supports ([`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md)). An old or stopped Tools slows the virtual devices and the memory reclaim. → step 9.
9. Virtual hardware version (VirtualMachine). The version of the VM against the ESXi version and the other VMs of the cluster ([`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md)). A VM on an old version misses the newer virtual devices; a version above the host's stops the VM from moving. → step 10.
10. Guest OS version (VirtualMachine). The guest OS type and its version against the VMware compatibility guide ([`vsphere/architecture/vm-vs-guest-os`](../../../architecture/vm-vs-guest-os.md)). An unsupported Guest OS can run without the drivers the virtual hardware needs. → step 11.
11. Events and tasks of known impact (VirtualMachine). A snapshot taken or consolidated ([`vsphere/technology/storage/concepts/snapshot-impact`](../../../technology/storage/concepts/snapshot-impact.md)), a vMotion and its stun ([`vsphere/object-types/vm/vmotion`](../vmotion.md)), an HA restart, a VMware Tools or hardware upgrade. Each has a documented impact; read it against the time of the slowness. → step 12.
12. Catch-all events and tasks (VirtualMachine). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a reconfiguration, a power operation. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 13.
13. Log (VirtualMachine). Search the log of the VM (vmware.log, in the VM folder on its datastore) and the vmkernel log of its host for errors and warnings with the name of the VM, in the window. The log of the Guest OS is another realm, read in its own flow, and the vCenter Server log is not read: vCenter runs no VM. The chance of a hit is low because slowness rarely leaves a log line. → step 14.
14. Known bug (VirtualMachine). Search Broadcom knowledge base articles for known bugs of the VMware Tools, virtual hardware and ESXi build versions, with the symptom words of the complaint. Known bugs are mostly configuration, an older version or an incompatible setting. Nothing found in any step → the cause is outside the VM and its host: the application, a dependency or the network beyond the host. Say so; vSphere has no counter for it.

## Order rationale
- The window and the Guest OS quantification are the symptom's input, not steps: no vSphere counter is read before the application team has named the window.
- The problem steps are independent: the VM's own score, and one step for each technology. Each technology step opens its Level 3 flow, which reads the metrics of that technology, from contention to consumption.
- Alerts come first among the causes: the platform has already reached a conclusion, which is cheaper to read than to rebuild.
- The Guest OS flows come next, for a wait inside the Guest OS with the technology steps green. They are Level 2 flows of their own.
- The VM settings that cut across technologies follow, one for each: Tools, hardware version, Guest OS version. Events and tasks of known impact come after the settings, because the settings are cheaper to read.
- Catch-all events, the log and the knowledge base come last, the same for every object. Their chance of a hit is low, and an expert reads them.
- Many VMs slow at once is a question of the parent flow (host, cluster, pool, datastore, port group), not of this flow: a Level 2 flow is for one instance.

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

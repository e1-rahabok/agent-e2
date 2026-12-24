# Users say the VM is slow

## Symptom
- Users or the application owner report that a VM (and its application) is slow. A complaint starts the reactive process: no health check first.
- No metric has been named yet, and users rarely tell the Guest OS from the VM. Establish the facts first, then explain them; do not jump to a cause.
- Unreachable or failing is down: the availability process, not this flow.

## Flow
```mermaid
flowchart TD
  S1[1. Active alerts] --> S2
  S1 --> S3
  subgraph Entry["Checked in parallel"]
    S2[2. Guest OS flows]
    S3["3. VM Performance (%)"]
  end
  S2 --> H5[Windows is slow]
  S2 --> H6[Linux is slow]
  S3 --> S4
  S3 --> S5
  S3 --> S6
  S3 --> S7
  S3 --> S8
  S3 --> S9
  subgraph Parallel["Checked in parallel"]
    S4[4. CPU slow]
    S5[5. Memory slow]
    S6[6. Storage slow]
    S7[7. Network slow]
    subgraph Others["Others, in this file"]
      S8[8. VMware Tools]
      S9[9. Virtual hardware version]
    end
  end
  S4 & S5 & S6 & S7 & S8 & S9 --> S10[10. Known bugs]
  S10 --> S11[11. Known vCenter events and tasks]
  S11 --> S12[12. Known logs]
  S12 --> S13[13. Unknown: bugs, events, tasks, logs]
  click S4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click S5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click S6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click S7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks, in order
Step 1 comes first. Steps 2 and 3 are independent: do them at the same time. Step 2 opens the flow of the Guest OS and leads to no other step of this flow. Step 3 leads to steps 4 to 9. Do not wait for the result of step 2 before you start them. Steps 4 to 9 are independent: do them in any order and read all their results before step 10. Steps 4 to 7 each open the flow of one technology, and that flow reads the metrics of the technology. Steps 8 and 9 are the other checks of the VM, kept in this file.

1. Active alerts (VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the VM, its host and its datastores.
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
   - An alert on the VM is a symptom. Its text can name the cause.
   - Go to → step 2 and → step 3.
2. Guest OS flows (VirtualMachine).
   - The Guest OS is a separate realm from the VM. This flow holds the step only because one VM runs one Guest OS, and the user does not tell the two apart. Each Guest OS has a flow of its own.
   - If the Guest OS is Windows, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md).
   - If the Guest OS is Linux, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - This step leads to no check of the VM. Reason: the VM does not see the queues inside the Guest OS, and the Guest OS does not see the waits of the VM. A result in one realm does not replace a check in the other.
   - The flow of the Guest OS can end with the instruction to open the VM flow. This flow is that VM flow and already runs, so do not start it again.
   - Keep the result of the Guest OS flow. Read it beside the results of steps 3 to 13 when this flow ends, and report the two realms separately. See Interpretation.
3. VM Performance (%) (VirtualMachine).
   - Read VM Performance (%) and its colour band. See [`vsphere/object-types/vm/vm-performance`](../vm-performance.md). The band shows how bad the VM is.
   - This is the overall monitoring, so it does not end the flow. Find which of its counters makes the score low, and note them. Give the flow of that technology the most attention in steps 4 to 7.
   - Go to → step 4, → step 5, → step 6, → step 7, → step 8 and → step 9.
4. CPU slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../../technology/cpu/troubleshooting/vm-cpu-slow.md). It reads VM CPU Ready, Co-stop, Overlap, Other Wait, Run and Usage. It also checks the limits, the shares and the other CPU causes.
   - After steps 4 to 9, go to → step 10.
5. Memory slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../../technology/memory/vm-memory-slow.md). It reads VM Memory Latency and VM Memory Consumed. It also checks the other memory causes.
   - After steps 4 to 9, go to → step 10.
6. Storage slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../../technology/storage/troubleshooting/vm-storage-slow.md). It reads the disk latency, the outstanding IO, the IOPS and the throughput. It also checks the other storage causes.
   - After steps 4 to 9, go to → step 10.
7. Network slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/network/vm-network-slow`](../../../technology/network/vm-network-slow.md). It reads the transmit drops, the receive drops and the throughput. It also checks the other network causes.
   - After steps 4 to 9, go to → step 10.
8. VMware Tools (VirtualMachine).
   - Read the version and the running status of VMware Tools.
   - Compare the version with the version that the ESXi build supports. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: an old or stopped VMware Tools slows the virtual devices and the memory reclaim.
   - After steps 4 to 9, go to → step 10.
9. Virtual hardware version (VirtualMachine).
   - Read the virtual hardware version of the VM. Compare it with the ESXi version and with the other VMs of the cluster. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: a VM on an old version does not have the newer virtual devices. A VM with a version above the version of the host cannot move to that host.
   - After steps 4 to 9, go to → step 10.
10. Known bugs (VirtualMachine).
   - Search the Broadcom knowledge base for known bugs of the VMware Tools version, the virtual hardware version and the ESXi build. Add the words of the complaint.
   - Most known bugs are about configuration: an older version or an incompatible setting.
   - A known bug has a documented remediation. Give it with the finding.
   - Go to → step 11.
11. Known vCenter events and tasks (VirtualMachine).
   - Search the vCenter events and tasks of the VM in the slow period for a snapshot that was taken or consolidated ([`vsphere/technology/storage/concepts/snapshot-impact`](../../../technology/storage/concepts/snapshot-impact.md)).
   - Search for a vMotion and its stun time ([`vsphere/object-types/vm/vmotion`](../vmotion.md)), an HA restart, and an upgrade of VMware Tools or the virtual hardware.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance, and so a documented remediation.
   - Go to → step 12.
12. Known logs (VirtualMachine).
   - Search vmware.log of the VM, in its folder on the datastore, and the vmkernel log of its host, for the log entries that the known bugs of step 10 name, in the slow period.
   - Do not read the vCenter Server log. Reason: vCenter runs no VM.
   - Do not read the log of the Guest OS here. The Guest OS flows read it.
   - A known log entry has a documented remediation. Give it with the finding.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 13.
13. Unknown: bugs, events, tasks, logs (VirtualMachine).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a reconfiguration, a power operation.
   - Search vmware.log of the VM and the vmkernel log of its host for errors and warnings in the slow period that contain the name of the VM.
   - Search for bugs that no known-bug article names.
   - Present what you found to the VMware admin, who interprets it. The Agent E2 has no remediation for it. The chance of a hit is low, because slowness rarely leaves an event or a log line.
   - If no step found a cause, say that the cause is outside the VM and its host: the application, a dependency, or the network beyond the host. vSphere has no counter for these.

## Order rationale
- The window and the Guest OS quantification are the symptom's input, not steps: no vSphere counter is read before the application team has named the window.
- Alerts come first: they are event based and already analysed, so they are the cheapest way to see the past, and the platform has already reached a conclusion.
- The Guest OS flows and VM Performance (%) are two independent checks. An AI runs the checks, so both run at the same time, and both results are needed. The Guest OS flows lead to no check of the VM, because the Guest OS is a separate realm ([`vsphere/architecture/vm-vs-guest-os`](../../../architecture/vm-vs-guest-os.md)). The two results meet at the end, in the answer.
- VM Performance (%) is the overall monitoring: its low counters tell which technology flow to read most closely, and the flow still checks all of them.
- The parallel checks are independent: one for each technology, and the others of the VM (Tools, virtual hardware version).
- Known and unknown are split. A known bug, a known event or task and a known log entry have a documented remediation, so the flow can supply it. They come first, one step each. The unknown comes last, in one step: the flow presents the results to the VMware admin to interpret.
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
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the VM, its host and its datastores in the window
  object: VirtualMachine
  then: {guest-os: 2, vm: 3}
- step: 2
  phase: entry
  kind: handoff
  flow: guest-os/system/troubleshooting/ms-windows-slow
  relationship: vm-gos
  handoffs:
  - {flow: guest-os/system/troubleshooting/linux-os-slow, relationship: vm-gos}
  then: {result: end}
- step: 3
  phase: entry
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
  then: {cpu: 4, memory: 5, storage: 6, network: 7, tools: 8, hardware: 9}
- step: 4
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/vm-cpu-slow
  then: {done: 10}
- step: 5
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  then: {done: 10}
- step: 6
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/vm-storage-slow
  relationship: vm-ds
  then: {done: 10}
- step: 7
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/vm-network-slow
  relationship: vm-esxi
  then: {done: 10}
- step: 8
  phase: problem
  kind: setting
  object: VirtualMachine
  path: guest.toolsVersionStatus2 and guest.toolsRunningStatus
  compare: the version supported by the ESXi build
  then: {done: 10}
- step: 9
  phase: problem
  kind: setting
  object: VirtualMachine
  path: config.version
  compare: the ESXi version and the other VMs of the cluster
  then: {done: 10}
- step: 10
  phase: closing
  kind: known-bug
  terms: VMware Tools, virtual hardware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {otherwise: 11}
- step: 11
  phase: closing
  kind: event
  object: VirtualMachine
  window: the slow window
  search: snapshot created or consolidated, vMotion, HA restart, VMware Tools or virtual hardware upgrade
  then: {otherwise: 12}
- step: 12
  phase: closing
  kind: log
  file: vmware.log of the VM and the vmkernel log of its host
  object: VirtualMachine
  keywords: the log entries that the known bugs name, in the window
  unlikely: true
  then: {otherwise: 13}
- step: 13
  phase: closing
  kind: unknown
  object: VirtualMachine
  window: the slow window
  search: a change no other step covers, errors and warnings with the VM name in vmware.log and the vmkernel log, bugs no known article names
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

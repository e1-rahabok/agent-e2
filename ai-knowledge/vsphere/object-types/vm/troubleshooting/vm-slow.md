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
  S3 --> S10
  S3 --> S11
  subgraph Parallel["Checked in parallel"]
    S4[4. CPU slow]
    S5[5. Memory slow]
    S6[6. Storage slow]
    S7[7. Network slow]
    subgraph Others["Others, in this file"]
      S8[8. VMware Tools]
      S9[9. Virtual hardware version]
      S10[10. EVC mode]
      S11[11. Fault Tolerance]
    end
  end
  S4 & S5 & S6 & S7 & S8 & S9 & S10 & S11 --> S12[12. Known bugs]
  S12 --> S13[13. Known vCenter events and tasks]
  S13 --> S14[14. Known logs]
  S14 --> S15[15. Unknown: bugs, events, tasks, logs]
  click S4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click S5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click S6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click S7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks, in order
Step 1 comes first. Steps 2 and 3 are independent: do them at the same time. Step 2 opens the flow of the Guest OS and leads to no other step of this flow. Step 3 leads to steps 4 to 11. Do not wait for the result of step 2 before you start them. Steps 4 to 11 are independent: do them in any order and read all their results before step 12. Steps 4 to 7 each open the flow of one technology, and that flow reads the metrics of the technology. Steps 8 to 11 are the other checks of the VM, kept in this file.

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
   - Keep the result of the Guest OS flow. Read it beside the results of steps 3 to 15 when this flow ends, and report the two realms separately. See Interpretation.
3. VM Performance (%) (VirtualMachine).
   - Read VM Performance (%) and its colour band. See [`vsphere/object-types/vm/vm-performance`](../vm-performance.md). The band shows how bad the VM is.
   - This is the overall monitoring, so it does not end the flow. Find which of its counters makes the score low, and note them. Give the flow of that technology the most attention in steps 4 to 7.
   - Go to → step 4, → step 5, → step 6, → step 7, → step 8, → step 9, → step 10 and → step 11.
4. CPU slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../../technology/cpu/troubleshooting/vm-cpu-slow.md). It reads VM CPU Ready, Co-stop, Overlap, Other Wait, Run and Usage. It also checks the limits, the shares and the other CPU causes.
   - After steps 4 to 11, go to → step 12.
5. Memory slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../../technology/memory/vm-memory-slow.md). It reads VM Memory Latency and VM Memory Consumed. It also checks the other memory causes.
   - After steps 4 to 11, go to → step 12.
6. Storage slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../../technology/storage/troubleshooting/vm-storage-slow.md). It reads the disk latency, the outstanding IO, the IOPS and the throughput. It also checks the other storage causes.
   - After steps 4 to 11, go to → step 12.
7. Network slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/network/vm-network-slow`](../../../technology/network/vm-network-slow.md). It reads the transmit drops, the receive drops and the throughput. It also checks the other network causes.
   - After steps 4 to 11, go to → step 12.
8. VMware Tools (VirtualMachine).
   - Read the version and the running status of VMware Tools.
   - Compare the version with the version that the ESXi build supports. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: an old or stopped VMware Tools slows the virtual devices and the memory reclaim.
   - After steps 4 to 11, go to → step 12.
9. Virtual hardware version (VirtualMachine).
   - Read the virtual hardware version of the VM. Compare it with the ESXi version and with the other VMs of the cluster. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: a VM on an old version does not have the newer virtual devices. A VM with a version above the version of the host cannot move to that host.
   - After steps 4 to 11, go to → step 12.
10. EVC mode (VirtualMachine).
   - Read the EVC mode of the VM (Enhanced vMotion Compatibility): the column EVC CPU Mode in the VMs tab of its cluster or host.
   - If the column is empty, the VM is powered off and has no EVC mode of its own. Power the VM on, and read the column again.
   - Read the newest EVC mode that the CPU of its host supports: the property `vCommunity|Configuration|Max EVC` of the host, which the VCF vCommunity Adapter publishes, or `summary.maxEVCModeKey` of the host in the vSphere API.
   - Compare the two modes. The EVC mode of the VM must not be behind the actual CPU.
   - If the EVC mode is not behind, EVC is not the cause. A powered-on VM with no EVC mode of its own, outside an EVC cluster, shows the mode of its host.
   - If the EVC mode is behind, the VM does not see the newer CPU features. Only software that uses a hidden feature is slower, such as encryption that needs AES-NI. Ask the application team if the slow software uses such a feature.
   - Reason: EVC hides CPU features. EVC does not lower the CPU frequency, so no CPU counter of the VM shows the loss.
   - If the VM has an EVC mode of its own, raise that mode while the VM is powered off. The mode of the VM cannot be newer than the mode of its cluster.
   - If the cluster or the host already has a newer EVC mode than the VM, power the VM off and on. A restart of the Guest OS is not enough. Reason: a running VM keeps the mode that it had at power-on.
   - If the EVC mode of the cluster holds the VM back, the setting belongs to the cluster. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](../../cluster/configuration/cluster-configuration-review.md), section EVC mode.
   - After steps 4 to 11, go to → step 12.
11. Fault Tolerance (VirtualMachine).
   - Read the Fault Tolerance state of the VM. If Fault Tolerance is off, it is not the cause.
   - If Fault Tolerance is on, find the host and the datastore of the Secondary VM. Read them for the slow period: the CPU of the host, the Fault Tolerance logging network, and the latency of the datastore. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md), section Fault Tolerance.
   - If the host, the logging network or the datastore of the Secondary VM is short of capacity, that shortage slows the Primary VM. Reason: ESXi slows the Primary VM so that the Secondary VM can keep up.
   - The sign of this cause is a slow Primary VM on a host with idle CPU time.
   - If the host, the logging network and the datastore of the Secondary VM all have spare capacity, the Secondary VM does not slow the Primary VM.
   - If the users complain about network response, compare the packet latency with the time before Fault Tolerance was on. Reason: Fault Tolerance adds packet latency, in the order of milliseconds.
   - Search the slow period for a start of Fault Tolerance, a power-on or a failover of the VM. Reason: each of these starts a full synchronization, which loads the vMotion network and the CPU for a time.
   - If the Secondary VM is the cause, remove the shortage. For the CPU or the logging network, move the Secondary VM to a host with less load. For the CPU, a CPU reservation on the Primary VM also helps, because it applies to both VMs. For the datastore, turn Fault Tolerance off and on, and place the Secondary VM on another datastore.
   - After steps 4 to 11, go to → step 12.
12. Known bugs (VirtualMachine).
   - Search the Broadcom knowledge base for known bugs of the VMware Tools version, the virtual hardware version and the ESXi build. Add the words of the complaint.
   - Most known bugs are about configuration: an older version or an incompatible setting.
   - A known bug has a documented remediation. Give it with the finding.
   - Go to → step 13.
13. Known vCenter events and tasks (VirtualMachine).
   - Search the vCenter events and tasks of the VM in the slow period for a snapshot that was taken or consolidated ([`vsphere/technology/storage/concepts/snapshot-impact`](../../../technology/storage/concepts/snapshot-impact.md)).
   - Search for a vMotion and its stun time ([`vsphere/object-types/vm/vmotion`](../vmotion.md)), an HA restart, and an upgrade of VMware Tools or the virtual hardware.
   - Search for a disk extension: a task that reconfigured the VM and raised the size of a virtual disk.
   - If a disk extension ran in the slow period, search vmware.log of the VM at the time of the task for `Checkpoint_Unstun: vm stopped for`. The number is the stun time in microseconds.
   - Compare the stun time with the row flow-vm-disk-extension-stun-time. If the stun time is above the row, the disk extension explains a freeze at that time. If the stun time is below the row, the disk extension is not the cause.
   - If vmware.log has no such line, read the duration of the task. The stun time is not longer than the task. If the duration is below the row, the disk extension is not the cause. If the duration is above the row, report the disk extension as a possible cause, because the stun time is unknown.
   - Reason: ESXi stuns the VM while it extends a disk, and for longer when the disk is eager zeroed thick. A stun explains a short freeze. It does not explain a VM that is slow all day.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance, and so a documented remediation.
   - Go to → step 14.
14. Known logs (VirtualMachine).
   - Search vmware.log of the VM, in its folder on the datastore, and the vmkernel log of its host, for the log entries that the known bugs of step 12 name, in the slow period.
   - Do not read the vCenter Server log. Reason: vCenter runs no VM.
   - Do not read the log of the Guest OS here. The Guest OS flows read it.
   - A known log entry has a documented remediation. Give it with the finding.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 15.
15. Unknown: bugs, events, tasks, logs (VirtualMachine).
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
- The parallel checks are independent: one for each technology, and the others of the VM (Tools, virtual hardware version, EVC mode, Fault Tolerance). These others are settings that no counter of the VM names as the cause.
- Known and unknown are split. A known bug, a known event or task and a known log entry have a documented remediation, so the flow can supply it. They come first, one step each. The unknown comes last, in one step: the flow presents the results to the VMware admin to interpret.
- Many VMs slow at once is a question of the parent flow (host, cluster, pool, datastore, port group), because this flow is for one VM.

## Interpretation
- Contention on one resource → that resource's flow, then configuration, known bug and log for the cause.
- No VM contention, and the Guest OS flow found a wait inside the Guest OS → the Guest OS is short of vCPU or memory, or the application is the bottleneck.
- Contention and a configuration finding (a limit, an old version) → fix the configuration first.
- No contention, queues normal, configuration clean, no known bug, nothing in the logs → not a vSphere cause.

## Misconceptions
- "The VM runs on a new CPU, so it uses all the features of that CPU" → an old EVC mode hides the newer features until the mode is raised and the VM is powered off and on.
- "The host of the VM is idle, so no host slows this VM" → with Fault Tolerance, a busy host of the Secondary VM slows the Primary VM.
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
  then: {cpu: 4, memory: 5, storage: 6, network: 7, tools: 8, hardware: 9, evc: 10, fault-tolerance: 11}
- step: 4
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/vm-cpu-slow
  then: {done: 12}
- step: 5
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  then: {done: 12}
- step: 6
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/vm-storage-slow
  relationship: vm-ds
  then: {done: 12}
- step: 7
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/vm-network-slow
  relationship: vm-esxi
  then: {done: 12}
- step: 8
  phase: problem
  kind: setting
  object: VirtualMachine
  path: guest.toolsVersionStatus2 and guest.toolsRunningStatus
  compare: the version supported by the ESXi build
  then: {done: 12}
- step: 9
  phase: problem
  kind: setting
  object: VirtualMachine
  path: config.version
  compare: the ESXi version and the other VMs of the cluster
  then: {done: 12}
- step: 10
  phase: problem
  kind: setting
  object: VirtualMachine
  path: EVC CPU Mode (column of the VMs tab; runtime.minRequiredEVCModeKey is the nearest property of the vSphere API)
  compare: the newest EVC mode that the CPU of its host supports (summary.maxEVCModeKey of the host)
  then: {done: 12}
- step: 11
  phase: problem
  kind: setting
  object: VirtualMachine
  path: runtime.faultToleranceState
  compare: off, or on with the load of the host, the logging network and the datastore of the Secondary VM
  then: {done: 12}
- step: 12
  phase: closing
  kind: known-bug
  terms: VMware Tools, virtual hardware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {otherwise: 13}
- step: 13
  phase: closing
  kind: event
  object: VirtualMachine
  window: the slow window
  search: snapshot created or consolidated, vMotion, disk extension, HA restart, VMware Tools or virtual hardware upgrade
  then: {otherwise: 14}
- step: 14
  phase: closing
  kind: log
  file: vmware.log of the VM and the vmkernel log of its host
  object: VirtualMachine
  keywords: the log entries that the known bugs name, in the window
  unlikely: true
  then: {otherwise: 15}
- step: 15
  phase: closing
  kind: unknown
  object: VirtualMachine
  window: the slow window
  search: a change no other step covers, errors and warnings with the VM name in vmware.log and the vmkernel log, bugs no known article names
  then: {nothing found: end}
internal_derive:
- vsphere/object-types/vm/configuration/vm-configuration-review
- vsphere/object-types/cluster/configuration/cluster-configuration-review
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
  document: Knowledge base; VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), pp. 649-657, 969, 1530, 2008-2009; Performance Best Practices for VMware vSphere 9.1 (revision 20260624), pp. 84-85
  path: project/sources/evc-fault-tolerance-disk-extension.md
corrections: []
review_notes:
- "Step 10: the vSphere API reference calls runtime.minRequiredEVCModeKey a general indicator of the CPU features that the VM uses: the EVC mode with the fewest features that could admit the VM. Compare it with the column EVC CPU Mode in the lab, for a VM with an EVC mode of its own and for a VM that kept an old mode"
- "Step 13: no source shows the line `Checkpoint_Unstun` for a disk extension; Broadcom KB 452032 and KB 432796 show it for snapshots and a hot add, read as search summaries. Check it on a disk extension in the lab, and open https://knowledge.broadcom.com/external/article/452032"
- "Step 13: the stun limit of a disk extension is the limit of the vMotion stun time; no vendor document gives one (Q-E2-274)"
status: draft
```

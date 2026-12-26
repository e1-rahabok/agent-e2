# Users say the VM is slow

## Symptom
- Users or the application owner report that a VM (and its application) is slow. A complaint starts the reactive process: no health check first.
- No metric has been named yet, and users rarely tell the Guest OS from the VM. Establish the facts first, then explain them; do not jump to a cause.
- Unreachable or failing is down: the availability process, not this flow.

## Flow
```mermaid
flowchart TD
  subgraph Entry["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Overall["2. Guest OS and score"]
    S21["2.1 Guest OS flows"]
    S22["2.2 VM Performance (%)"]
  end
  subgraph Checks["3. Checks of the VM"]
    S31["3.1 CPU slow"]
    S32["3.2 Memory slow"]
    S33["3.3 Storage slow"]
    S34["3.4 Network slow"]
    S35["3.5 VMware Tools"]
    S36["3.6 Virtual hardware version"]
    S37["3.7 Fault Tolerance"]
    S38["3.8 Virtualization-based security (Windows VM)"]
  end
  subgraph Closing["4. Closing"]
    S41["4.1 Known bugs"]
    S42["4.2 Known vCenter events and tasks"]
    S43["4.3 Unknown: bugs, events, tasks, logs"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S37 ~~~ S38 ~~~ S41 ~~~ S42 ~~~ S43
  S41 -->|a known bug names a log entry| S411["4.1.1 Known logs"]
  S21 -->|Windows VM| TA["Windows is slow"]
  S21 -->|Linux VM| TB["Linux is slow"]
  click S31 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click S32 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click S33 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click S34 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.1 opens the flow of the Guest OS and leads to no other step of this flow. Do not wait for its result before you start phase 3. Steps 3.1 to 3.4 each open the flow of one technology, and that flow reads the metrics of the technology. Steps 3.5 to 3.8 are the other checks of the VM, kept in this file.

### 1. Alerts

1.1 Active alerts (VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the VM, its host and its datastores.
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
   - An alert on the VM is a symptom. Its text can name the cause.

### 2. Guest OS and score
Do this phase in every case.

2.1 Guest OS flows (VirtualMachine).
   - The Guest OS is a separate realm from the VM. This flow holds the step only because one VM runs one Guest OS, and the user does not tell the two apart. Each Guest OS has a flow of its own.
   - If the Guest OS is Windows, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md).
   - If the Guest OS is Linux, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - This step leads to no check of the VM. Reason: the VM does not see the queues inside the Guest OS, and the Guest OS does not see the waits of the VM. A result in one realm does not replace a check in the other.
   - The flow of the Guest OS can end with the instruction to open the VM flow. This flow is that VM flow and already runs, so do not start it again.
   - Keep the result of the Guest OS flow. Read it beside the results of the other steps when this flow ends, and report the two realms separately. See Interpretation.

2.2 VM Performance (%) (VirtualMachine).
   - Read VM Performance (%) and its colour band. See [`vsphere/object-types/vm/vm-performance`](../vm-performance.md). The band shows how bad the VM is.
   - This is the overall monitoring, so it does not end the flow. Find which of its counters makes the score low, and note them. Give the flow of that technology the most attention in steps 3.1 to 3.4.

### 3. Checks of the VM
Do this phase in every case. Read all the results before phase 4.

3.1 CPU slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../../technology/cpu/troubleshooting/vm-cpu-slow.md). It reads VM CPU Ready, Co-stop, Overlap, Other Wait, Run and Usage. It also checks the limits, the shares and the other CPU causes.

3.2 Memory slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../../technology/memory/vm-memory-slow.md). It reads VM Memory Latency and VM Memory Consumed. It also checks the other memory causes.

3.3 Storage slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../../technology/storage/troubleshooting/vm-storage-slow.md). It reads the disk latency, the outstanding IO, the IOPS and the throughput. It also checks the other storage causes.

3.4 Network slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/network/vm-network-slow`](../../../technology/network/vm-network-slow.md). It reads the transmit drops, the receive drops and the throughput. It also checks the other network causes.

3.5 VMware Tools (VirtualMachine).
   - Read the version and the running status of VMware Tools.
   - Compare the version with the version that the ESXi build supports. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: an old or stopped VMware Tools slows the virtual devices and the memory reclaim.

3.6 Virtual hardware version (VirtualMachine).
   - Read the virtual hardware version of the VM. Compare it with the ESXi version and with the other VMs of the cluster. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md).
   - Reason: a VM on an old version does not have the newer virtual devices. A VM with a version above the version of the host cannot move to that host.

3.7 Fault Tolerance (VirtualMachine).
   - Read the Fault Tolerance state of the VM. If Fault Tolerance is off, it is not the cause.
   - If Fault Tolerance is on, find the host and the datastore of the Secondary VM. Read them for the slow period: the CPU of the host, the Fault Tolerance logging network, and the latency of the datastore. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md), section Fault Tolerance.
   - If the host, the logging network or the datastore of the Secondary VM is short of capacity, that shortage slows the Primary VM. Reason: ESXi slows the Primary VM so that the Secondary VM can keep up.
   - The sign of this cause is a slow Primary VM on a host with idle CPU time.
   - If the host, the logging network and the datastore of the Secondary VM all have spare capacity, the Secondary VM does not slow the Primary VM.
   - If the users complain about network response, compare the packet latency with the time before Fault Tolerance was on. Reason: Fault Tolerance adds packet latency, in the order of milliseconds.
   - Search the slow period for a start of Fault Tolerance, a power-on or a failover of the VM. Reason: each of these starts a full synchronization, which loads the vMotion network and the CPU for a time.
   - If the Secondary VM is the cause, remove the shortage. For the CPU or the logging network, move the Secondary VM to a host with less load. For the CPU, a CPU reservation on the Primary VM also helps, because it applies to both VMs. For the datastore, turn Fault Tolerance off and on, and place the Secondary VM on another datastore.

3.8 Virtualization-based security (VirtualMachine).
   - Do this step only when the Guest OS is Windows. Do it also when the other steps found a cause. Reason: virtualization-based security (VBS) is a setting, and no counter of the VM or of Windows names VBS as the cause.
   - VBS is a security feature of Windows. Windows runs a small hypervisor inside the VM and isolates a part of the memory. ESXi stays the hypervisor of the VM. Broadcom calls this nested virtualization and states that it can impact performance.
   - In Windows, open System Information (`msinfo32.exe`). Read `Virtualization-based security` in the System Summary. The value is Running, Enabled but not running, or Not enabled.
   - In the vSphere Client, read the VM setting Edit Settings > VM Options > Virtualization Based Security. To read the setting for many VMs, show the VBS column in the list of virtual machines.
   - If Windows shows Not enabled, VBS is not the cause.
   - If Windows shows Running or Enabled but not running, and the VM setting is off, the two sides differ. This difference is a possible cause. Reason: Broadcom states that the VBS options that stay in Windows can cause performance issues after VBS is turned off in vSphere. Turn VBS off in Windows too, or turn the VM setting on again.
   - If Windows shows Enabled but not running, and the VM setting is on, VBS does not run, so its cost is not the cause. Report the state to the Windows team. Reason: Windows does not have the protection that its policy asks for.
   - If Windows shows Running, and the VM setting is on, VBS is a possible cause. It is not proof.
   - If the host has memory tiering, read the VM's advanced setting `sched.mem.enableNestedTiering`. By default, memory tiering is off for a VM with nested virtualization, so a VBS VM keeps its memory in DRAM. The vSphere 9.1 documentation lets a VBS VM opt in with `sched.mem.enableNestedTiering = TRUE`, and says to test the workload first. Performance Best Practices for vSphere 9.1 states that vSphere 9.1 does not support VBS with memory tiering. Treat the opt-in as unsupported: do not recommend it, and report a VM that has it as a possible cause of the slowness, with the host's NVMe read bandwidth for that VM.
   - For a possible cause, read the CPU model of the ESXi host that ran the VM in the slow period. On Intel, Broadcom recommends Skylake-EP or later for the best performance, and Sandy Bridge can be slow. On AMD, Broadcom asks for Zen 2 (Rome) or later, and an older CPU can be slow.
   - For a possible cause, read the date when VBS was turned on. If the application was already slow before that date, VBS does not explain the start of the slowness.
   - To prove the cause, measure the transaction that the users call slow on a test copy of the VM, with VBS on and then with VBS off. Broadcom gives no figure for the slowdown, so do not quote one.
   - Ask the security team before VBS is turned off. Reason: Credential Guard and memory integrity need VBS.
   - To turn VBS off, do the Windows side first: turn off the VBS options in Windows, and restart Windows. Then power off the VM, and clear the Virtualization Based Security setting in vSphere.

### 4. Closing
Do this phase in every case.

4.1 Known bugs (VirtualMachine).
   - Search the Broadcom knowledge base for known bugs of the VMware Tools version, the virtual hardware version and the ESXi build. Add the words of the complaint.
   - Most known bugs are about configuration: an older version or an incompatible setting.
   - A known bug has a documented remediation. Give it with the finding.
   - If a known bug names a log entry, → step 4.1.1.

4.1.1 Known logs (VirtualMachine).
   - Do this step only when Known bugs names a log entry.
   - Search vmware.log of the VM, in its folder on the datastore, and the vmkernel log of its host, for the log entries that the known bugs name, in the slow period.
   - Do not read the vCenter Server log. Reason: vCenter runs no VM.
   - Do not read the log of the Guest OS here. The Guest OS flows read it.
   - A known log entry has a documented remediation. Give it with the finding.
   - The chance of a hit is low, because slowness rarely leaves a log line.

4.2 Known vCenter events and tasks (VirtualMachine).
   - Search the vCenter events and tasks of the VM in the slow period for a snapshot that was taken or consolidated ([`vsphere/technology/storage/concepts/snapshot-impact`](../../../technology/storage/concepts/snapshot-impact.md)).
   - Search for a vMotion and its stun time ([`vsphere/object-types/vm/vmotion`](../vmotion.md)), an HA restart, and an upgrade of VMware Tools or the virtual hardware.
   - Search for a disk extension: a task that reconfigured the VM and raised the size of a virtual disk.
   - If a disk extension ran in the slow period, search vmware.log of the VM at the time of the task for `Checkpoint_Unstun: vm stopped for`. The number is the stun time in microseconds.
   - Compare the stun time with the row flow-vm-disk-extension-stun-time. If the stun time is above the row, the disk extension explains a freeze at that time. If the stun time is below the row, the disk extension is not the cause.
   - If vmware.log has no such line, read the duration of the task. The stun time is not longer than the task. If the duration is below the row, the disk extension is not the cause. If the duration is above the row, report the disk extension as a possible cause, because the stun time is unknown.
   - Reason: ESXi stuns the VM while it extends a disk, and for longer when the disk is eager zeroed thick. A stun is a short pause, and a short pause can be the complaint. Slowness normally comes in short bursts at random times, and a 1-minute average hides them.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance, and so a documented remediation.

4.3 Unknown: bugs, events, tasks, logs (VirtualMachine).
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
- The parallel checks are independent: one for each technology, and the others of the VM (Tools, virtual hardware version, Fault Tolerance, virtualization-based security). These others are settings that no counter of the VM names as the cause.
- Known and unknown are split. A known bug, a known event or task and a known log entry have a documented remediation, so the flow can supply it. They come first, one step each. The known log entries follow the known bugs, because a known bug names the entry to search for. The unknown comes last, in one step: the flow presents the results to the VMware admin to interpret.
- Many VMs slow at once is a question of the parent flow (host, cluster, pool, datastore, port group), because this flow is for one VM.

## Interpretation
- Contention on one resource → that resource's flow, then configuration, known bug and log for the cause.
- No VM contention, and the Guest OS flow found a wait inside the Guest OS → the Guest OS is short of vCPU or memory, or the application is the bottleneck.
- Contention and a configuration finding (a limit, an old version) → fix the configuration first.
- VBS on in Windows and in vSphere → a normal, supported security setup with a possible cost. Prove the cost before anyone gives up the protection.
- VBS on, and the VM opted in to memory tiering → Broadcom does not support the combination in vSphere 9.1. Report it, whatever the counters show.
- No contention, queues normal, configuration clean, no known bug, nothing in the logs → not a vSphere cause.

## Misconceptions
- "The host of the VM is idle, so no host slows this VM" → with Fault Tolerance, a busy host of the Secondary VM slows the Primary VM.
- "Windows runs its own hypervisor for VBS, so ESXi is not the hypervisor any more" → ESXi still runs the VM. The Windows hypervisor runs inside the VM, as a second layer.
- "Memory tiering works for a VBS VM, because the documentation has an opt-in" → the documentation names the setting, and Performance Best Practices for vSphere 9.1 states that VBS with memory tiering is not supported. Both hold: a setting exists, and support does not.
- "Clear the VBS setting in vSphere to turn VBS off" → the Windows options stay on and can cause performance issues. Turn VBS off in Windows first.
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
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the VM, its host and its datastores in the window
  object: VirtualMachine
- step: '2.1'
  phase: entry
  kind: handoff
  flow: guest-os/system/troubleshooting/ms-windows-slow
  relationship: vm-gos
  handoffs:
  - {flow: guest-os/system/troubleshooting/linux-os-slow, relationship: vm-gos}
  then: {result: end}
- step: '2.2'
  phase: entry
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
- step: '3.1'
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- step: '3.2'
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
- step: '3.3'
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/vm-storage-slow
- step: '3.4'
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/vm-network-slow
- step: '3.5'
  phase: problem
  kind: setting
  object: VirtualMachine
  path: guest.toolsVersionStatus2 and guest.toolsRunningStatus
  compare: the version supported by the ESXi build
- step: '3.6'
  phase: problem
  kind: setting
  object: VirtualMachine
  path: config.version
  compare: the ESXi version and the other VMs of the cluster
- step: '3.7'
  phase: problem
  kind: setting
  object: VirtualMachine
  path: runtime.faultToleranceState
  compare: off, or on with the load of the host, the logging network and the datastore of the Secondary VM
- step: '3.8'
  phase: problem
  kind: setting
  object: VirtualMachine
  path: config.flags.vbsEnabled (Edit Settings > VM Options > Virtualization Based Security)
  compare: the state of Virtualization-based security in System Information (msinfo32) of Windows
- step: '4.1'
  phase: closing
  kind: known-bug
  terms: VMware Tools, virtual hardware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {a known bug names a log entry: '4.1.1'}
- step: '4.1.1'
  phase: closing
  kind: log
  file: vmware.log of the VM and the vmkernel log of its host
  object: VirtualMachine
  keywords: the log entries that the known bugs name, in the window
  unlikely: true
- step: '4.2'
  phase: closing
  kind: event
  object: VirtualMachine
  window: the slow window
  search: snapshot created or consolidated, vMotion, disk extension, HA restart, VMware Tools or virtual hardware upgrade
- step: '4.3'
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
- vsphere/object-types/vm/vm-performance-health-check
- vsphere/object-types/vm/vm-health-check
- vsphere/architecture/vm-vs-guest-os
source:
  document: Knowledge base; VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), pp. 969, 1530, 1735-1739, 1846, 2008-2009; Performance Best Practices for VMware vSphere 9.1 (revision 20260624), pp. 56, 84-85; Microsoft Learn, Windows security and SQL Server documentation (fetched 2026-12-24)
  path: 'project/sources/evc-fault-tolerance-disk-extension.md. Step 3.8: Performance Best Practices p. 56 (Microsoft Virtualization-Based Security); the flag vbsEnabled in the vSphere API reference (https://developer.broadcom.com/xapis/virtual-infrastructure-json-api/latest/data-structures/VirtualMachineFlagInfo/); vSphere Security pp. 1735-1739 (https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1/vsphere-security/securing-windows-guest-operating-systems-with-virtual-based-security/virtualization-based-security-best-practices.html); Microsoft, states in msinfo32 (https://learn.microsoft.com/sql/relational-databases/security/encryption/always-encrypted-enclaves-no-attestation-plan) and memory integrity (https://learn.microsoft.com/windows/security/hardware-security/enable-virtualization-based-protection-of-code-integrity)'
corrections:
- 'Step 3.8, memory tiering: the vSphere 9.1 documentation (Memory Tiering over NVMe, Virtual Machine Profiles, p. 1846) says a VBS VM can opt in to memory tiering with sched.mem.enableNestedTiering = TRUE. Performance Best Practices for vSphere 9.1 (p. 56) says vSphere 9.1 does not support VBS with memory tiering. The knowledge base follows the stricter statement: unsupported.'
review_notes:
- "Step 4.2: no source shows the line `Checkpoint_Unstun` for a disk extension; Broadcom KB 452032 and KB 432796 show it for snapshots and a hot add, read as search summaries. Check it on a disk extension in the lab, and open https://knowledge.broadcom.com/external/article/452032"
- "Step 4.2: the stun limit of a disk extension is the limit of the vMotion stun time; no vendor document gives one (Q-E2-274)"
status: draft
```

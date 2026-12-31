# Users say the VM is slow

## Symptom
- Users or the application owner report that a VM (and its application) is slow. A complaint starts the reactive process: no health check first.
- Ask the application team for the slow period before you read a vSphere counter.
- Many VMs slow at once is a question for the flow of their host, cluster, resource pool, datastore or port group. This flow is for one VM.
- No metric has been named yet, and users rarely tell the Guest OS from the VM. Establish the facts first, then explain them; do not jump to a cause.
- Unreachable or failing is down: the availability process, not this flow.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Guest["2. Guest OS"]
    S21["2.1 Guest OS flows"]
  end
  subgraph Score["3. Performance (%)"]
    S31["3.1 VM Performance (%)"]
  end
  subgraph Metrics["4. Metrics"]
    S41["4.1 Check CPU of the VM"]
    S42["4.2 Check memory of the VM"]
    S43["4.3 Check storage of the VM"]
    S44["4.4 Check network of the VM"]
  end
  subgraph Config["5. Configuration"]
    S51["5.1 VMware Tools"]
    S52["5.2 Virtual hardware version"]
    S53["5.3 NUMA"]
    S54["5.4 Virtualization-based security (Windows VM)"]
    S55["5.5 Fault Tolerance"]
  end
  subgraph Events["6. Events, logs and known bugs"]
    S61["6.1 Known vCenter events and tasks"]
    S62["6.2 Known bugs"]
    S63["6.3 Unknown: bugs, events, tasks, logs"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44 ~~~ S51 ~~~ S52 ~~~ S53 ~~~ S54 ~~~ S55 ~~~ S61 ~~~ S62 ~~~ S63
  S53 -->|the memory or the home node moves| S531["5.3.1 NUMA migration"]
  S53 -->|more than one home node| S532["5.3.2 Virtual NUMA layout"]
  S62 -->|a known bug names a log entry| S621["6.2.1 Known logs"]
  S21 -->|Windows VM| TA(["Next object: Windows is slow"])
  S21 -->|Linux VM| TB(["Next object: Linux is slow"])
  click LS41 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click LS42 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click LS43 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click LS44 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
  S41 -->|always| LS41(["Details: VM CPU slow"])
  S42 -->|always| LS42(["Details: VM Memory slow"])
  S43 -->|always| LS43(["Details: VM Storage slow"])
  S44 -->|always| LS44(["Details: VM Network slow"])
  class LS41,LS42,LS43,LS44,TA,TB detail
```

## Checks
Steps of one section, such as 4.1 and 4.2, are independent: do them together. A longer number is a follow-up: 5.3.1 and 5.3.2 follow 5.3 only, and 6.2.1 follows 6.2 only. Step 2.1 opens the flow of the Guest OS and leads to no other step of this flow. Do not wait for its result before you start section 3. Steps 4.1 to 4.4 each open the flow of one technology, and that flow reads the metrics of the technology. Steps 5.1 to 5.5 are the settings of the VM, kept in this file.

### 1. Alerts

1.1 Active alerts (VirtualMachine).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the VM, its host and its datastores.
   - Read the alerts first. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - An alert on the VM is a symptom. Its text can name the cause.

### 2. Guest OS
Do this phase in every case.

2.1 Guest OS flows (VirtualMachine).
   - The Guest OS is a separate realm from the VM. This flow holds the step only because one VM runs one Guest OS, and the user does not tell the two apart. Each Guest OS has a flow of its own.
   - If the Guest OS is Windows, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../guest-os/system/troubleshooting/ms-windows-slow.md).
   - If the Guest OS is Linux, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - This step leads to no check of the VM. A result in one realm does not replace a check in the other.
   - The flow of the Guest OS can end with the instruction to open the VM flow. This flow is that VM flow and already runs, so do not start it again.
   - Keep the result of the Guest OS flow. Read it beside the results of the other steps when this flow ends, and report the two realms separately.

### 3. Performance (%)
Do this phase in every case.

3.1 VM Performance (%) (VirtualMachine).
   - Read VM Performance (%) and its colour band. See [`vsphere/object-types/vm/vm-performance`](vm-performance.md). The band shows how bad the VM is.
   - This is the overall monitoring, so it does not end the flow. Find which of its counters makes the score low, and note them. Give the flow of that technology the most attention in steps 4.1 to 4.4.

### 4. Metrics
Do this phase in every case. Read all the results before section 6.

4.1 CPU slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../technology/cpu/troubleshooting/vm-cpu-slow.md). It reads the waits of the vCPUs and their speed, and finds the cause. Remote memory is read in step 5.3.

4.2 Memory slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md). It reads the memory wait of the VM, NVMe wait included, and the balloon. It also checks the other memory causes. The guest paging that a balloon causes is read in the Guest OS memory flow.

4.3 Storage slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../technology/storage/troubleshooting/vm-storage-slow.md). It reads the disk latency, the outstanding IO, the IOPS and the throughput. It also checks the other storage causes.

4.4 Network slow (VirtualMachine).
   - Open the flow → [`vsphere/technology/network/vm-network-slow`](../../technology/network/vm-network-slow.md). It reads the transmit drops, the receive drops and the throughput. It also checks the other network causes.

### 5. Configuration
Do this phase in every case.

5.1 VMware Tools (VirtualMachine).
   - Read the version and the running status of VMware Tools.
   - Compare the version with the version that the ESXi build supports. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md).

5.2 Virtual hardware version (VirtualMachine).
   - Read the virtual hardware version of the VM. Compare it with the ESXi version and with the other VMs of the cluster. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md).

5.3 NUMA (VirtualMachine).
   - NUMA is a check of the CPU and the memory together, so this flow reads it once for both. Remote memory makes each memory access slower while the vCPU is in Run. CPU Ready, CPU Co-stop and VM Memory Latency can all stay green.
   - Compare the vCPU count with the physical threads of one NUMA node of the host, and the memory of the VM with the memory of that node. Above the threads, the VM is wide. Above the memory, a part of its memory is remote. See [`vsphere/technology/cpu/concepts/numa`](../../technology/cpu/concepts/numa.md), section VM categories, and [`sp5-framework/capacity/vm-size`](../../../sp5-framework/capacity/vm-size.md).
   - Read NHN, N%L, NRMEM and NMIG in esxtop while the VM is slow. See [`vsphere/tools/esxtop/memory`](../../tools/esxtop/memory.md), section NUMA. NHN is the proof of the placement: by default, ESXi can split a VM that has more vCPUs than the node has cores, also when the VM fits the threads.
   - esxtop keeps no history. For a past slow period, run `sched-stats -t numa-clients` on the host and compare currLocal% (now) with cummLocal% (since power-on).
   - If NHN shows one home node and N%L stays at 100%, NUMA is not the cause.
   - If N%L is below 100%, take two samples. If N%L, NRMEM and NHN are the same at both, the placement is steady: the memory of the VM is larger than the node, or a setting holds the VM there.
   - If N%L or NHN changes between the samples, or NMIG is above 0, → step 5.3.1.
   - If NHN shows more than one home node, → step 5.3.2, also when N%L is at 100%.
   - If N%L is 0% or very low since the power-on and NMIG stays at 0, look for preallocated memory: PCI passthrough, vGPU, Fault Tolerance or Latency Sensitivity High. ESXi can pin that memory on another node at power-on. Set `numa.nodeAffinity` to the node of the vCPUs, with the VM powered off. See [`vsphere/technology/cpu/concepts/numa`](../../technology/cpu/concepts/numa.md), section Scheduler mechanics.
   - Read the settings that change the placement: `numa.vcpu.maxPerMachineNode`, `numa.nodeAffinity` and Scheduling Affinity. See [`vsphere/technology/cpu/configuration/numa-settings`](../../technology/cpu/configuration/numa-settings.md) and [`vsphere/technology/cpu/configuration/cpu-affinity`](../../technology/cpu/configuration/cpu-affinity.md).
   - To end steady remote memory, size the vCPUs and the memory within one NUMA node, after the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md). A smaller VM needs a power-off.

5.3.1 NUMA migration (VirtualMachine).
   - Do this step only when NUMA shows that N%L or NHN changes, or that NMIG is above 0.
   - Run `sched-stats -t numa-migration` on the host twice, 60 seconds apart, and compare the counters of the VM. See [`vsphere/technology/cpu/concepts/numa`](../../technology/cpu/concepts/numa.md), section Migration counters.
   - A few moves after a power-on, a vMotion or a large change of load are normal. The placement settles within minutes. No document gives a limit.
   - If the moves continue through the slow period and N%L does not recover, NUMA migration is a possible cause. ESXi copies the memory page by page after each move, and the VM reads remote memory until the copy ends.
   - If balanceMig or loadMig rises, the CPU load of the NUMA nodes is the reason. Read the load of each node: step 3.1.2 of [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). Remove the load, or move a VM to another host.
   - If localityMig rises every few seconds on ESXi 7.x or 8.x, read the host setting `Numa.LocalityWeightActionAffinity`. Set it to 0 when it is not 0. See [`vsphere/technology/cpu/configuration/numa-settings`](../../technology/cpu/configuration/numa-settings.md).
   - Do not stop the moves with CPU affinity: it takes the VM out of NUMA management.

5.3.2 Virtual NUMA layout (VirtualMachine).
   - Do this step only when NUMA shows more than one home node.
   - Read how many NUMA nodes the Guest OS sees: `lscpu` in Linux, `coreinfo -n` in Windows. Compare the count with the home nodes in NHN. See [`vsphere/technology/cpu/concepts/virtual-numa`](../../technology/cpu/concepts/virtual-numa.md).
   - If the Guest OS sees fewer nodes than NHN shows, the layout is a possible cause: the Guest OS cannot keep a thread near its memory. N%L does not show this loss, because N%L counts all home nodes of the VM as local.
   - Find why. CPU Hot Add deactivates vNUMA, unless `numa.allowHotadd` is TRUE on virtual hardware 20 or later. A VM with 8 vCPUs or fewer gets no vNUMA by default. A vMotion to a host with smaller nodes keeps the old layout.
   - If the counts are the same, the layout fits. The rest depends on how well the application uses NUMA.
   - To rebuild the layout, remove the reason, then power the VM off and on, on the host type where it will run. A restart of the Guest OS is not enough.

5.4 Virtualization-based security (VirtualMachine).
   - Do this step only when the Guest OS is Windows. Do it also when the other steps found a cause.
   - VBS is a security feature of Windows. Windows runs a small hypervisor inside the VM and isolates a part of the memory. ESXi stays the hypervisor of the VM. Broadcom calls this nested virtualization and states that it can impact performance.
   - In Windows, open System Information (`msinfo32.exe`). Read `Virtualization-based security` in the System Summary. The value is Running, Enabled but not running, or Not enabled.
   - In the vSphere Client, read the VM setting Edit Settings > VM Options > Virtualization Based Security. To read the setting for many VMs, show the VBS column in the list of virtual machines.
   - If Windows shows Not enabled, VBS is not the cause.
   - If Windows shows Running or Enabled but not running, and the VM setting is off, the two sides differ. This difference is a possible cause. Turn VBS off in Windows too, or turn the VM setting on again.
   - If Windows shows Enabled but not running, and the VM setting is on, VBS does not run, so its cost is not the cause. Report the state to the Windows team.
   - If Windows shows Running, and the VM setting is on, VBS is a possible cause. It is not proof. Prove the cost before anyone gives up the protection.
   - If the host has memory tiering, read the VM's advanced setting `sched.mem.enableNestedTiering`. By default, memory tiering is off for a VM with nested virtualization, so a VBS VM keeps its memory in DRAM. The vSphere 9.1 documentation lets a VBS VM opt in with `sched.mem.enableNestedTiering = TRUE`, and says to test the workload first. Performance Best Practices for vSphere 9.1 states that vSphere 9.1 does not support VBS with memory tiering. Treat the opt-in as unsupported: do not recommend it. Whatever the counters show, report a VM that has it as a possible cause of the slowness, with the host's NVMe read bandwidth for that VM.
   - For a possible cause, read the CPU model of the ESXi host that ran the VM in the slow period. On Intel, Broadcom recommends Skylake-EP or later for the best performance, and Sandy Bridge can be slow. On AMD, Broadcom asks for Zen 2 (Rome) or later, and an older CPU can be slow.
   - For a possible cause, read the date when VBS was turned on. If the application was already slow before that date, VBS does not explain the start of the slowness.
   - To prove the cause, measure the transaction that the users call slow on a test copy of the VM, with VBS on and then with VBS off. Broadcom gives no figure for the slowdown, so do not quote one.
   - Ask the security team before VBS is turned off.
   - To turn VBS off, do the Windows side first: turn off the VBS options in Windows, and restart Windows. Then power off the VM, and clear the Virtualization Based Security setting in vSphere.

5.5 Fault Tolerance (VirtualMachine).
   - Read the Fault Tolerance state of the VM. If Fault Tolerance is off, it is not the cause.
   - If Fault Tolerance is on, find the host and the datastore of the Secondary VM. Read them for the slow period: the CPU of the host, the Fault Tolerance logging network, and the latency of the datastore. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section Fault Tolerance.
   - If the host, the logging network or the datastore of the Secondary VM is short of capacity, that shortage slows the Primary VM.
   - The sign of this cause is a slow Primary VM on a host with idle CPU time.
   - If the host, the logging network and the datastore of the Secondary VM all have spare capacity, the Secondary VM does not slow the Primary VM.
   - If the users complain about network response, compare the packet latency with the time before Fault Tolerance was on.
   - Search the slow period for a start of Fault Tolerance, a power-on or a failover of the VM.
   - If the Secondary VM is the cause, remove the shortage. For the CPU or the logging network, move the Secondary VM to a host with less load. For the CPU, a CPU reservation on the Primary VM also helps, because it applies to both VMs. For the datastore, turn Fault Tolerance off and on, and place the Secondary VM on another datastore.

### 6. Events, logs and known bugs
Do this phase in every case. The known come first, because each known step has a documented remediation. The unknown is last.

6.1 Known vCenter events and tasks (VirtualMachine).
   - Search the vCenter events and tasks of the VM in the slow period for a snapshot that was taken or consolidated ([`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md)).
   - Search for a vMotion and its stun time ([`vsphere/object-types/vm/vmotion`](vmotion.md)), an HA restart, and an upgrade of VMware Tools or the virtual hardware.
   - Search for a disk extension: a task that reconfigured the VM and raised the size of a virtual disk.
   - If a disk extension ran in the slow period, search vmware.log of the VM at the time of the task for `Checkpoint_Unstun: vm stopped for`. The number is the stun time in microseconds.
   - Compare the stun time with the row flow-vm-disk-extension-stun-time. If the stun time is above the row, the disk extension explains a freeze at that time. If the stun time is below the row, the disk extension is not the cause.
   - If vmware.log has no such line, read the duration of the task. The stun time is not longer than the task. If the duration is below the row, the disk extension is not the cause. If the duration is above the row, report the disk extension as a possible cause, because the stun time is unknown.
   - Compare the time of each event or task with the slow period. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.

6.2 Known bugs (VirtualMachine).
   - Search the Broadcom knowledge base for known bugs of the VMware Tools version, the virtual hardware version and the ESXi build. Add the words of the complaint.
   - Most known bugs are about configuration: an older version or an incompatible setting.
   - A known bug has a documented remediation. Give it with the finding.
   - If a known bug names a log entry, → step 6.2.1.

6.2.1 Known logs (VirtualMachine).
   - Do this step only when Known bugs names a log entry.
   - Search vmware.log of the VM, in its folder on the datastore, and the vmkernel log of its host, for the log entries that the known bugs name, in the slow period.
   - Do not read the vCenter Server log.
   - Do not read the log of the Guest OS here. The Guest OS flows read it.
   - A known log entry has a documented remediation. Give it with the finding.
   - The chance of a hit is low, because slowness rarely leaves a log line.

6.3 Unknown: bugs, events, tasks, logs (VirtualMachine).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a reconfiguration, a power operation.
   - Search vmware.log of the VM and the vmkernel log of its host for errors and warnings in the slow period that contain the name of the VM.
   - Search for bugs that no known-bug article names.
   - Present what you found to the VMware admin, who interprets it. The Agent E2 has no remediation for it. The chance of a hit is low, because slowness rarely leaves an event or a log line.
   - If no step found a cause, say that the cause is outside the VM and its host: the application, a dependency, or the network beyond the host. vSphere has no counter for these.

## Metadata
```yaml
id: vsphere/object-types/vm/vm-slow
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
- step: '3.1'
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
- step: '4.1'
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- step: '4.2'
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
- step: '4.3'
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/vm-storage-slow
- step: '4.4'
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/vm-network-slow
- step: '5.1'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: guest.toolsVersionStatus2 and guest.toolsRunningStatus
  compare: the version supported by the ESXi build
- step: '5.2'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.version
  compare: the ESXi version and the other VMs of the cluster
- step: '5.3'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.hardware.numCPU, config.hardware.memoryMB and the numa.* options of the VM
  compare: the threads and the memory of one NUMA node of the host, with NHN, N%L, NRMEM and NMIG in esxtop
  then: {the memory or the home node moves: '5.3.1', more than one home node: '5.3.2'}
- step: '5.3.1'
  phase: cause
  kind: setting
  object: HostSystem
  path: Numa.LocalityWeightActionAffinity
  compare: 0, when localityMig in sched-stats rises between two samples
- step: '5.3.2'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.cpuHotAddEnabled and the vNUMA topology of the VM
  compare: the NUMA nodes that the Guest OS sees, against the home nodes in NHN
- step: '5.4'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.flags.vbsEnabled (Edit Settings > VM Options > Virtualization Based Security)
  compare: the state of Virtualization-based security in System Information (msinfo32) of Windows
- step: '5.5'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: runtime.faultToleranceState
  compare: off, or on with the load of the host, the logging network and the datastore of the Secondary VM
- step: '6.1'
  phase: cause
  kind: event
  object: VirtualMachine
  window: the slow window
  search: snapshot created or consolidated, vMotion, disk extension, HA restart, VMware Tools or virtual hardware upgrade
- step: '6.2'
  phase: closing
  kind: known-bug
  terms: VMware Tools, virtual hardware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {a known bug names a log entry: '6.2.1'}
- step: '6.2.1'
  phase: closing
  kind: log
  file: vmware.log of the VM and the vmkernel log of its host
  object: VirtualMachine
  keywords: the log entries that the known bugs name, in the window
  unlikely: true
- step: '6.3'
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
- vsphere/technology/cpu/concepts/numa
- vsphere/technology/cpu/concepts/virtual-numa
- vsphere/technology/cpu/configuration/numa-settings
- vsphere/technology/cpu/configuration/cpu-affinity
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/tools/esxtop/memory
- sp5-framework/capacity/vm-size
related:
- vsphere/architecture/log-files
- vsphere/object-types/vm/vm-performance-health-check
- vsphere/object-types/vm/vm-health-check
- vsphere/architecture/vm-vs-guest-os
source:
  document: Knowledge base; VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), pp. 969, 1530, 1735-1739, 1846, 1936-1946, 2008-2009; Performance Best Practices for VMware vSphere 9.1 (revision 20260624), pp. 56, 84-85; Microsoft Learn, Windows security and SQL Server documentation (fetched 2026-12-24)
  path: 'project/sources/evc-fault-tolerance-disk-extension.md. Step 5.3: project/sources/NUMA-observability.md > 5. Troubleshooting Runbook; vSphere Resource Management, Using NUMA Systems with ESX (pp. 1936-1946). Step 5.4: Performance Best Practices p. 56 (Microsoft Virtualization-Based Security); the flag vbsEnabled in the vSphere API reference (https://developer.broadcom.com/xapis/virtual-infrastructure-json-api/latest/data-structures/VirtualMachineFlagInfo/); vSphere Security pp. 1735-1739 (https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1/vsphere-security/securing-windows-guest-operating-systems-with-virtual-based-security/virtualization-based-security-best-practices.html); Microsoft, states in msinfo32 (https://learn.microsoft.com/sql/relational-databases/security/encryption/always-encrypted-enclaves-no-attestation-plan) and memory integrity (https://learn.microsoft.com/windows/security/hardware-security/enable-virtualization-based-protection-of-code-integrity)'
corrections:
- 'Step 5.4, memory tiering: the vSphere 9.1 documentation (Memory Tiering over NVMe, Virtual Machine Profiles, p. 1846) says a VBS VM can opt in to memory tiering with sched.mem.enableNestedTiering = TRUE. Performance Best Practices for vSphere 9.1 (p. 56) says vSphere 9.1 does not support VBS with memory tiering. The knowledge base follows the stricter statement: unsupported.'
review_notes:
- "Steps 5.3 and 5.3.1: no document found defines all the columns of sched-stats -t numa-migration, and the release that fixes preallocated remote memory is not confirmed; the review notes of vsphere/technology/cpu/concepts/numa hold the check."
- "Step 6.1: no source shows the line `Checkpoint_Unstun` for a disk extension; Broadcom KB 452032 and KB 432796 show it for snapshots and a hot add, read as search summaries. Check it on a disk extension in the lab, and open https://knowledge.broadcom.com/external/article/452032"
- "Step 6.1: the stun limit of a disk extension is the limit of the vMotion stun time; no vendor document gives one (Q-E2-274)"
status: draft
```

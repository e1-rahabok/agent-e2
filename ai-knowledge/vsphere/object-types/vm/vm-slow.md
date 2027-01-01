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
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the VM.

### 2. Guest OS
Do this phase in every case.

2.1 Guest OS flows (VirtualMachine).
   - If the Guest OS is Windows, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../guest-os/system/troubleshooting/ms-windows-slow.md).
   - If the Guest OS is Linux, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - Do all the steps of this flow, whatever the flow of the Guest OS finds.
   - The flow of the Guest OS can end with the instruction to open the VM flow. This flow is that VM flow and already runs, so do not start it again.
   - Keep the result of the Guest OS flow. Read it beside the results of the other steps when this flow ends, and report the two realms separately.

### 3. Performance (%)
Do this phase in every case.

3.1 VM Performance (%) (VirtualMachine).
   - Read VM Performance (%) and its colour band. See [`vsphere/object-types/vm/vm-performance`](vm-performance.md).
   - Read the band of each of its counters, and note each counter that is not green. Report the result of that technology first. Do steps 4.1 to 4.4 in every case, also when all the bands are green.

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
   - Read the version and the running status of VMware Tools. Compare the version with the version that the ESXi build supports. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section VMware Tools.
   - If VMware Tools is missing or stopped on Windows, ESXi cannot balloon the VM, and it compresses and swaps the memory of the VM sooner. Read the state of the balloon driver: step 3.5 of [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md). The result of that step says if this is a possible cause. On Linux, the balloon driver is outside VMware Tools, so the status of VMware Tools says nothing about it. Advise the admin of the Guest OS to install or start VMware Tools in every case.
   - If VMware Tools runs and is older than that version, report it as a gap to close, and not as the cause of the slowness. No source names an old version as a cause. It does not report some Guest OS counters, so a missing counter proves nothing about the Guest OS. Advise the VMware admin to update VMware Tools.
   - If VMware Tools runs at that version, there is nothing to report.

5.2 Virtual hardware version (VirtualMachine).
   - Read the virtual hardware version of the VM. Compare it with the newest version that the ESXi build supports, and with the other VMs of the cluster. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md).
   - If the version is older, report it as a gap to close, and not as the cause of the slowness. The VM lacks the newer virtual devices, and no source names that as a cause. Advise the VMware admin to plan the upgrade.
   - If other VMs of the cluster have the same version and are not slow, the version does not explain why this VM is slow.
   - If the version is the newest that the ESXi build supports, there is nothing to report.

5.3 NUMA (VirtualMachine).
   - Do this step also when CPU Ready, CPU Co-stop and VM Memory Latency are green. They do not show remote memory.
   - Compare the vCPU count with the physical threads of one NUMA node of the host, and the memory of the VM with the memory of that node. Above the threads, the VM is wide. Above the memory, a part of its memory is remote. See [`vsphere/technology/cpu/concepts/numa`](../../technology/cpu/concepts/numa.md), section VM categories, and [`sp5-framework/capacity/vm-size`](../../../sp5-framework/capacity/vm-size.md).
   - If the VM is slow now, ask the VMware admin for two samples of NHN, N%L, NRMEM and NMIG in esxtop. See [`vsphere/tools/esxtop/memory`](../../tools/esxtop/memory.md), section NUMA.
   - If the slow period is over, ask the VMware admin for the output of `sched-stats -t numa-clients` on the host. esxtop keeps no history. Read currLocal% (now) and cummLocal% (since the power-on).
   - If cummLocal% is 100%, the VM had no remote memory since the power-on, so remote memory is not the cause. If it is below 100%, a part of the memory was remote at some time. The value does not say when, so remote memory in the slow period is possible and not proven, also when currLocal% is 100% now. Ask for the esxtop samples in the next slow period.
   - If the output shows two or more lines for the VM, ESXi split the VM: it has more than one home node.
   - If NHN shows one home node and N%L stays at 100% in the slow period, NUMA is not the cause. Do not report a missing virtual NUMA layout of this VM as a problem, and do not recommend `numa.vcpu.min` for it.
   - If NHN shows more than one home node, → step 5.3.2, also when N%L is at 100%.
   - If N%L or NHN changes between the samples, or NMIG is above 0, → step 5.3.1.
   - If N%L is below 100%, and N%L, NRMEM and NHN are the same at both samples, the remote memory is steady and is a possible cause. Advise the VMware admin to size the vCPUs and the memory within one NUMA node, after the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md). A smaller VM needs a power-off. If the usage check shows that the VM needs more memory than one node has, advise the VMware admin to test two virtual NUMA nodes on a copy of the VM, and say that no document gives the gain. See [`vsphere/technology/cpu/concepts/virtual-numa`](../../technology/cpu/concepts/virtual-numa.md), section VMs with 8 or fewer vCPUs.
   - If the VM has more than one home node, or N%L is below 100%, read the three settings below. See [`vsphere/technology/cpu/configuration/numa-settings`](../../technology/cpu/configuration/numa-settings.md) and [`vsphere/technology/cpu/configuration/cpu-affinity`](../../technology/cpu/configuration/cpu-affinity.md).
   - `numa.vcpu.maxPerMachineNode`: if the value is below the cores of one node and the VM fits in one node, this setting splits the VM. It is the reason for the second home node, also when N%L is at 100%. Advise the VMware admin to remove the setting, unless the application was split on purpose for more memory bandwidth.
   - `numa.nodeAffinity`: if it has a list, the VM takes CPU and memory only from the listed nodes, which is a possible cause when those nodes are full. Advise the VMware admin to remove the list, unless it is there to keep preallocated memory on the node of the vCPUs.
   - Scheduling Affinity: if it has a list, ESXi does not rebalance the VM and does not move its memory, so remote memory stays. It is a possible cause when N%L is below 100%. Advise the VMware admin to clear the list.
   - If N%L is 0% or very low since the power-on and NMIG stays at 0, read if the VM has PCI passthrough, vGPU, Fault Tolerance or Latency Sensitivity High. If it has one, its preallocated memory on another node is a possible cause. Advise the VMware admin to set `numa.nodeAffinity` to the node of the vCPUs, with the VM powered off. See [`vsphere/technology/cpu/concepts/numa`](../../technology/cpu/concepts/numa.md), section Scheduler mechanics.

5.3.1 NUMA migration (VirtualMachine).
   - Do this step only when NUMA shows that N%L or NHN changes, or that NMIG is above 0.
   - Ask the VMware admin to run `sched-stats -t numa-migration` on the host two times, 60 seconds apart. Compare the counters of the VM. See [`vsphere/technology/cpu/concepts/numa`](../../technology/cpu/concepts/numa.md), section Migration counters.
   - If the moves stop within minutes after a power-on, a vMotion or a large change of load, they are normal. No document gives a limit for the number of moves.
   - If the moves continue through the slow period and N%L does not recover, NUMA migration is a possible cause.
   - If balanceMig or loadMig rises, the CPU load of the NUMA nodes makes the VM move. Read the load of each node: step 3.1.2 of [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). Advise the VMware admin to reduce the load of the full node, or to move a VM to another host.
   - If localityMig rises every few seconds on ESXi 7.x or 8.x, read the host setting `Numa.LocalityWeightActionAffinity`. If it is not 0, advise the VMware admin to set it to 0. See [`vsphere/technology/cpu/configuration/numa-settings`](../../technology/cpu/configuration/numa-settings.md).
   - Do not recommend CPU affinity to stop the moves. CPU affinity takes the VM out of NUMA management.

5.3.2 Virtual NUMA layout (VirtualMachine).
   - Do this step only when NUMA shows more than one home node.
   - Ask the admin of the Guest OS how many NUMA nodes it sees: `lscpu` in Linux, `coreinfo -n` in Windows.
   - Ask the VMware admin for the vCPU count, CPU Hot Add, the virtual hardware version, the NUMA Nodes in Edit Settings > VM Options > CPU Topology, and the `numa.*` lines of the Advanced Parameters.
   - Compare the count of the Guest OS with the home nodes in NHN. See [`vsphere/technology/cpu/concepts/virtual-numa`](../../technology/cpu/concepts/virtual-numa.md).
   - If the counts are the same, the virtual NUMA layout is not the cause.
   - If the Guest OS sees fewer nodes than NHN shows, the layout is a possible cause, also when N%L is at 100%. Read the five reasons below, and report each one that matches with its advice.
   - vCPU count: compare it with `numa.vcpu.min`, which is 9 when it is not set. If the vCPU count is lower, the VM gets no layout, with CPU Hot Add on or off. Advise the VMware admin to size the VM within one NUMA node. If the VM cannot be smaller, advise the VMware admin to set `numa.vcpu.min` to the vCPU count of the VM, with CPU Hot Add off.
   - CPU Hot Add: read it when the vCPU count is at or above `numa.vcpu.min`. If CPU Hot Add is on, and `numa.allowHotadd` is not TRUE or the virtual hardware is below version 20, CPU Hot Add deactivated the layout. Advise the VMware admin to turn CPU Hot Add off. If the VM must keep it, advise the VMware admin to set `numa.allowHotadd` to TRUE on virtual hardware 20 or later, and to set the NUMA Nodes by hand in CPU Topology. Give the warning with this advice: Broadcom validated the setting on Windows Server, and some Linux kernels panic when a vCPU is hot added to a new node.
   - CPU Hot Add with `numa.allowHotadd` at TRUE on virtual hardware 20 or later: read the NUMA Nodes. If they are not set by hand, the missing manual setting is a possible reason. The documents of Broadcom do not agree that the option alone is enough. Advise the VMware admin to set the NUMA Nodes by hand in CPU Topology, and give the same warning.
   - Layout set by hand: read the NUMA Nodes and the values of `numa.vcpu.maxPerVirtualNode`, `numa.vcpu.coresPerNode` and `numa.vcpu.followcorespersocket`. If the NUMA Nodes are Manual, `numa.vcpu.maxPerVirtualNode` is in the Advanced Parameters, `numa.vcpu.coresPerNode` is not 0, or `numa.vcpu.followcorespersocket` is 1, a person chose the layout, and it can give fewer nodes than NHN shows. Advise the VMware admin to remove it, or to set as many NUMA nodes as NHN shows. Do not report `numa.autosize.vcpu.maxPerVirtualNode` or `numa.autosize.cookie`, because ESXi writes them. The value 0 of `numa.vcpu.coresPerNode` and `numa.vcpu.followcorespersocket` is the default, and not a finding.
   - vMotion: ask the VMware admin to search the vCenter events of the VM for a vMotion since the last power-on, and for the NUMA node size of both hosts. If the VM moved to a host with smaller NUMA nodes, it kept the old layout. Advise the VMware admin to power the VM off and on at the host type where it will run, and to count the NUMA nodes of the Guest OS again. If the count is the old one, advise the VMware admin to set the NUMA Nodes by hand in CPU Topology. Give both parts of this advice together, because the power-off alone may not rebuild the layout. See [`vsphere/technology/cpu/concepts/virtual-numa`](../../technology/cpu/concepts/virtual-numa.md), section Topology initialization.
   - If a value is not given, name the value and where a person reads it. Do not report that reason as found or as ruled out.
   - If no reason matches, report the layout as a possible cause with an unknown reason.
   - For each of the other reasons, advise the VMware admin to make the change with the VM powered off, to power it on on the host type where it will run, and to ask for the NUMA nodes of the Guest OS again. A restart of the Guest OS is not enough.
   - If the Guest OS still sees the old count after the power-on, advise the VMware admin to set the NUMA Nodes by hand in CPU Topology, on virtual hardware 20 or later.
   - Do not promise that a power-off and power-on alone rebuilds the layout, and do not state a default for `numa.autosize.once`. The documents of Broadcom disagree on both.

5.4 Virtualization-based security (VirtualMachine).
   - Do this step only when the Guest OS is Windows. Do it also when the other steps found a cause.
   - Ask the Windows admin for the value of `Virtualization-based security` in System Information (`msinfo32.exe`): Running, Enabled but not running, or Not enabled. See [`guest-os/system/guest-os-configuration-review`](../../../guest-os/system/guest-os-configuration-review.md).
   - Read the VM setting in the vSphere Client: Edit Settings > VM Options > Virtualization Based Security.
   - If Windows shows Not enabled, VBS is not the cause.
   - If Windows shows Enabled but not running, and the VM setting is on, VBS is not the cause. Report the state to the Windows admin.
   - If Windows shows Running or Enabled but not running, and the VM setting is off, the difference is a possible cause. Advise the Windows admin to turn VBS off in Windows too, or the VMware admin to turn the VM setting on again.
   - If Windows shows Running, and the VM setting is on, VBS is a possible cause. It is not proof. Do the next three readings.
   - Read the CPU model of the ESXi host that ran the VM in the slow period. Intel before Skylake-EP, or AMD before Zen 2 (Rome), makes VBS a more probable cause.
   - Read the date when VBS was turned on. If the application was slow before that date, VBS does not explain the start of the slowness.
   - If the host has memory tiering, read `sched.mem.enableNestedTiering` of the VM. If it is TRUE, report it as a possible cause, with the NVMe read bandwidth of the VM. vSphere 9.1 does not support VBS with memory tiering, so do not recommend this setting. See [`vsphere/technology/memory/concepts/memory-tiering`](../../technology/memory/concepts/memory-tiering.md).
   - To prove the cause, advise the VMware admin to measure the slow transaction on a test copy of the VM, with VBS on and then with VBS off. Do not quote a figure for the slowdown, because Broadcom gives none.
   - Do not recommend to turn VBS off before the test proves the cost and the security team agrees.
   - To turn VBS off, the order is: the Windows admin turns off the VBS options in Windows and restarts Windows, then the VMware admin powers off the VM and clears Virtualization Based Security in vSphere.

5.5 Fault Tolerance (VirtualMachine).
   - Read the Fault Tolerance state of the VM. If Fault Tolerance is off, it is not the cause. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md), section Fault Tolerance.
   - If Fault Tolerance is on, read the host and the datastore of the Secondary VM, and do the readings below for the slow period.
   - ESXi CPU Thread Utilization of that host, against the row flow-host-cpu-busy. If it is busy, it is a possible cause: ESXi slows the Primary VM so that the Secondary VM can keep up. Advise the VMware admin to move the Secondary VM to a host with less load, or to set a CPU reservation on the Primary VM, which applies to both VMs.
   - Device latency of that datastore, against the row flow-ft-secondary-device-latency. If it is above the row, it is a possible cause. Advise the VMware admin to turn Fault Tolerance off and on, and to place the Secondary VM on another datastore.
   - Link speed and throughput of the Fault Tolerance logging network. If the link is below 10 Gbps, or the throughput is near the link speed, the logging network is a possible cause. Advise the VMware admin to move the Secondary VM to a host with a free logging network.
   - If all three values are given and none matches, the Secondary VM is not the cause.
   - If one of the three values is not given, name it and where a person reads it. Do not rule out the Secondary VM, also when the other two are good.
   - If the users complain about network response, compare the packet latency with the time before Fault Tolerance was on. An increase of a few milliseconds is the cost of Fault Tolerance.
   - Search the vCenter events of the slow period for a start of Fault Tolerance, a power-on or a failover of the VM. If there is one, the full synchronization that follows it is a possible cause.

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
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - A known bug has a documented remediation. Give it with the finding.
   - If a known bug names a log entry, → step 6.2.1.

6.2.1 Known logs (VirtualMachine).
   - Do this step only when Known bugs names a log entry.
   - Search vmware.log of the VM, in its folder on the datastore, and the vmkernel log of its host, for the log entries that the known bugs name, in the slow period.
   - Do not read the vCenter Server log.
   - Do not read the log of the Guest OS here. The Guest OS flows read it.
   - If there is a hit, give the documented remediation of the known bug with the finding.
   - If there is no hit, the known bug is not proven. Do not report it as ruled out.

6.3 Unknown: bugs, events, tasks, logs (VirtualMachine).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a reconfiguration, a power operation.
   - Search vmware.log of the VM and the vmkernel log of its host for errors and warnings in the slow period that contain the name of the VM.
   - If an entry fits no known-bug article, report the entry and its time. Do not name a bug for it.
   - Report each entry for the VMware admin to interpret. Do not recommend a remediation for it.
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
  path: config.hardware.numCPU, config.cpuHotAddEnabled, config.version, the numa.* options and the vNUMA topology of the VM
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
- guest-os/system/guest-os-configuration-review
- vsphere/technology/memory/concepts/memory-tiering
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

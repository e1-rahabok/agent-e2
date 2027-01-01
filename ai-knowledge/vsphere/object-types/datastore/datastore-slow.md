# Datastore is slow

## Symptom
- Several VMs on one datastore show high disk latency, or the VMs of one datastore are slow while the VMs of other datastores are fine. A datastore has no performance score yet ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes; no latency alert either: [`vsphere/object-types/datastore/datastore-alerts`](datastore-alerts.md)), so a complaint or a VM disk row starts this flow.
- A datastore is a storage provider: its contention is the latency its VMs see. VMs and datastores are many to many, so one VM can span datastores and one datastore serves many VMs ([`vsphere/architecture/object-relationships`](../../architecture/object-relationships.md)).
- A datastore can be slow with the array idle: a limit on the IOPS of a virtual disk throttles the VM at any array load. The IO waits in the ESXi kernel queue, so the array shows normal device latency.
- All the VMs of one host are slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Metrics["2. Metrics"]
    S21["2.1 Kernel latency (KAVG)"]
    S22["2.2 Queue latency (QAVG)"]
    S23["2.3 Device latency (DAVG)"]
    S24["2.4 Total latency (GAVG)"]
    S25["2.5 Normalized Latency"]
    S26["2.6 IOPS of the top VMs"]
    S27["2.7 Throughput of the top VMs"]
    S28["2.8 Disk latency of the VMs"]
    S29["2.9 LUN IOPS against datastore IOPS"]
    S210["2.10 Snapshot read IOPS"]
    S211["2.11 Free space"]
    S212["2.12 Technology flows and the children"]
  end
  subgraph Scope["3. Scope"]
    S31["3.1 Am I alone?"]
  end
  subgraph Config["4. Configuration"]
    S41["4.1 IOPS limit of the virtual disks"]
    S42["4.2 Queue depth of the datastore"]
    S43["4.3 Storage I/O Control"]
    S44["4.4 Drivers and firmware"]
    S45["4.5 Snapshots on the VMs"]
  end
  subgraph Events["5. Events, logs and known bugs"]
    S51["5.1 Events and tasks of known impact"]
    S52["5.2 Catch-all events and tasks"]
    S53["5.3 Log"]
    S54["5.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27 ~~~ S28 ~~~ S29 ~~~ S210 ~~~ S211 ~~~ S212 ~~~ S31 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44 ~~~ S45 ~~~ S51 ~~~ S52 ~~~ S53 ~~~ S54
  S31 -->|other datastores of the host affected| TA(["Next object: ESXi Storage slow"])
  S212 -->|kernel latency high| TA
  S212 -->|one host| TB(["Next object: ESXi host is slow"])
  S212 -->|one VM much higher| TC(["Next object: VM Storage slow"])
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  class TA,TB,TC detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Alerts

1.1 Active alerts (Datastore).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the datastore, its hosts and its VMs. See [`vsphere/object-types/datastore/datastore-alerts`](datastore-alerts.md).
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the datastore.

### 2. Metrics
Do this phase in every case.

2.1 Kernel latency (KAVG) (HostSystem).
   - Read the kernel latency in ESXi Disk (device) metrics, for each host that mounts the datastore. See [`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md).
   - If it is above the row flow-esxi-disk-kernel-latency, the IO waits in a queue inside ESXi. If it is not, a queue inside ESXi is not the cause.
   - If it is above the row on many disks and the device latency is not above its row, the queue depth or a saturated adapter is the probable cause. Read step 4.2, and do the ESXi storage flow of step 2.12.

2.2 Queue latency (QAVG) (HostSystem).
   - Read the queue latency in ESXi Datastore metrics (host view), for each host. It is a part of the kernel latency of step 2.1. No source gives a limit for it, so compare it with the kernel latency.
   - If the queue latency is most of a high kernel latency, and the device latency is not above its row on the disks of one VM, an IOPS limit is a possible cause (Broadcom KB 426790). Read the IOPS limit of these disks.

2.3 Device latency (DAVG) (HostSystem).
   - Read the device latency in ESXi Disk (device) metrics, for each host.
   - If it is above the row flow-esxi-disk-device-latency on every host, the array or the fabric is the probable cause. Advise the storage team to read the array and the fabric for the slow period. Do the ESXi storage flow of step 2.12.
   - If it is above the row on one host only, that host, its adapter or its path is the probable cause. Use step 2.12.
   - If it is not above the row on any host, the array and the fabric are not the cause.

2.4 Total latency (GAVG) (HostSystem).
   - Read the total latency in ESXi Datastore metrics (host view), for each host. The total latency is the latency that a guest sees: the kernel latency plus the device latency.
   - Compare its two parts. If the kernel latency is the larger part, use the result of step 2.1. If the device latency is the larger part, use the result of step 2.3.

2.5 Normalized Latency (Datastore).
   - Read the normalized latency in Datastore Storage I/O Control metrics. It needs Storage I/O Control on and statistics level 3. See [`vsphere/technology/storage/metrics/datastore/storage-io-control`](../../technology/storage/metrics/datastore/storage-io-control.md).
   - If the counters show 0, this proves nothing about the latency. Read whether Storage I/O Control is on, and the statistics level. If the control is off or the level is below 3, the counters have no data. Use the latency of step 2.3.
   - Compare the normalized latency with the latency that the VMs observe. If the VMs observe a much higher latency, the time is spent above the device, in the hosts. If both are high, the time is spent in the device.

2.6 IOPS of the top VMs (VirtualMachine).
   - Read VM Disk IOPS. List the VMs with the highest IOPS on the datastore in the slow period.
   - If one VM is far above the others, it is a possible villain. Use step 2.12. If no VM is, a single VM is not the cause.
   - See [`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Disk.

2.7 Throughput of the top VMs (VirtualMachine).
   - Read VM Disk (device level). List the VMs with the highest throughput on the datastore in the slow period.
   - If one VM is far above the others, it is a possible villain, also when its IOPS is low. Use step 2.12.

2.8 Disk latency of the VMs (VirtualMachine).
   - Read VM Disk Latency of the VMs on the datastore. The limit is the row `VirtualMachine/Disk Latency`.
   - List the VMs whose disk row of VM Performance (%) is yellow or worse. See [`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md).
   - If most VMs of the datastore are on the list, the datastore is what they share. If one VM is on the list, use step 2.12.

2.9 LUN IOPS against datastore IOPS (Datastore).
   - Read the LUN IOPS and the datastore IOPS in ESXi Datastore metrics (host view). Divide the LUN IOPS by the datastore IOPS.
   - If the result is above 1, the LUN gets IO from outside the datastore, such as replication, array snapshots or other hosts. Advise the storage team to name the source of this IO and its schedule.
   - If the result is 1, no IO comes from outside the datastore.

2.10 Snapshot read IOPS (Datastore).
   - Read the datastore read IOPS and the virtual disk read IOPS in Datastore Virtual Disk. See [`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md).
   - If the datastore read IOPS is above the virtual disk read IOPS, the VMs have snapshots, and the extra reads are a possible cause. Use step 4.5.
   - If the two are equal, snapshot reads are not the cause.
   - Do not use this comparison for vSAN ESA. Its snapshots do not add these reads.

2.11 Free space (Datastore).
   - Read the free space in Datastore Virtual Disk. See [`vsphere/technology/storage/datastore-space-headroom`](../../technology/storage/datastore-space-headroom.md).
   - If the free space is near 0, report it first: a VM whose thin disk or snapshot must grow cannot write. Advise the VMware admin to free space or to expand the datastore.
   - If there is free space, do not report a high used space as the cause of slowness. On SSD storage, a full datastore is not slower.

2.12 Technology flows (Datastore).
   - If the kernel latency or the device latency is above its row, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md).
   - If only one host is slow, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - Before you open the flow of one VM, read the host and the resource pool of each slow VM. If most of them have the same one, open the flow of that object first.
   - If one VM is much higher than the others in steps 2.6 to 2.8, open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../technology/storage/troubleshooting/vm-storage-slow.md). If its IOPS is far above the others, advise the VMware admin to set an IOPS limit on it by policy.

### 3. Scope
Do this phase in every case. Read the results of section 2 first. Am I alone? chooses only the hand-off to the host. Do not reopen the flow that opened this one; return to it with the result.

3.1 Am I alone? (Datastore).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - Read each latency of steps 2.1 to 2.4 that is high here, on the other datastores of each host that mounts this one, same period. The limits are the rows flow-esxi-disk-kernel-latency and flow-esxi-disk-device-latency.
   - A group, most datastores, or an outlier: several datastores of one host show the same latency: → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md).
   - Several datastores of one array slow on several hosts: the array or the fabric is the cause. Open the flow Cluster Storage slow, [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../../technology/storage/troubleshooting/cluster-storage-slow.md). The chart of the parents ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md)) draws no line from a datastore to a cluster, so this flow has no arrow to it.
   - Own cause: go on with the steps below.

### 4. Configuration
Do this phase in every case.

4.1 IOPS limit (VirtualMachine, Datastore).
   - Read the IOPS limit of each virtual disk of the slow VMs. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../../technology/storage/metrics/virtual-motherboard/iops.md), section IOPS limit. The limit is a setting of the virtual disk, and the VM has none.
   - If no disk has a limit, an IOPS limit is not the cause.
   - If a disk has a limit, compare it with the IOPS of the disk in the slow period. Count an IO above 32 KB as several IOs, because ESXi does.
   - If the IOPS stays flat at the limit, the limit is the probable cause. Advise the VMware admin to raise it, or to move the VM to a class that carries more IOPS. In esxtop, this wait shows as high QAVG with normal DAVG (Broadcom KB 426790).

4.2 Queue depth (Datastore, HostSystem).
   - Read the queue depth of the datastore on each host. See [`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md).
   - Compare the queue depth with the expected value and between the hosts. If it is equal on every host, only a difference between the hosts is ruled out. An equal queue depth, also one with the expected value, can still be too small for the load. If the kernel latency is above its row and the active and queued commands are not given, do not say that the queue depth is not the cause. Say that it is open, and ask for the esxtop values.
   - If it is different on one host, it is a possible cause for the VMs of that host. Advise the VMware admin to set the host like its peers.
   - If Storage I/O Control is on before VCF 9.0, a queue depth that drops over time is throttling. Do not report it as a changed setting.
   - If the kernel latency of step 2.1 is above its row, read the active commands, the queued commands and the queue depth of the device in esxtop, in the slow period. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../../technology/storage/concepts/esxi-storage-io-path.md), section esxtop figures for a device.
   - If commands are queued at the device and the active commands stay below the queue depth, another limit holds them: an IOPS limit on a virtual disk (step 4.1), or the limit for a device that several virtual disks share (DSNRO).
   - If commands are queued and the active commands reach the queue depth, the queue of the device is full. The queue depth is too small for the load, and is a possible cause. Advise the VMware admin to move load to another datastore. Advise a larger queue depth only when the storage vendor supports it, with the same value on every host.
   - Then add the active commands of all the devices behind one adapter, and compare the sum with the queue depth of the adapter. If the sum reaches it, the adapter is saturated and is a possible cause. Advise the VMware admin to spread the load over more adapters.
   - If the kernel latency is above its row and these values are not given, neither the queue depth nor the adapter is ruled out. Name both as open, and ask for the esxtop values.

4.3 Storage I/O Control (Datastore).
   - Read the Storage I/O Control setting. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - From VCF 9.0, Storage I/O Control obeys only IOPS limits. Use the result of step 4.1.
   - Before VCF 9.0, read Storage I/O Control Activity ([`vsphere/technology/storage/metrics/datastore/storage-io-control`](../../technology/storage/metrics/datastore/storage-io-control.md)). If it is above 0 in the slow period, Storage I/O Control throttled the IO because the datastore latency was high. Report the latency as the cause, and the throttling as its result.

4.4 Storage drivers and firmware (HostSystem).
   - Read the versions of the ESXi storage drivers and firmware on the hosts that mount the datastore. Compare them with the compatibility guide.
   - If a version is not in the guide, report it as a gap to close, and advise the VMware admin to install the version that the guide lists. If the slow hosts have a version that the other hosts do not have, the version is a possible cause.

4.5 Snapshots (VirtualMachine).
   - List the snapshots of the VMs on the datastore, with their age. See [`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md).
   - If the datastore read IOPS is above the virtual disk read IOPS in step 2.10, advise the VMware admin to remove the snapshots of the VMs.
   - If there is no snapshot, snapshots are not the cause.

### 5. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps.

5.1 Events and tasks of known impact (Datastore).
   - Search the events and tasks of the datastore for path changes, lost connectivity, snapshot tasks and replication tasks.
   - Compare the time of each event or task with the slow period. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If one is at the start of the slow period, it is a possible cause. Report it with its time and its documented remediation.

5.2 Catch-all events and tasks (Datastore).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a change of the datastore or the storage policy, a LUN that was added or removed.
   - If there is a change, report it and its time, for the VMware admin to interpret. Do not recommend a remediation for it.
   - If there is none, report that no change was found.

5.3 Log (Datastore).
   - A datastore has no log of its own. Search the vmkernel log of the hosts that mount the datastore for storage path, latency and SCSI lines in the slow period.
   - If there is an entry, report it and its time. If there is none, the log does not rule out a cause.

5.4 Known bug (Datastore).
   - Search the Broadcom knowledge base for known bugs of the storage driver, the firmware and the ESXi build. Add the words of the complaint.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If no step found a cause, say that the cause is outside the datastore: the array or the fabric.

## Metadata
```yaml
id: vsphere/object-types/datastore/datastore-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- storage
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- Datastore
steps:
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the datastore, its hosts and its VMs in the window
  object: Datastore
- step: '2.1'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-kernel-latency
- step: '2.2'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Datastore metrics (host view)
  test: {compare: the kernel latency of step 2.1 and the device latency of step 2.3}
- step: '2.3'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-device-latency
- step: '2.4'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Datastore metrics (host view)
  test: {compare: the kernel and the device latency of steps 2.1 and 2.3}
- step: '2.5'
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Storage I/O Control metrics
  test: {compare: the latency the VMs observe}
- step: '2.6'
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk IOPS
  test: {compare: the other VMs on the datastore}
- step: '2.7'
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk (device level)
  test: {compare: the other VMs on the datastore}
- step: '2.8'
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk Latency
  test: VirtualMachine/Disk Latency
- step: '2.9'
  phase: problem
  kind: metric
  object: Datastore
  metric: ESXi Datastore metrics (host view)
  test: {compare: '1'}
- step: '2.10'
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test: {compare: the virtual disk read IOPS}
- step: '2.11'
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test: {compare: the headroom of the datastore}
- step: '2.12'
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
  relationship: ds-esxi
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: ds-esxi}
  - {flow: vsphere/technology/storage/troubleshooting/vm-storage-slow, relationship: ds-vm}
- step: '3.1'
  phase: cause
  kind: siblings
  object: Datastore
  counters: [the kernel latency of step 2.1, the device latency of step 2.3]
  siblings: [the other datastores of each host that mounts this one]
  handoffs:
  - {flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow, relationship: ds-esxi}
- step: '4.1'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: Edit Settings, Hard disk, Limit IOPs
  expected: Unlimited
- step: '4.2'
  phase: cause
  kind: setting
  object: Datastore
  path: Queue depth per datastore on each host
  compare: the other hosts that mount the datastore
- step: '4.3'
  phase: cause
  kind: setting
  object: Datastore
  path: Storage I/O Control state and threshold
  compare: the version of the platform
- step: '4.4'
  phase: cause
  kind: setting
  object: HostSystem
  path: Storage driver and firmware versions of each host
  compare: the compatibility guide and the other hosts
- step: '4.5'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: Snapshots of the VMs on the datastore
  expected: None older than the backup window
- step: '5.1'
  phase: cause
  kind: event
  object: Datastore
  window: the slow window
  search: path changes, lost connectivity, snapshot and replication tasks
- step: '5.2'
  phase: closing
  kind: event
  object: Datastore
  window: the slow window
  search: a change after a vCenter or ESXi update, a datastore or storage policy change, a LUN added or removed
- step: '5.3'
  phase: closing
  kind: log
  file: the vmkernel log of the hosts that mount the datastore
  object: Datastore
  keywords: storage path, latency and SCSI lines, in the window
  unlikely: true
- step: '5.4'
  phase: closing
  kind: known-bug
  terms: storage driver, firmware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/technology/storage/metrics/virtual-motherboard/iops
- vsphere/object-types/vm/vm-performance
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/architecture/object-relationships
- vsphere/architecture/provider-consumer
- vsphere/architecture/resource-controls
- vsphere/object-types/datastore/datastore-alerts
- vsphere/object-types/esxi/esxi-slow
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/storage/troubleshooting/cluster-storage-slow
- vsphere/technology/storage/metrics/host/datastore
- sp5-framework/performance/performance-level-1
- vsphere/technology/storage/metrics/datastore/storage-io-control
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/storage/datastore-space-headroom
- sp5-framework/performance/noisy-neighbour
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
- vsphere/object-types/datastore/datastore-performance-health-check
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: the diagram of the author names Storage I/O Control and ESXi Drivers and Firmware as loose boxes with no arrows. Steps 3.5 and 3.6 place them; no vendor page was used for where they sit in the order.'
status: draft
```

# Datastore is slow

## Symptom
- Several VMs on one datastore show high disk latency, or the VMs of one datastore are slow while the VMs of other datastores are fine. A datastore has no performance score yet ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes; no latency alert either: [`vsphere/object-types/datastore/datastore-alerts`](datastore-alerts.md)), so a complaint or a VM disk row starts this flow.
- A datastore is a storage provider: its contention is the latency its VMs see. VMs and datastores are many to many, so one VM can span datastores and one datastore serves many VMs ([`vsphere/architecture/object-relationships`](../../architecture/object-relationships.md)).
- A datastore can be slow with the array idle: a limit on the IOPS of a virtual disk throttles the VM at any array load. The IO waits in the ESXi kernel queue, so the array shows normal device latency.
- All the VMs of one host are slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).

## Flow
```mermaid
flowchart TD
  S1[1. Active alerts]
  subgraph Problem
    S2["2. Kernel latency (KAVG)"]
    S3["3. Queue latency (QAVG)"]
    S4["4. Device latency (DAVG)"]
    S5["5. Total latency (GAVG)"]
    S6[6. Normalized Latency]
    S7[7. IOPS of the top VMs]
    S8[8. Throughput of the top VMs]
    S9[9. Disk latency of the VMs]
    S10[10. LUN IOPS against datastore IOPS]
    S11[11. Snapshot read IOPS]
    S12[12. Free space]
  end
  S1 --> S2
  S1 --> S3
  S1 --> S4
  S1 --> S5
  S1 --> S6
  S1 --> S7
  S1 --> S8
  S1 --> S9
  S1 --> S10
  S1 --> S11
  S1 --> S12
  S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 & S10 & S11 & S12 --> S13[13. Technology flows and the children]
  S13 --> H1[ESXi Storage slow]
  S13 --> H2[ESXi host is slow]
  S13 --> H3[VM Storage slow]
  S13 --> S14[14. IOPS limit of the virtual disks]
  S14 --> S15[15. Queue depth of the datastore]
  S15 --> S16[16. Storage I/O Control]
  S16 --> S17[17. Drivers and firmware]
  S17 --> S18[18. Snapshots on the VMs]
  S18 --> S19[19. Events and tasks of known impact]
  S19 --> S20[20. Catch-all events and tasks]
  S20 --> S21[21. Log]
  S21 --> S22[22. Known bug]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
```

## Checks, in order
Step 1 comes first. Do steps 2 to 12 in any order, because no step depends on another. Read all their results before you start step 13. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`.

1. Active alerts (Datastore).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the datastore, its hosts and its VMs. See [`vsphere/object-types/datastore/datastore-alerts`](datastore-alerts.md).
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
   - Go to → step 2, → step 3, → step 4, → step 5, → step 6, → step 7, → step 8, → step 9, → step 10, → step 11 and → step 12.
2. Kernel latency (KAVG) (HostSystem).
   - Read the kernel latency in ESXi Disk (device) metrics, for each host that mounts the datastore. Reason: the counters of a host show only the view of that host. See [`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md).
   - If the kernel latency is high, the IO queues inside ESXi.
   - After steps 2 to 12, go to → step 13.
3. Queue latency (QAVG) (HostSystem).
   - Read the queue latency in ESXi Datastore metrics (host view), for each host. The queue latency is part of the kernel latency and of the total latency.
   - If the queue latency is high and the device latency is normal on the disks of one VM, suspect an IOPS limit (Broadcom KB 426790).
   - After steps 2 to 12, go to → step 13.
4. Device latency (DAVG) (HostSystem).
   - Read the device latency in ESXi Disk (device) metrics, for each host.
   - If the device latency is high, the cause is the array or the fabric.
   - After steps 2 to 12, go to → step 13.
5. Total latency (GAVG) (HostSystem).
   - Read the total latency in ESXi Datastore metrics (host view), for each host. The total latency is the latency that a guest sees: the kernel latency plus the device latency.
   - After steps 2 to 12, go to → step 13.
6. Normalized Latency (Datastore).
   - Read the normalized latency in Datastore Storage I/O Control metrics. It needs Storage I/O Control on and statistics level 3. See [`vsphere/technology/storage/metrics/datastore/storage-io-control`](../../technology/storage/metrics/datastore/storage-io-control.md).
   - Compare the normalized latency with the latency that the VMs observe. Reason: the normalized latency contains only the device latency over all hosts, so the comparison separates the device from the layers above it.
   - After steps 2 to 12, go to → step 13.
7. IOPS of the top VMs (VirtualMachine).
   - Read VM Disk IOPS. Find the VMs with the highest IOPS on the datastore in the slow period.
   - Reason: a few VMs can saturate shared storage, and there is no IOPS limit by default. See [`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Disk.
   - After steps 2 to 12, go to → step 13.
8. Throughput of the top VMs (VirtualMachine).
   - Read VM Disk (device level). Find the VMs with the highest throughput on the datastore in the slow period.
   - After steps 2 to 12, go to → step 13.
9. Disk latency of the VMs (VirtualMachine).
   - Read VM Disk Latency of the VMs on the datastore. The limit is the row `VirtualMachine/Disk Latency`.
   - Find the VMs whose disk row of VM Performance (%) is yellow or worse. See [`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md).
   - After steps 2 to 12, go to → step 13.
10. LUN IOPS against datastore IOPS (Datastore).
   - Read the LUN IOPS and the datastore IOPS in ESXi Datastore metrics (host view). Divide the LUN IOPS by the datastore IOPS.
   - If the result is above 1, the LUN gets IO from outside the datastore. Examples: replication, array snapshots, other consumers.
   - After steps 2 to 12, go to → step 13.
11. Snapshot read IOPS (Datastore).
   - Read the datastore read IOPS and the virtual disk read IOPS in Datastore Virtual Disk. See [`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md).
   - If the datastore read IOPS is above the virtual disk read IOPS, the VMs have snapshots.
   - After steps 2 to 12, go to → step 13.
12. Free space (Datastore).
   - Read the free space in Datastore Virtual Disk. See [`vsphere/technology/storage/datastore-space-headroom`](../../technology/storage/datastore-space-headroom.md).
   - If the free space is near 0, treat it as an outage in progress. Reason: a full datastore stops its VMs.
   - After steps 2 to 12, go to → step 13.
13. Technology flows (Datastore).
   - If the kernel latency is high, or both the kernel latency and the device latency are high, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md).
   - If only one host is slow, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md). Reason: the host, its adapter or its path is the cause.
   - Before you open the flow of one VM, find what the slow VMs share.
   - If one VM is much higher than the others in steps 7 to 9, open the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../technology/storage/troubleshooting/vm-storage-slow.md).
   - Go to → step 14.
14. IOPS limit (VirtualMachine, Datastore).
   - Read the IOPS limit of each virtual disk of the slow VMs. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../../technology/storage/metrics/virtual-motherboard/iops.md), section IOPS limit. The limit is a setting of the virtual disk. A VM has no such setting, and snapshots and swap files cannot have a limit.
   - If the limit is too low, it raises the VM latency. Reason: the IO above the limit waits in the ESXi kernel queue.
   - In esxtop, this wait shows as high QAVG, inside KAVG and GAVG, with normal DAVG (Broadcom KB 426790).
   - mClock, the IO scheduler of ESXi, counts an IO above 32 KB as several IOs. Example: a 100 IOPS limit with 320 KB IOs permits about 10 IOs per second.
   - Go to → step 15.
15. Queue depth (Datastore, HostSystem).
   - Read the queue depth of the datastore on each host. See [`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md).
   - Make sure that the queue depth is as expected and is equal on every host.
   - Go to → step 16.
16. Storage I/O Control (Datastore).
   - Read the Storage I/O Control setting. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - From VCF 9.0, Storage I/O Control is deprecated and obeys only IOPS limits.
   - Before VCF 9.0, Storage I/O Control throttled the IO when the datastore latency was above a threshold. Its Maximum Queue Depth then changed over time.
   - Go to → step 17.
17. Storage drivers and firmware (HostSystem).
   - Read the versions of the ESXi storage drivers and firmware on the hosts that mount the datastore. Compare them with the compatibility guide.
   - Go to → step 18.
18. Snapshots (VirtualMachine).
   - Find the snapshots of the VMs on the datastore. The read IOPS of step 11 shows if there are snapshots. See [`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md).
   - Go to → step 19.
19. Events and tasks of known impact (Datastore).
   - Search the events and tasks of the datastore for path changes, lost connectivity, snapshot tasks and replication tasks.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance.
   - Go to → step 20.
20. Catch-all events and tasks (Datastore).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a change of the datastore or the storage policy, a LUN that was added or removed.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.
   - Go to → step 21.
21. Log (Datastore).
   - A datastore has no log of its own. Search the vmkernel log of the hosts that mount the datastore for storage path, latency and SCSI lines in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 22.
22. Known bug (Datastore).
   - Search the Broadcom knowledge base for known bugs of the storage driver, the firmware and the ESXi build. Add the words of the complaint.
   - If no step found a cause, say that the cause is outside the datastore: the array or the fabric.

## Order rationale
- The active alerts come first: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
- The latency layers, the load and the free space are the problem steps: kernel, queue, device and total latency say where the wait is; the load says who drives it. Each reads one metric and the steps are independent.
- After the problem steps, the technology flows and the look for what the slow VMs share, before the hand-off to a child.
- Throttles come first among the settings: a villain VM explains latency on every host at once; a throttle explains one VM or one disk with an idle array. Queue depth, Storage I/O Control, drivers and snapshots follow.
- Catch-all events, the log and the knowledge base come last, the same for every object.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| One host slow, others fine | The host, its adapter or path | The ESXi host flow. |
| Kernel latency high, device latency low, on many disks | Queuing inside ESXi: queue depth or a saturated adapter | The ESXi storage latency flow. |
| Device latency high on every host | The array or the fabric | The array owner; the ESXi storage latency flow. |
| One VM with IOPS far above the others | A villain VM | The VM disk latency flow; set an IOPS limit by policy. |
| High QAVG inside KAVG and GAVG, normal DAVG, on the disks of one VM | IOPS limit on those virtual disks | Raise the limit or move the VM to a class that carries more IOPS. |
| LUN IOPS above datastore IOPS | IO on the LUN from outside the datastore | The storage team: replication, array snapshots, other hosts. |
| Datastore read IOPS above virtual disk read IOPS | Snapshots on the VMs | Remove the snapshots. |

## Misconceptions
- "Datastore latency is low on my host, so the datastore is not slow" → the host counters show this host's view only; read each host that mounts the datastore.
- "A datastore latency alert is easy to build from the latency of its VMs" → VMs and datastores are many to many; a VM condition cannot stand for a datastore.
- "A full datastore is slow" → a full datastore stops its VMs; slow is another problem.
- "The array is idle, so the VM is not throttled" → an IOPS limit on a virtual disk throttles the VM at any array load.

## Metadata
```yaml
id: vsphere/object-types/datastore/datastore-slow
retriever_guide: troubleshooting
up_front: 'Datastore latency is low on my host, so the datastore is not slow'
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
- step: 1
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the datastore, its hosts and its VMs in the window
  object: Datastore
  then: {kernel: 2, queue: 3, device: 4, total: 5, normalized: 6, iops: 7, throughput: 8, vm-latency: 9, lun-iops: 10, snapshot-reads: 11, free-space: 12}
- step: 2
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-kernel-latency
  then: {done: 13}
- step: 3
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Datastore metrics (host view)
  test: {compare: the kernel latency of step 2 and the device latency of step 4}
  then: {done: 13}
- step: 4
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-device-latency
  then: {done: 13}
- step: 5
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Datastore metrics (host view)
  test: {compare: the kernel and the device latency of steps 2 and 4}
  then: {done: 13}
- step: 6
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Storage I/O Control metrics
  test: {compare: the latency the VMs observe}
  then: {done: 13}
- step: 7
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk IOPS
  test: {compare: the other VMs on the datastore}
  then: {done: 13}
- step: 8
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk (device level)
  test: {compare: the other VMs on the datastore}
  then: {done: 13}
- step: 9
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk Latency
  test: VirtualMachine/Disk Latency
  then: {done: 13}
- step: 10
  phase: problem
  kind: metric
  object: Datastore
  metric: ESXi Datastore metrics (host view)
  test: {compare: '1'}
  then: {done: 13}
- step: 11
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test: {compare: the virtual disk read IOPS}
  then: {done: 13}
- step: 12
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test: {compare: the headroom of the datastore}
  then: {done: 13}
- step: 13
  phase: cause
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
  relationship: ds-esxi
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: ds-esxi}
  - {flow: vsphere/technology/storage/troubleshooting/vm-storage-slow, relationship: ds-vm}
  then: {otherwise: 14}
- step: 14
  phase: cause
  kind: setting
  object: VirtualMachine
  path: Edit Settings, Hard disk, Limit IOPs
  expected: Unlimited
  then: {otherwise: 15}
- step: 15
  phase: cause
  kind: setting
  object: Datastore
  path: Queue depth per datastore on each host
  compare: the other hosts that mount the datastore
  then: {otherwise: 16}
- step: 16
  phase: cause
  kind: setting
  object: Datastore
  path: Storage I/O Control state and threshold
  compare: the version of the platform
  then: {otherwise: 17}
- step: 17
  phase: cause
  kind: setting
  object: HostSystem
  path: Storage driver and firmware versions of each host
  compare: the compatibility guide and the other hosts
  then: {otherwise: 18}
- step: 18
  phase: cause
  kind: setting
  object: VirtualMachine
  path: Snapshots of the VMs on the datastore
  expected: None older than the backup window
  then: {otherwise: 19}
- step: 19
  phase: cause
  kind: event
  object: Datastore
  window: the slow window
  search: path changes, lost connectivity, snapshot and replication tasks
  then: {otherwise: 20}
- step: 20
  phase: closing
  kind: event
  object: Datastore
  window: the slow window
  search: a change after a vCenter or ESXi update, a datastore or storage policy change, a LUN added or removed
  then: {otherwise: 21}
- step: 21
  phase: closing
  kind: log
  file: the vmkernel log of the hosts that mount the datastore
  object: Datastore
  keywords: storage path, latency and SCSI lines, in the window
  unlikely: true
  then: {otherwise: 22}
- step: 22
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
- vsphere/technology/storage/metrics/host/datastore
- sp5-framework/performance/performance-level-1
- vsphere/technology/storage/metrics/datastore/storage-io-control
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/storage/datastore-space-headroom
- sp5-framework/performance/noisy-neighbour
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: the diagram of the author names Storage I/O Control and ESXi Drivers and Firmware as loose boxes with no arrows. Steps 16 and 17 place them; no vendor page was used for where they sit in the order.'
status: draft
```

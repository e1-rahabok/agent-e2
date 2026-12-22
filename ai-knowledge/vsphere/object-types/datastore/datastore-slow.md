# Datastore is slow

## Symptom
- Several VMs on one datastore show high disk latency, or the VMs of one datastore are slow while the VMs of other datastores are fine. A datastore has no performance score yet ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes; no latency alert either: [`vsphere/object-types/datastore/datastore-alerts`](datastore-alerts.md)), so a complaint or a VM disk row starts this flow.
- A datastore is a storage provider: its contention is the latency its VMs see. VMs and datastores are many to many, so one VM can span datastores and one datastore serves many VMs ([`vsphere/architecture/object-relationships`](../../architecture/object-relationships.md)).
- A datastore can be slow with the array idle: a limit on the IOPS of a virtual disk throttles the VM at any array load. The IO waits in the ESXi kernel queue, so the array shows normal device latency.
- All the VMs of one host are slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. Kernel latency (KAVG)]
    S2[2. Queue latency (QAVG)]
    S3[3. Device latency (DAVG)]
    S4[4. Total latency (GAVG)]
    S5[5. Normalized Latency]
    S6[6. IOPS of the top VMs]
    S7[7. Throughput of the top VMs]
    S8[8. Disk latency of the VMs]
    S9[9. LUN IOPS against datastore IOPS]
    S10[10. Snapshot read IOPS]
    S11[11. Free space]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 & S10 & S11 --> S12[12. Active alerts]
  S12 --> S13[13. Technology flows and the children]
  S13 -.-> H1[Storage latency flow]
  S13 -.-> H2[ESXi host flow]
  S13 -.-> H3[VM disk latency flow]
  S13 --> S14[14. IOPS limit of the virtual disks]
  S14 --> S15[15. Queue depth of the datastore]
  S15 --> S16[16. Storage I/O Control]
  S16 --> S17[17. Drivers and firmware]
  S17 --> S18[18. Snapshots on the VMs]
  S18 --> S19[19. Events and tasks of known impact]
  S19 --> S20[20. Catch-all events and tasks]
  S20 --> S21[21. Log]
  S21 --> S22[22. Known bug]
  S22 --> END[Stop: the cause is outside the datastore, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/host-storage-latency.md" "ESXi storage latency is high" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-performance-checks.md" "VM disk latency is high" _blank
```

## Checks, in order
Steps 1 to 11 are independent: read them in any order, then read every result before step 12. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. Kernel latency (KAVG) (HostSystem). Read ESXi Disk (device) metrics. The kernel latency per host that mounts the datastore: the host counters show only that host's view ([`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md)). High kernel latency is queuing inside ESXi. → step 12.
2. Queue latency (QAVG) (HostSystem). Read ESXi Datastore metrics (host view). The queue latency per host, inside the kernel and total latency. High queue latency with normal device latency on the disks of one VM points to an IOPS limit (Broadcom KB 426790). → step 12.
3. Device latency (DAVG) (HostSystem). Read ESXi Disk (device) metrics. The device latency per host. High device latency is the array or the fabric. → step 12.
4. Total latency (GAVG) (HostSystem). Read ESXi Datastore metrics (host view). The total latency a guest sees, per host: the kernel and the device latency added. → step 12.
5. Normalized Latency (Datastore). Read Datastore Storage I/O Control metrics. With Storage I/O Control on and statistics level 3: the device-only latency over all hosts, against the latency the VMs observe. It separates the device from the layers above it ([`vsphere/technology/storage/metrics/datastore/storage-io-control`](../../technology/storage/metrics/datastore/storage-io-control.md)). → step 12.
6. IOPS of the top VMs (VirtualMachine). Read VM Disk IOPS. The VMs with the highest IOPS on the datastore in the window. A few VMs can saturate shared storage, and no IOPS limit exists by default ([`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Disk). → step 12.
7. Throughput of the top VMs (VirtualMachine). Read VM Disk (device level). The VMs with the highest throughput on the datastore in the window. → step 12.
8. Disk latency of the VMs (VirtualMachine). Read VM Disk Latency. The disk latency of the VMs on the datastore, Row `VirtualMachine/Disk Latency`: the VMs whose disk row of VM Performance (%) is yellow or worse ([`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md)). → step 12.
9. LUN IOPS against datastore IOPS (Datastore). Read ESXi Datastore metrics (host view). LUN IOPS divided by datastore IOPS: above 1 means IO on the same LUN from outside the datastore, such as replication, array snapshots or other consumers. → step 12.
10. Snapshot read IOPS (Datastore). Read Datastore Virtual Disk. The datastore read IOPS against the virtual disk read IOPS ([`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md)). Datastore read IOPS above the virtual disk read IOPS means snapshots. → step 12.
11. Free space (Datastore). Read Datastore Virtual Disk. Free space near 0 is an outage in progress: a full datastore stops its VMs ([`vsphere/technology/storage/datastore-space-headroom`](../../technology/storage/datastore-space-headroom.md)). → step 12.
12. Active alerts (Datastore). The vCenter alarms and the VCF Operations alerts on the datastore, its hosts and its VMs in the window ([`vsphere/object-types/datastore/datastore-alerts`](datastore-alerts.md)). The platform has already drawn a conclusion; read it before the settings. → step 13.
13. Technology flows (Datastore). Kernel latency, or both kernel and device latency high → [`vsphere/technology/storage/troubleshooting/host-storage-latency`](../../technology/storage/troubleshooting/host-storage-latency.md). One host only → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), because the host, its adapter or its path is the cause. Before the hand-off to a child, look for what the slow VMs share. One VM stands out in steps 6 to 8 → [`vsphere/technology/storage/troubleshooting/vm-storage-performance-checks`](../../technology/storage/troubleshooting/vm-storage-performance-checks.md). → step 14.
14. IOPS limit (VirtualMachine, Datastore). The IOPS limit of each virtual disk of the slow VMs. The limit is set per virtual disk, not per VM, and not possible for snapshots or swap files. IO above the limit waits in the ESXi kernel queue: esxtop shows high QAVG, inside KAVG and GAVG, with normal DAVG (Broadcom KB 426790). mClock, the ESXi IO scheduler, counts an IO above 32 KB as several: a 100 IOPS limit with 320 KB IOs caps at about 10 IOs per second. A limit set too low raises VM latency ([`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../../technology/storage/metrics/virtual-motherboard/iops.md), section IOPS limit). → step 15.
15. Queue depth (Datastore, HostSystem). The queue depth per datastore, listed per host: the settings must be as expected and equal on every host ([`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md)). → step 16.
16. Storage I/O Control (Datastore). It is deprecated from VCF 9.0 and honours only IOPS limits; before, it throttled when datastore latency passed a threshold, and its Maximum Queue Depth changed over time ([`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md)). → step 17.
17. Storage drivers and firmware (HostSystem). The ESXi storage drivers and firmware of the hosts that mount the datastore against the compatibility guide. → step 18.
18. Snapshots (VirtualMachine). The snapshots of the VMs on the datastore, found by the read IOPS of step 10 ([`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md)). → step 19.
19. Events and tasks of known impact (Datastore). Path changes, lost connectivity, and snapshot and replication tasks on the datastore. Each has a documented impact; read it against the time of the slowness. → step 20.
20. Catch-all events and tasks (Datastore). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a datastore or storage policy change, a LUN added or removed. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 21.
21. Log (Datastore). Search the vmkernel log of the hosts that mount the datastore for storage path, latency and SCSI lines in the window. A datastore has no log of its own. The chance of a hit is low because slowness rarely leaves a log line. → step 22.
22. Known bug (Datastore). Search Broadcom knowledge base articles for known bugs of the storage driver, the firmware and the ESXi build, with the symptom words. Nothing found in any step → the cause is outside the datastore: the array or the fabric. Say so.

## Order rationale
- The latency layers, the load and the free space are the problem steps: kernel, queue, device and total latency say where the wait is; the load says who drives it. Each reads one metric and the steps are independent.
- Alerts first among the causes, then the technology flows and the look for what the slow VMs share, before the hand-off to a child.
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
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-kernel-latency
  then: {done: 12}
- step: 2
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Datastore metrics (host view)
  test: {compare: the kernel latency of step 1 and the device latency of step 3}
  then: {done: 12}
- step: 3
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-device-latency
  then: {done: 12}
- step: 4
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Datastore metrics (host view)
  test: {compare: the kernel and the device latency of steps 1 and 3}
  then: {done: 12}
- step: 5
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Storage I/O Control metrics
  test: {compare: the latency the VMs observe}
  then: {done: 12}
- step: 6
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk IOPS
  test: {compare: the other VMs on the datastore}
  then: {done: 12}
- step: 7
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk (device level)
  test: {compare: the other VMs on the datastore}
  then: {done: 12}
- step: 8
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk Latency
  test: VirtualMachine/Disk Latency
  then: {done: 12}
- step: 9
  phase: problem
  kind: metric
  object: Datastore
  metric: ESXi Datastore metrics (host view)
  test: {compare: '1'}
  then: {done: 12}
- step: 10
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test: {compare: the virtual disk read IOPS}
  then: {done: 12}
- step: 11
  phase: problem
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test: {compare: the headroom of the datastore}
  then: {done: 12}
- step: 12
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the datastore, its hosts and its VMs in the window
  object: Datastore
  then: {otherwise: 13}
- step: 13
  phase: cause
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/host-storage-latency
  relationship: ds-esxi
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: ds-esxi}
  - {flow: vsphere/technology/storage/troubleshooting/vm-storage-performance-checks, relationship: ds-vm}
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
- vsphere/technology/storage/troubleshooting/host-storage-latency
- vsphere/architecture/object-relationships
- vsphere/architecture/provider-consumer
- vsphere/architecture/resource-controls
- vsphere/object-types/datastore/datastore-alerts
- vsphere/object-types/esxi/esxi-slow
- vsphere/technology/storage/troubleshooting/vm-storage-performance-checks
- vsphere/technology/storage/metrics/host/datastore
- sp5-framework/performance/performance-level-1
- vsphere/technology/storage/metrics/datastore/storage-io-control
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/storage/datastore-space-headroom
- sp5-framework/performance/noisy-neighbour
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: the diagram of the author names Storage I/O Control and ESXi Drivers and Firmware as loose boxes with no arrows. Steps 4 and 6 place them; no vendor page was used for where they sit in the order.'
- 'To check: the log file names of the closing log step (vmware.log, vmkernel, hostd, vobd, vpxd and the HA agent log) and the log sources of each object, against Broadcom TechDocs, section vSphere log files. No Agent E2 file names them yet; they are the usual files and have not been verified from a vendor page.'
status: draft
```

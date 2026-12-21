# Datastore is slow

## Symptom
- Several VMs on one datastore show high disk latency, or the VMs of one datastore are slow while the VMs of other datastores are fine. A datastore has no performance score yet ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes; no latency alert either: [`vsphere/object-types/datastore/datastore-alerts`](datastore-alerts.md)), so a complaint or a VM disk row starts this flow.
- A datastore is a storage provider: its contention is the latency its VMs see. VMs and datastores are many to many, so one VM can span datastores and one datastore serves many VMs ([`vsphere/architecture/object-relationships`](../../architecture/object-relationships.md)).
- A datastore can be slow with the array idle: a limit on the IOPS of a virtual disk throttles the VM at any array load. The IO waits in the ESXi kernel queue, so the array shows normal device latency.
- All the VMs of one host are slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).

## Flow
```mermaid
flowchart TD
  S1[1. Breadth: one VM, one host or all hosts] -->|one VM| E1[VM disk latency flow]
  S1 -->|one host| E2[ESXi host flow]
  S1 -->|all hosts| S2[2. Layer of the latency]
  S2 -.->|kernel or device latency| T2[ESXi storage latency is high]
  S2 --> S3[3. The VMs that drive the load]
  S3 -.->|a VM stands out| E1
  S3 --> S4[4. Throttles: IOPS limits and Storage I/O Control]
  S4 --> S5[5. Backing device and queue depth]
  S5 --> S6[6. Configuration: snapshots, drivers and firmware, space]
  S6 --> S7[7. Known bug and log]
  S7 --> E7[Cause and action]
  click E1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-performance-checks.md" "VM disk latency is high" _blank
  click E2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click T2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/host-storage-latency.md" "ESXi storage latency is high" _blank
```

## Checks, in order
1. Breadth (Datastore, VirtualMachine). Are all the VMs of the datastore slow in the same window, on every host that mounts it? One VM → [`vsphere/technology/storage/troubleshooting/vm-storage-performance-checks`](../../technology/storage/troubleshooting/vm-storage-performance-checks.md). One host only → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), because the host or its path is the cause. Every host → step 2.
2. Layer (Datastore, HostSystem). Latency per host: the host datastore counters show this host's view only, so read each host that mounts the datastore ([`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md)). Kernel latency high (QAVG high inside KAVG and GAVG) → queuing inside ESXi: the queue depth, a saturated adapter, or an IOPS limit on a virtual disk when the device latency is normal on the disks of one VM (see step 4). Device latency high → the array or the fabric. Both → [`vsphere/technology/storage/troubleshooting/host-storage-latency`](../../technology/storage/troubleshooting/host-storage-latency.md). With Storage I/O Control on and statistics level 3, Normalized Latency (device only, all hosts) against VM observed latency separates the device from the layers above it ([`vsphere/technology/storage/metrics/datastore/storage-io-control`](../../technology/storage/metrics/datastore/storage-io-control.md)). → step 3.
3. Load (Datastore, VirtualMachine). The VMs with the highest IOPS and throughput on the datastore in the window, and the VMs whose disk row of VM Performance (%) is yellow or worse ([`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md)): a few VMs can saturate shared storage, and no IOPS limit exists by default ([`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Disk). A VM that stands out → [`vsphere/technology/storage/troubleshooting/vm-storage-performance-checks`](../../technology/storage/troubleshooting/vm-storage-performance-checks.md). → step 4.
4. Throttles (VirtualMachine, Datastore). The IOPS limit of each virtual disk of the slow VMs. The limit is set per virtual disk, not per VM, and not possible for snapshots or swap files. IO above the limit waits in the ESXi kernel queue: esxtop shows high QAVG, inside KAVG and GAVG, with normal DAVG (Broadcom KB 426790). mClock, the ESXi IO scheduler, counts an IO above 32 KB as several: a 100 IOPS limit with 320 KB IOs caps at about 10 IOs per second. A limit set too low raises VM latency ([`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../../technology/storage/metrics/virtual-motherboard/iops.md), section IOPS limit). Storage I/O Control is deprecated from VCF 9.0 and honours only IOPS limits; before, it throttled when datastore latency passed a threshold, and its Maximum Queue Depth changed over time ([`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md), [`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md)). → step 5.
5. Backing device and queue depth (Datastore). LUN IOPS divided by datastore IOPS: above 1 means IO on the same LUN from outside the datastore, such as replication, array snapshots or other consumers. The queue depth per datastore, listed per host: the settings must be as expected and equal on every host. → step 6.
6. Configuration (Datastore, VirtualMachine, HostSystem). Snapshots on the VMs: datastore read IOPS rise above the virtual disk read IOPS ([`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md)). The ESXi storage drivers and firmware of the hosts against the compatibility guide. Free space near 0 is an outage in progress: a full datastore stops its VMs, see [`vsphere/technology/storage/datastore-space-headroom`](../../technology/storage/datastore-space-headroom.md). → step 7.
7. Known bug and log (Datastore, HostSystem). The vCenter events of the window for the datastore (path changes, lost connectivity, snapshot and replication tasks) and the ESXi log of the hosts. The chance of a hit is low because slowness rarely leaves a log line. Then Broadcom KB articles for the driver, firmware and ESXi build.

## Order rationale
- Breadth first: one VM or one host is not a datastore problem, and the datastore has no score to tell the two apart.
- Layer before load: the kernel, the fabric and the array have different owners.
- Load before throttles: a villain VM explains latency on every host at once; a throttle explains one VM or one disk with an idle array.
- Backing device after the VMs: IO from outside the datastore hides from every VM counter.
- Configuration, then known bug and log: a setting that differs between hosts is cheaper to find than a bug.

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
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/vm-storage-performance-checks
  relationship: ds-vm
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
    relationship: ds-esxi
  then: {every host: 2}
- step: 2
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/host-storage-latency
  relationship: ds-esxi
  then: {otherwise: 3}
- step: 3
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/vm-storage-performance-checks
  relationship: ds-vm
  then: {otherwise: 4}
- step: 4
  kind: setting
  object: VirtualMachine
  path: Edit Settings, Hard disk, Limit IOPs
  expected: Unlimited
  then: {otherwise: 5}
- step: 5
  kind: setting
  object: Datastore
  path: LUN IOPS divided by datastore IOPS; queue depth per datastore on each host
  compare: 1 and the other hosts
  then: {otherwise: 6}
- step: 6
  kind: setting
  object: Datastore
  path: Snapshots of the VMs, ESXi storage drivers and firmware, free space
  compare: the compatibility guide and the other hosts
  then: {otherwise: 7}
- step: 7
  kind: event
  object: Datastore
  window: the slow window
  search: path changes, lost connectivity, snapshot and replication tasks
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
status: draft
```

# Datastore: performance health check

## Purpose
- Prevents slowness of one datastore. No user complains and no problem is known. The check looks for what can make it slow later.
- It covers performance only. Agent E2 has no health check of the other pillars for this object yet, so say that they were not checked.
- If users report slowness, do not start here. Open [`vsphere/object-types/datastore/datastore-slow`](datastore-slow.md), which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 Storage problem on a host"]
    S13["1.3 Storage problem of a VM"]
    S14["1.4 Free space"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the device latency"]
    S22["2.2 Trend of the disk latency of the VMs"]
    S23["2.3 Trend of the free space"]
    S24["2.4 Snapshots"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 IOPS limit"]
    S32["3.2 Queue depth"]
    S33["3.3 Storage I/O Control"]
    S34["3.4 Storage drivers and firmware"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T(["Details: Datastore is slow"])
  S12 -->|problem| T(["Details: Datastore is slow"])
  S13 -->|problem| T(["Details: Datastore is slow"])
  S14 -->|near 0| T(["Details: Datastore is slow"])
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  class T detail
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Report in this order: the problem and what the slow flow found, the early signs, the settings, then the tasks, events, logs and known bugs. Say that the object is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked.

### 1. Rule out a problem
Read only the first phase of each technology flow, and do not open the flows that it names. This phase asks only if something is slow now. Open the slow flow also when the technology flow says that this object is not the cause. If a step finds a problem, open the datastore slow flow once. Then do phases 2 to 4 of this flow. This object has no performance score, so the readings below stand in its place.

1.1 Active alerts (Datastore).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the datastore, its hosts and its VMs.
   - If an alert is about performance, open the flow → [`vsphere/object-types/datastore/datastore-slow`](datastore-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 Storage problem on a host (HostSystem).
   - Read phase 1 of [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md), the phase Problem, for each host that mounts the datastore. It names the readings and their limits.
   - If a reading is above its limit, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/datastore/datastore-slow`](datastore-slow.md).

1.3 Storage problem of a VM (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../technology/storage/troubleshooting/vm-storage-slow.md), the phase Problem, for the VMs with the highest disk latency on the datastore. It names the readings and their limits.
   - If a reading leads to the next phase of that flow, there is a problem. Open the flow → [`vsphere/object-types/datastore/datastore-slow`](datastore-slow.md).
   - If the disk latency in the Guest OS is not known, judge by the latency of the virtual disks, and report that the other one is not known.

1.4 Free space (Datastore).
   - Read the free space in Datastore Virtual Disk. See [`vsphere/technology/storage/datastore-space-headroom`](../../technology/storage/datastore-space-headroom.md), step 3.
   - If the free space is near 0 and something on the datastore can still grow, treat it as an outage in progress, and open the flow → [`vsphere/object-types/datastore/datastore-slow`](datastore-slow.md).

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit. Read the signs before the settings.

2.1 Trend of the device latency (HostSystem).
   - Read the device latency in ESXi Disk (device) metrics, for each host that mounts the datastore, now and over a longer period. The limit is the row `flow-esxi-disk-device-latency`.
   - If it keeps rising below its limit, it is an early sign. If it rises on every host, the array or the fabric is the possible source. Ask the storage team for their counters. If it rises on one host, that host, its adapter or its path is the possible source. Name the host.

2.2 Trend of the disk latency of the VMs (VirtualMachine).
   - Read VM Disk Latency of the VMs on the datastore, now and over a longer period. The limit is the row `VirtualMachine/Disk Latency`.
   - If it keeps rising inside the green band on many VMs of the datastore, it is an early sign. If it rises on one VM, name that VM.

2.3 Trend of the free space (Datastore).
   - Read the free space in Datastore Virtual Disk over a longer period, and the space that the thin disks and the snapshots can still take. See [`vsphere/technology/storage/datastore-space-headroom`](../../technology/storage/datastore-space-headroom.md), steps 4 to 7.
   - If the space that can still be taken is larger than the free space, it is an early sign, whatever the used percentage is. Advise the VMware admin to free space or to expand the datastore. Space does not make a datastore on SSD slower.

2.4 Snapshots (VirtualMachine).
   - Read the age and the size of each snapshot of the VMs on the datastore.
   - If a snapshot is older than one day after its change request, it is an early sign. Advise the VMware admin to remove it in a quiet hour, when no backup uses it. See [`vsphere/object-types/vm/configuration/vm-configuration-review`](../vm/configuration/vm-configuration-review.md), section Storage, and [`vsphere/technology/storage/concepts/snapshot-impact`](../../technology/storage/concepts/snapshot-impact.md).

### 3. Settings
Do this phase in every case. Each step asks if the setting can cause slowness when the load grows. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded. If there is no problem now, give the advice as a normal planned change, and do not call the setting a cause.

3.1 IOPS limit (VirtualMachine).
   - Read the IOPS limit of each virtual disk on the datastore. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../../technology/storage/metrics/virtual-motherboard/iops.md), section IOPS limit.
   - If a disk has a limit with no recorded reason, it is a finding, also when it does not bind today. Advise the VMware admin to raise it or to remove it, in the disk settings or in the storage policy.

3.2 Queue depth (HostSystem).
   - Read the queue depth of the datastore on each host that mounts it. See [`vsphere/technology/storage/metrics/host/datastore`](../../technology/storage/metrics/host/datastore.md).
   - If it is not equal on every host, or not the value of the design, it is a finding. Advise the VMware admin to set the same value on every host, one that the storage vendor supports.
   - With Storage I/O Control on, the value falls by itself when the array is congested. A lower value is then no finding about the setting. Report the congestion to the storage team.

3.3 Storage I/O Control (Datastore).
   - Read the Storage I/O Control setting and the version of the platform. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - If the platform is VCF 9.0 or later and the design relies on Storage I/O Control for shares, it is a finding: from that version it ignores shares and reservations, and applies only IOPS limits. Advise the VMware admin to change the design, so that no VM depends on these shares.

3.4 Storage drivers and firmware (HostSystem).
   - Read the versions of the storage drivers and firmware on the hosts that mount the datastore.
   - If a version is not in the compatibility guide, or differs between the hosts, it is a finding. Advise the VMware admin to install the version that the guide lists, the same on every host.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. A datastore has no log of its own. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (Datastore).
   - Search the vCenter tasks of the datastore for a change: the datastore itself, the storage policy, a LUN that was added or removed. Search the tasks of its VMs for snapshots.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (Datastore).
   - Search the vCenter events of the datastore and of the hosts that mount it for a path change and a lost connection.
   - If one of them happened, it is a finding, also when the path came back. If it repeats, report how often.

4.3 Logs (HostSystem).
   - Search the vmkernel log of the hosts that mount the datastore for storage path, latency and SCSI lines. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, or no search result is given, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (Datastore).
   - Search the Broadcom knowledge base for performance bugs of the storage driver, the firmware and the ESXi build of the hosts.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Misconceptions
- "The datastore is 60% used, so it is safe" → the thin disks can take their unwritten space at any time. Compare that space with the free space.
- "The IOPS limit is never reached, so it is harmless" → the VM meets it when its load grows, and the array shows nothing.

## Metadata
```yaml
id: vsphere/object-types/datastore/datastore-performance-health-check
retriever_guide: health-check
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
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the datastore, its hosts and its VMs
  object: Datastore
  handoffs:
  - flow: vsphere/object-types/datastore/datastore-slow
- step: '1.2'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/storage/troubleshooting/esxi-storage-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/datastore/datastore-slow
- step: '1.3'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/storage/troubleshooting/vm-storage-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/datastore/datastore-slow
- step: '1.4'
  phase: rule-out
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test:
    compare: the headroom of the datastore
  handoffs:
  - flow: vsphere/object-types/datastore/datastore-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: HostSystem
  metric: ESXi Disk (device) metrics
  test: flow-esxi-disk-device-latency
- step: '2.2'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM Disk Latency
  test: VirtualMachine/Disk Latency
- step: '2.3'
  phase: early-sign
  kind: metric
  object: Datastore
  metric: Datastore Virtual Disk
  test:
    compare: the same reading over a longer period
- step: '2.4'
  phase: early-sign
  kind: setting
  object: VirtualMachine
  path: Snapshots of the VMs on the datastore
  expected: None older than the backup window
- step: '3.1'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: Edit Settings, Hard disk, Limit IOPs
  expected: Unlimited
- step: '3.2'
  phase: setting
  kind: setting
  object: Datastore
  path: Queue depth per datastore on each host
  compare: the other hosts that mount the datastore
- step: '3.3'
  phase: setting
  kind: setting
  object: Datastore
  path: Storage I/O Control state and threshold
  compare: the version of the platform
- step: '3.4'
  phase: setting
  kind: setting
  object: HostSystem
  path: Storage driver and firmware versions of each host
  compare: the compatibility guide and the other hosts
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the datastore - a change of the datastore or the storage policy, a LUN added or removed, snapshot tasks, and every task that ended in error
  object: Datastore
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the datastore and its hosts - path changes, lost connectivity
  object: Datastore
- step: '4.3'
  phase: change
  kind: log
  file: the vmkernel log of the hosts that mount the datastore
  object: Datastore
  keywords: storage path, latency and SCSI lines that are new or more frequent since the last health check
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: storage driver, firmware, ESXi build, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/datastore/datastore-slow
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/storage/datastore-space-headroom
- vsphere/object-types/vm/configuration/vm-configuration-review
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/storage/metrics/virtual-motherboard/iops
- vsphere/technology/storage/metrics/host/datastore
- vsphere/architecture/resource-controls
- vsphere/architecture/tasks-and-events
- vsphere/architecture/log-files
related:
- vsphere/object-types/datastore/datastore-slow
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```

# VM Storage slow

## Symptom
- VM disk latency is high, or the disk row of VM Performance (%) is yellow or worse.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md) (step 3.3), a health check performance step, or an alert.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 Latency per virtual disk, read and write"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Errors: drops, aborts, resets"]
    S22["2.2 IOPS and outstanding IO"]
    S23["2.3 IOPS limit"]
    S24["2.4 Snapshots"]
    S25["2.5 Virtual adapter and its queue"]
    S26["2.6 Backing device ratio: LUN IOPS against datastore IOPS"]
    S27["2.7 Host storage stack"]
  end
  S21 ~~~ S24 ~~~ S27
  S22 ~~~ S25
  S23 ~~~ S26
  S11 ~~~ S21
  S11 -->|high, or high in the Guest OS only| Cause
  S11 -->|low| TV["Users say the VM is slow"]
  S27 -->|many VMs of one host or datastore| TE["ESXi Storage slow"]
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together.

### 1. Problem

1.1 Latency (VirtualMachine).
   - Read VM Disk Latency of each virtual disk. Do not read only the total of the VM. The limit is the row `VirtualMachine/Disk Latency`. See [`vsphere/technology/storage/metrics/virtual-motherboard/disk-latency`](../metrics/virtual-motherboard/disk-latency.md).
   - Read the read latency and the write latency separately. Often only one of them is high. Then examine only that side.
   - Read the disk latency in the Guest OS. It includes the wait in the queue of the Guest OS, which VM Disk Latency does not include. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.
   - If the latency of every disk is below the first level of its row, and the disk latency in the Guest OS is low too, storage is not the cause. Return to the flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md).
   - If the latency of a disk is above that level, → phase 2.
   - If only the disk latency in the Guest OS is high, → phase 2, for the step Virtual adapter and its queue.

### 2. Cause
Do this phase only when Latency is high on a virtual disk, or high in the Guest OS only. Do all the steps, also when one of them finds a cause. If the latency is high in the Guest OS only, do only Virtual adapter and its queue.

2.1 Errors (VirtualMachine, Datastore).
   - Read the errors of the storage type: the packet loss for IP storage, the dropped frames for FC, and the aborted SCSI commands for block storage. They are signs of contention on a shared datastore.
   - The expected value of bus resets and aborted commands is 0 all the time. Track them at higher-level objects with a super metric (max or sum), and expect a flat line.

2.2 IOPS and outstanding IO (VirtualMachine).
   - Read the IOPS of each virtual disk, which is its IO rate. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md).
   - Read the throughput in VM Disk (device level), which is the data rate of the VM at the device.
   - Read the outstanding IO and compare it with the latency of step 1.1. See [`vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io`](../metrics/virtual-motherboard/outstanding-io.md).
   - If the outstanding IO is high and the latency is high, the disk cannot process the IO fast enough.
   - If the latency is high and the IOPS is low, the IO queues in one of the layers.

2.3 IOPS limit (VirtualMachine).
   - Read the IOPS limit of each virtual disk. A person or a storage policy can set this limit. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit.
   - If there is a limit and the IOPS stays flat at the limit, the limit is the cause.
   - If the IOPS stays flat at a round number, look for a limit. Reason: a limit holds the IO back while the storage is idle.

2.4 Snapshots (VirtualMachine).
   - Find out if the VM has a snapshot. See [`vsphere/technology/storage/concepts/snapshot-impact`](../concepts/snapshot-impact.md).
   - If only this VM has high latency and it has a snapshot, suspect the snapshot first.
   - Reason: a snapshot adds IO and latency. When it is removed, the VM pauses for short periods. Heavy IO or slow storage makes the pauses longer.

2.5 Virtual adapter and its queue (VirtualMachine).
   - Read the type of the virtual SCSI adapter, and count the busy disks behind each adapter.
   - If the disk latency in the Guest OS is high and the latency of the virtual disk is low, the queue of the adapter is the cause. Use Paravirtual SCSI, and spread the busy disks over several adapters. See [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md).
   - Reason: a legacy virtual SCSI adapter has a smaller queue than Paravirtual SCSI, and all the disks behind one adapter share its queue. The IO then waits in the Guest OS, and the ESXi latency does not include this wait. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.

2.6 Backing device ratio (Datastore).
   - Divide the LUN IOPS by the datastore IOPS.
   - If the result is above 1, the array adds IO of its own: replication or snapshots.

2.7 Host storage stack (HostSystem).
   - If many VMs of one host or one datastore have high latency, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md). It splits the latency into kernel latency and device latency.
   - If only this VM has high latency, the host storage stack is not the cause.

Return to the parent flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md), the VM slow flow. Continue there at Known bugs, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- Latency per disk first: a VM aggregate hides the one slow disk, and read and write often have different causes.
- The steps of phase 2 do not depend on each other. A person who does one step at a time follows the numbers.
- Errors first among them: drops and aborts are contention with an availability impact, and they explain latency at any load.
- Consumption after: it tells the VM's own load from a queue elsewhere.
- The causes on the VM next, one for each step: the limit, the snapshot, the adapter. Paging is a Guest OS check, read in the Guest OS flows. Each is one read on the VM.
- The array-side ratio before the host stack: IO the VM did not issue explains latency the VM did not cause.

## Interpretation
- Latency with low IOPS: queues in one of the layers ([`vsphere/technology/storage/concepts/storage-layers`](../concepts/storage-layers.md)).
- Only read or only write affected: common. Look at that side only.
- Latency on one VM only, with a snapshot: the snapshot first.
- Latency on many VMs of a host or datastore: the host or the array, not the VM.

## Misconceptions
- "Low IOPS, so latency cannot be a storage problem" → queues add latency at any load.
- "The VM aggregate latency is fine, so every disk is fine" → read each virtual disk.
- "The virtual disk latency is low, so the Guest OS does not wait for its disk" → a full queue in the virtual adapter holds the IO in the Guest OS, before ESXi counts it.

## Metadata
```yaml
id: vsphere/technology/storage/troubleshooting/vm-storage-slow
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
- VirtualMachine
- Datastore
internal_derive:
- vsphere/technology/storage/metrics/virtual-motherboard/disk-latency
- vsphere/technology/storage/concepts/storage-layers
- vsphere/technology/storage/metrics/virtual-motherboard/iops
- vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/storage/concepts/esxi-storage-io-path
- vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices
- guest-os/memory/guest-os-memory-pressure
- vsphere/architecture/log-files
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'Storage > Architecture > VM Layer > Performance; Backing Device; project/sources/technology-slow-flows.md > Storage: causes at the VM; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.3 to 2.7 is Claude''s judgment; no source gives an order.'
status: draft
```

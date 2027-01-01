# VM Storage slow

## Symptom
- VM disk latency is high, or the disk row of VM Performance (%) is yellow or worse.
- Entered from [`vsphere/object-types/vm/vm-slow`](../../../object-types/vm/vm-slow.md) (step 4.3), from step 2.12 of [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md) when one VM is much worse than the others, a health check performance step, or an alert.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Latency per virtual disk, read and write"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Errors: drops, aborts, resets"]
    S32["3.2 IOPS and outstanding IO"]
    S33["3.3 IOPS limit"]
    S34["3.4 Snapshots"]
    S35["3.5 Virtual adapter and its queue"]
    S36["3.6 Backing device ratio: LUN IOPS against datastore IOPS"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36
  S11 -->|a disk is above its row| Alone
  S11 -->|high in the Guest OS only| Cause
  S11 -->|low| TV(["Details: Users say the VM is slow"])
  S21 -->|other VMs of the host affected| TE(["Next object: ESXi Storage slow"])
  S21 -->|only VMs of a datastore affected| TD(["Next object: Datastore is slow"])
  S21 -->|own cause| Cause
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-slow.md" "Users say the VM is slow" _blank
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TD "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  class TV,TE,TD detail
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

Do not reopen the flow that opened this one; return to it with the result.

### 1. Problem

1.1 Latency (VirtualMachine).
   - Read VM Disk Latency of each virtual disk. Do not read only the total of the VM: it hides the one slow disk. The limit is the row `VirtualMachine/Disk Latency`. See [`vsphere/technology/storage/metrics/virtual-motherboard/disk-latency`](../metrics/virtual-motherboard/disk-latency.md).
   - Read the read latency and the write latency separately. Often only one of them is high. Then read only that side in the next steps.
   - Read the disk latency in the Guest OS. It includes the wait in the queue of the Guest OS, which VM Disk Latency does not include. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.
   - If the latency of every disk is below the first level of its row, and the disk latency in the Guest OS is low too, storage is not the cause. Return to the flow → [`vsphere/object-types/vm/vm-slow`](../../../object-types/vm/vm-slow.md).
   - If the latency of a disk is above that level, → phase 2.
   - If only the disk latency in the Guest OS is high, → phase 3, for the step Virtual adapter and its queue. No other VM or host flow reads that queue, so the check does not apply.

### 2. Am I alone?
Do this phase only when Latency (step 1.1) finds a virtual disk above the first level of its row.

2.1 Am I alone? (VirtualMachine).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../../sp5-framework/performance/am-i-alone.md).
   - Read the latency, read and write, of the other VMs on each datastore of the slow disks, and of the other VMs on the same ESXi host, over the same period. Use the same row, `VirtualMachine/Disk Latency`.
   - A group, most VMs, or an outlier: if VMs of the host are affected, and at least one is outside the datastores of this VM, → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md). It splits the total latency (GAVG) into the kernel latency (KAVG) and the device latency (DAVG). If only VMs of a datastore are affected, whatever the host, → [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md). It reads each host that mounts the datastore.
   - A group with a setting in common (IOPS limit, queue setting, path policy) and no shared host or datastore: do phase 3 and read that setting on the affected VMs too.
   - Own cause: → phase 3.

### 3. Cause
Do this phase only when Am I alone? finds that the cause is this VM's own, or when the latency is high in the Guest OS only. Do all the steps, also when one of them finds a cause. If the latency is high in the Guest OS only, do only Virtual adapter and its queue.

3.1 Errors (VirtualMachine, Datastore).
   - Read the errors of the storage type: the packet loss for IP storage, the dropped frames for FC, and the aborted SCSI commands for block storage. If one of them is above 0 in the slow period, contention or a fault on the shared storage is a possible cause, at any load. If all are 0, errors are not the cause.
   - The expected value of bus resets and aborted commands is 0 all the time. Advise the VMware admin to track them at higher-level objects with a super metric (max or sum), and to expect a flat line.

3.2 IOPS and outstanding IO (VirtualMachine).
   - Read the IOPS of each virtual disk, which is its IO rate. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md).
   - Read the throughput in VM Disk (device level), which is the data rate of the VM at the device.
   - If the IOPS or the throughput of the VM rose when the latency rose, its own load is a possible cause. Ask the application team about it.
   - Read the outstanding IO and compare it with the latency of step 1.1. See [`vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io`](../metrics/virtual-motherboard/outstanding-io.md).
   - If the outstanding IO is high and the latency is high, the disk cannot process the IO fast enough. If the latency is low, the queue is not the cause.
   - If the latency is high and the IOPS is low, the IO queues in one of the layers. See [`vsphere/technology/storage/concepts/storage-layers`](../concepts/storage-layers.md).

3.3 IOPS limit (VirtualMachine).
   - Read the IOPS limit of each virtual disk. A person or a storage policy can set this limit. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit.
   - If there is a limit and the IOPS stays flat at the limit, the limit is the cause. Advise the VMware admin to raise it or to remove it, in the disk settings or in the storage policy.
   - If the IOPS stays flat at a round number, a limit is a possible cause. Read the IOPS limit of the disk and of its storage policy.
   - If there is no limit, this step is not the cause. If the IOPS stays below the limit, read the block size before you clear it: ESXi counts an IO above 32 KB as several, so large blocks reach the limit at a lower IOPS.

3.4 Snapshots (VirtualMachine).
   - Read the snapshots of the VM. See [`vsphere/technology/storage/concepts/snapshot-impact`](../concepts/snapshot-impact.md).
   - If only this VM has high latency and it has a snapshot, the snapshot is the first possible cause.
   - If the snapshot is a possible cause, advise the VMware admin to remove it in a quiet hour, when no backup uses it. The VM pauses for short periods during the removal.
   - If the VM has no snapshot, this step is not the cause.

3.5 Virtual adapter and its queue (VirtualMachine).
   - Read the type of the virtual SCSI adapter, and count the busy disks behind each adapter.
   - If the disk latency in the Guest OS is high and the latency of the virtual disk is low, the queue of the adapter is the cause. Advise the VMware admin to use Paravirtual SCSI, and to spread the busy disks over several adapters. See [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md).
   - If the two latencies are close to each other, the queue of the adapter is not the cause.
   - See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.

3.6 Backing device ratio (Datastore).
   - Divide the LUN IOPS by the datastore IOPS.
   - If the result is above 1, the array adds IO of its own: replication or snapshots. That IO is a possible cause that the VM did not bring. Ask the storage team about it.
   - If the result is about 1, the array adds no IO.

Return to the parent flow: [`vsphere/object-types/vm/vm-slow`](../../../object-types/vm/vm-slow.md), the VM slow flow. Continue there at VMware Tools, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- vsphere/object-types/datastore/datastore-slow
- vsphere/object-types/vm/vm-slow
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
- 'To check: Section ''Checks'': the order of steps 3.3 to 3.6 is Claude''s judgment; no source gives an order.'
status: draft
```

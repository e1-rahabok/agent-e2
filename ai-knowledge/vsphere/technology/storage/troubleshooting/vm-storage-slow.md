# VM Storage slow

## Symptom
- VM disk latency is high, or the disk row of VM Performance (%) is yellow or worse.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md) (step 3.3), from step 3.2 of [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md) when one VM is much worse than the others, a health check performance step, or an alert.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Latency per virtual disk, read and write"]
    S111["1.1.1 Am I alone?"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Errors: drops, aborts, resets"]
    S22["2.2 IOPS and outstanding IO"]
    S23["2.3 IOPS limit"]
    S24["2.4 Snapshots"]
    S25["2.5 Virtual adapter and its queue"]
    S26["2.6 Backing device ratio: LUN IOPS against datastore IOPS"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26
  S11 -->|a disk is above its row| S111
  S11 -->|high in the Guest OS only| Cause
  S11 -->|low| TV(["Details: Users say the VM is slow"])
  S111 -->|other VMs of the host affected| TE(["Next object: ESXi Storage slow"])
  S111 -->|only VMs of a datastore affected| TD(["Next object: Datastore is slow"])
  S111 -->|own cause| Cause
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TD "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  class TV,TE,TD detail
```

## Checks
Step 1.1.1 follows 1.1 only. Steps such as 2.1 and 2.2 are independent: do them together.

Do not reopen the flow that opened this one; return to it with the result.

### 1. Problem

1.1 Latency (VirtualMachine).
   - Read VM Disk Latency of each virtual disk. Do not read only the total of the VM: it hides the one slow disk. The limit is the row `VirtualMachine/Disk Latency`. See [`vsphere/technology/storage/metrics/virtual-motherboard/disk-latency`](../metrics/virtual-motherboard/disk-latency.md).
   - Read the read latency and the write latency separately. Often only one of them is high. Then examine only that side.
   - Read the disk latency in the Guest OS. It includes the wait in the queue of the Guest OS, which VM Disk Latency does not include. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.
   - If the latency of every disk is below the first level of its row, and the disk latency in the Guest OS is low too, storage is not the cause. Return to the flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md).
   - If the latency of a disk is above that level, → step 1.1.1.
   - If only the disk latency in the Guest OS is high, → phase 2, for the step Virtual adapter and its queue. No other VM or host flow reads that queue, so the check does not apply.

1.1.1 Am I alone? (VirtualMachine).
   - Do this step only when the latency of a virtual disk is above the first level of its row.
   - Read the latency, read and write, of the other VMs on each datastore of the slow disks, and of the other VMs on the same ESXi host, over the same period. Use the same row, `VirtualMachine/Disk Latency`. Leave out a VM with no load: latency below the first level and IOPS low.
   - Not alone: several of those VMs are above the row.
   - If VMs of the host are affected, and at least one is outside the datastores of this VM, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md). It splits the total latency (GAVG) into the kernel latency (KAVG) and the device latency (DAVG).
   - If only VMs of a datastore are affected, whatever the host, open the flow → [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md). It reads each host that mounts the datastore.
   - If the flow of the host or of the datastore opened this flow, use its result and do not open it again.
   - Own cause: this VM is alone (then what is special about it is likely the cause), no other VM is busy, this VM is clearly worse than the others, or the flow of the host or of the datastore found no cause. → phase 2. Alone does not clear the host or the datastore: a limit, a queue setting or a path can hit one VM.

### 2. Cause
Do this phase only when Am I alone? finds that the cause is this VM's own, or when the latency is high in the Guest OS only. Do all the steps, also when one of them finds a cause. If the latency is high in the Guest OS only, do only Virtual adapter and its queue.

2.1 Errors (VirtualMachine, Datastore).
   - Read the errors of the storage type: the packet loss for IP storage, the dropped frames for FC, and the aborted SCSI commands for block storage. They are signs of contention on a shared datastore, and they explain latency at any load.
   - The expected value of bus resets and aborted commands is 0 all the time. Track them at higher-level objects with a super metric (max or sum), and expect a flat line.

2.2 IOPS and outstanding IO (VirtualMachine).
   - Read the IOPS of each virtual disk, which is its IO rate. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md).
   - Read the throughput in VM Disk (device level), which is the data rate of the VM at the device.
   - Read the outstanding IO and compare it with the latency of step 1.1. See [`vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io`](../metrics/virtual-motherboard/outstanding-io.md).
   - If the outstanding IO is high and the latency is high, the disk cannot process the IO fast enough.
   - If the latency is high and the IOPS is low, the IO queues in one of the layers. See [`vsphere/technology/storage/concepts/storage-layers`](../concepts/storage-layers.md).

2.3 IOPS limit (VirtualMachine).
   - Read the IOPS limit of each virtual disk. A person or a storage policy can set this limit. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit.
   - If there is a limit and the IOPS stays flat at the limit, the limit is the cause.
   - If the IOPS stays flat at a round number, look for a limit.

2.4 Snapshots (VirtualMachine).
   - Find out if the VM has a snapshot. See [`vsphere/technology/storage/concepts/snapshot-impact`](../concepts/snapshot-impact.md).
   - If only this VM has high latency and it has a snapshot, suspect the snapshot first.

2.5 Virtual adapter and its queue (VirtualMachine).
   - Read the type of the virtual SCSI adapter, and count the busy disks behind each adapter.
   - If the disk latency in the Guest OS is high and the latency of the virtual disk is low, the queue of the adapter is the cause. Use Paravirtual SCSI, and spread the busy disks over several adapters. See [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md).
   - See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.

2.6 Backing device ratio (Datastore).
   - Divide the LUN IOPS by the datastore IOPS.
   - If the result is above 1, the array adds IO of its own: replication or snapshots. That IO can explain latency that the VM did not cause.

Return to the parent flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md), the VM slow flow. Continue there at Known bugs, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- 'To check: Section ''Checks'': the order of steps 2.3 to 2.6 is Claude''s judgment; no source gives an order.'
status: draft
```

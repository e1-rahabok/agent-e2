# VM Storage slow

## Symptom
- VM disk latency is high, or the disk row of VM Performance (%) is yellow or worse.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md) (step 4), a health check performance step, or an alert.

## Flow
```mermaid
flowchart TD
  S1[1. Latency per virtual disk, read and write] --> S2[2. Errors: drops, aborts, resets?]
  S2 --> S3[3. IOPS and outstanding IO]
  S3 --> S4[4. IOPS limit]
  S4 --> S5[5. Snapshots]
  S5 --> S6[6. Virtual adapter and its queue]
  S6 --> S7[7. IO from Guest OS paging]
  S7 --> S8[8. LUN IOPS above datastore IOPS?]
  S8 --> S9[9. Host storage stack]
  S9 --> S10[10. vCenter events]
  S10 --> S11[11. VM log and ESXi log]
  S11 --> S12[12. Broadcom KB articles]
  S7 -.->|the guest pages| T7[Guest OS memory is under pressure]
  S9 -.->|many VMs of one host or datastore| T5["ESXi Storage slow"]
  click T7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click T5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Latency (VirtualMachine).
   - Read VM Disk Latency of each virtual disk. Do not read only the total of the VM. The limit is the row `VirtualMachine/Disk Latency`. See [`vsphere/technology/storage/metrics/virtual-motherboard/disk-latency`](../metrics/virtual-motherboard/disk-latency.md).
   - Read the read latency and the write latency separately. Often only one of them is high. Then examine only that side.
   - Go to → step 2.
2. Errors (VirtualMachine, Datastore).
   - Read the errors of the storage type: the packet loss for IP storage, the dropped frames for FC, and the aborted SCSI commands for block storage. They are signs of contention on a shared datastore.
   - Bus resets and aborted commands must be 0 all the time. Track them at higher-level objects with a super metric (max or sum), and expect a flat line.
   - Go to → step 3.
3. IOPS and outstanding IO (VirtualMachine).
   - Read the IOPS of each virtual disk, which is its IO rate. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md).
   - Read the throughput in VM Disk (device level), which is the data rate of the VM at the device.
   - Read the outstanding IO and compare it with the latency of step 1. See [`vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io`](../metrics/virtual-motherboard/outstanding-io.md).
   - If the outstanding IO is high and the latency is high, the disk cannot process the IO fast enough.
   - If the latency is high and the IOPS is low, the IO queues in one of the layers.
   - Go to → step 4.
4. IOPS limit (VirtualMachine).
   - Read the IOPS limit of each virtual disk. A person or a storage policy can set this limit. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit.
   - If there is a limit and the IOPS stays flat at the limit, the limit is the cause.
   - If the IOPS stays flat at a round number, look for a limit. Reason: a limit holds the IO back while the storage is idle.
   - Go to → step 5.
5. Snapshots (VirtualMachine).
   - Find out if the VM has a snapshot. See [`vsphere/technology/storage/concepts/snapshot-impact`](../concepts/snapshot-impact.md).
   - If only this VM has high latency and it has a snapshot, suspect the snapshot first.
   - Reason: a snapshot adds IO and latency. When it is removed, the VM pauses for short periods. Heavy IO or slow storage makes the pauses longer.
   - Go to → step 6.
6. Virtual adapter and its queue (VirtualMachine).
   - Read the type of the virtual SCSI adapter, and count the busy disks behind each adapter.
   - If the disk latency in the Guest OS is high and the latency of the virtual disk is low, the queue of the adapter is the cause. Use Paravirtual SCSI, and spread the busy disks over several adapters. See [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md).
   - Reason: a legacy virtual SCSI adapter has a smaller queue than Paravirtual SCSI, and all the disks behind one adapter share its queue. The IO then waits in the Guest OS, and the ESXi latency does not include this wait. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.
   - Go to → step 7.
7. IO from Guest OS paging (VirtualMachine).
   - If the guest pages at the time of the latency, open the flow → [`guest-os/memory/guest-os-memory-pressure`](../../../../guest-os/memory/guest-os-memory-pressure.md).
   - Reason: a Guest OS that is short of memory caches less and pages more. The disk then gets IO that the application did not ask for.
   - Go to → step 8.
8. Backing device ratio (Datastore).
   - Divide the LUN IOPS by the datastore IOPS.
   - If the result is above 1, the array adds IO of its own: replication or snapshots.
   - Go to → step 9.
9. Host storage stack (HostSystem).
   - If many VMs of one host or one datastore have high latency, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md). It splits the latency into kernel latency and device latency.
   - If only this VM has high latency, → step 10.
10. vCenter events (VirtualMachine).
   - Search the events of the VM in the slow period for a snapshot that was created or removed, a disk consolidation and a storage migration.
   - Search for a backup job, and for a change of the storage policy of the VM.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 11.
11. VM log and ESXi log (VirtualMachine, HostSystem).
   - Search the vmware.log of the VM for "stunned". The line gives the time that the VM was paused for a snapshot. See [`vsphere/architecture/log-files`](../../../architecture/log-files.md).
   - Search the vmkernel.log of its host for "performance has deteriorated" with the device of its datastore.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 12.
12. Broadcom KB articles (VirtualMachine).
   - Search for "snapshot consolidation stun" and "queue depth". Add the ESXi build and the type of the virtual adapter.
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- Latency per disk first: a VM aggregate hides the one slow disk, and read and write often have different causes.
- Errors next: drops and aborts are contention with an availability impact, and they explain latency at any load.
- Consumption after: it tells the VM's own load from a queue elsewhere.
- The causes on the VM next, one for each step: the limit, the snapshot, the adapter, the paging. Each is one read on the VM.
- The array-side ratio before the host stack: IO the VM did not issue explains latency the VM did not cause.
- Events, log and KB last: they add what the counters do not show.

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
- 'To check: Section ''Checks, in order'': the order of steps 4 to 8 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 11: the log words come from search summaries of Broadcom KB 323397 and KB 318927, not read in full (https://knowledge.broadcom.com/external/article/323397, https://knowledge.broadcom.com/external/article/318927).'
status: draft
```

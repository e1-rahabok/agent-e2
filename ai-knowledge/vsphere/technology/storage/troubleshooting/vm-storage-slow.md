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
1. Latency (VirtualMachine) ([`vsphere/technology/storage/metrics/virtual-motherboard/disk-latency`](../metrics/virtual-motherboard/disk-latency.md)). Per virtual disk, not only the VM aggregate; read latency and write latency separately. Only read or only write affected is common: look at that side only. Row `VirtualMachine/Disk Latency`. → step 2.
2. Errors (VirtualMachine, Datastore). Packet loss for IP storage, dropped frames for FC, aborted SCSI commands for block storage: signs of contention on a shared datastore. Bus resets and commands aborted should be 0 all the time; track them at higher-level objects with a super metric (max or sum) and expect a flat line. → step 3.
3. IOPS and outstanding IO (VirtualMachine). IOPS is the IO rate of each virtual disk. Throughput is VM Disk (device level), the data rate of the VM at the device. Read outstanding IO with the latency of step 1: a long queue with high latency means the disk cannot keep up ([`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), [`vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io`](../metrics/virtual-motherboard/outstanding-io.md)). Latency with low IOPS: queues in one of the layers. → step 4.
4. IOPS limit (VirtualMachine). A limit on the virtual disk, set by hand or by a storage policy, holds IO back while the storage is idle. IOPS flat at a round number points to it ([`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit). A limit found and IOPS flat at it → the cause. → step 5.
5. Snapshots (VirtualMachine). A snapshot adds IO and latency, and its removal pauses the VM for short periods; heavy IO or slow storage makes the pauses longer ([`vsphere/technology/storage/concepts/snapshot-impact`](../concepts/snapshot-impact.md)). Latency on one VM only, with a snapshot: the snapshot is the first suspect. → step 6.
6. Virtual adapter and its queue (VirtualMachine). A legacy virtual SCSI adapter has a smaller queue than Paravirtual SCSI, and several busy disks behind one adapter share its queue. The wait then sits in the Guest OS, and ESXi latency does not include it ([`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path). High disk latency in the Guest OS and low latency of the virtual disk → the cause: use Paravirtual SCSI, and spread busy disks over several adapters ([`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md)). → step 7.
7. IO from Guest OS paging (VirtualMachine). A Guest OS short of memory caches less and pages more, so the disk gets IO that the application did not ask for. Paging in the guest at the time of the latency → [`guest-os/memory/guest-os-memory-pressure`](../../../../guest-os/memory/guest-os-memory-pressure.md). → step 8.
8. Backing device ratio (Datastore): LUN IOPS / datastore IOPS. Above 1: array-side IO (replication, snapshots). → step 9.
9. Host storage stack (HostSystem). Latency on many VMs of one host or datastore → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md) to split kernel and device latency. This VM only → step 10.
10. vCenter events (VirtualMachine). Search the events of the VM in the window for a snapshot created or removed, a disk consolidation, a storage migration, a backup job, and a change of its storage policy. The chance of a hit is low, because slowness does not typically cause an event. → step 11.
11. VM log and ESXi log (VirtualMachine, HostSystem). Search the vmware.log of the VM for "stunned", which gives the time the VM was paused for a snapshot. Search the vmkernel.log of its host for "performance has deteriorated" with the device of its datastore ([`vsphere/architecture/log-files`](../../../architecture/log-files.md)). The chance of a hit is low, because slowness rarely leaves a log line. → step 12.
12. Broadcom KB articles (VirtualMachine). Search for "snapshot consolidation stun" and "queue depth", with the ESXi build and the virtual adapter type. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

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

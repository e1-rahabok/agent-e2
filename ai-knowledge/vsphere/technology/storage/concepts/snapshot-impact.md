# Snapshot impact on metrics

## IO
- Redo-log snapshots (VMFS delta disks, NFS without array snapshots, vSAN OSA): reads must check the files of the chain. Datastore-level read IOPS rise; write is less affected (writes go to the newest file).
- The extra reads return no data: datastore throughput stays equal to virtual-disk throughput while datastore read IOPS is consistently higher.
- Test: with no snapshot, datastore and virtual-disk read IOPS overlap 100%. With a snapshot, datastore read IOPS is consistently higher.
- vSAN ESA native snapshots keep no delta chain: a B-tree maps each block to its snapshot, so this read signature does not apply.
- The .vmsd metadata file is updated on every snapshot create and delete.
![Datastore read IOPS rises when a snapshot exists](../images/datastore-read-iops-rise-with-vm-snapshot.png)
- A snapshot adds IO and latency. When it is removed, the VM pauses for short periods; heavy IO or slow storage makes the pauses longer.

## Space
- A snapshot can exceed the size of its VMDK, especially for thin disks snapshotted early while nearly empty.
- Disk Space | Snapshot | Virtual Machine Used shows reclaimable space.

## CPU
- Snapshots are a cause of Co-stop (KB 2000058) and of Other Wait.
- System time rises: the kernel traverses the snapshot chain.

## Metric scope
- Virtual disk metrics exclude snapshot IO and space.
- Datastore metrics include them.
- A forgotten snapshot grows with every write, and the reads can become slower.

## Misconceptions
- "Datastore IOPS above virtual disk IOPS means another VM" → on VMFS, check for snapshots on this VM.

## Metadata
```yaml
id: vsphere/technology/storage/concepts/snapshot-impact
retriever_guide: how-it-works
scope: vsphere
technology:
- storage
pillar:
- performance
- capacity
product:
- vsphere
object:
- VirtualMachine
- Datastore
internal_derive: []
related:
- vsphere/technology/storage/concepts/vm-files
- vsphere/technology/storage/metrics/virtual-motherboard/datastore
- vsphere/technology/cpu/metrics/virtual-motherboard/co-stop
- vsphere/technology/cpu/metrics/virtual-motherboard/other-wait
- vsphere/technology/cpu/metrics/virtual-motherboard/system
images:
  - path: ../images/datastore-read-iops-rise-with-vm-snapshot.png
    product: [vsphere]
    object: [Datastore, VirtualMachine]
    metric: ['Datastore Read IOPS']
    topic: 'VM snapshot'
    image_type: timeline
source:
  document: Knowledge base
  path: Storage > VM > Performance Metrics > Consumption metrics > Datastore
corrections: []
review_notes:
- 'To check: Section ''IO'': the read amplification of redo-log snapshots and the vSAN ESA native snapshots (no delta chain) against the vSphere 9.1 and vSAN 9.1 documentation; the performance blog https://blogs.vmware.com/performance/2021/06/performance-best-practices-for-vmware-snapshots.html is written for vSphere 7.0.'
status: draft
```

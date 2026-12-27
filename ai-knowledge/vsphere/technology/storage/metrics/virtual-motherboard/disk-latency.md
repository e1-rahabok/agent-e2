# VM Disk Latency

## Meaning
- Indicates a performance problem. A primary counter for how well the VM is served.
- Contrast: CPU Latency does not always indicate a performance problem. See [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../../../cpu/metrics/virtual-motherboard/latency.md).
- Threshold setting by layer: see [`sp5-framework/observability/thresholds`](../../../../../sp5-framework/observability/thresholds.md).
- Relevance for operations: performance KPI and alerting: the peak virtual disk latency is a row of the VM Performance KPI, and read and write latency drive the VM disk latency alerts ([`vsphere/object-types/vm/vm-performance`](../../../../object-types/vm/vm-performance.md), [`vsphere/object-types/vm/vm-alerts`](../../../../object-types/vm/vm-alerts.md)). Troubleshooting reads it per virtual disk, read and write apart.

## Mechanism
- Latency can be high at low IOPS and throughput: each layer in the stack has its own queue (process, Guest OS storage subsystem, VM driver, kernel, array).
- Total latency is not (read latency + write latency) / 2. It is the average over all commands. 100 reads and 10 writes per second: total latency follows read latency.
- Read and write latency have different patterns. Often only one has a problem. Check both when troubleshooting.
- IP storage: storage read and write do not map 1:1 to network Receive and Transmit. A read sends a small command and its returned data arrives as Receive. See [`vsphere/technology/storage/concepts/ip-storage-network-accounting`](../../concepts/ip-storage-network-accounting.md).

## Units and levels
- Virtual disk latency is provided in ms and in microseconds.
- Disk and datastore levels add Highest Latency, rolled up as Latest.
- Contention can come from the VM (an IOPS limit) or from the infrastructure.

## Threshold
- No universal threshold: ranges vary widely by storage. Profile your environment and compare with what the storage vendor sold.
- Example profile: more than 63 million data points (2,400 VMs × 3 months).
![Virtual disk latency profile across 2,400 VMs](../../images/vm-virtual-disk-latency-distribution-across-vms.png)

## Misconceptions
- "Total latency = average of read and write latency" → it is weighted by command count.
- "Low IOPS, so latency cannot be a storage problem" → queues add latency at any load.
- "The VM aggregate latency is fine, so every disk is fine" → read each virtual disk.

## Metadata
```yaml
id: vsphere/technology/storage/metrics/virtual-motherboard/disk-latency
retriever_guide: metric-meaning
scope: vsphere
technology:
- storage
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
layer:
- virtual-motherboard
metric_class: contention
internal_derive:
- vsphere/architecture/vm-vs-guest-os
same_name:
- vsphere/technology/cpu/metrics/virtual-motherboard/latency
- vsphere/technology/memory/metrics/virtual-motherboard/latency
same_meaning: []
related:
- vsphere/technology/storage/concepts/ip-storage-network-accounting
- vsphere/technology/storage/metrics/virtual-motherboard/iops
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/storage/concepts/guest-os-vs-vm-storage
- vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io
- vsphere/technology/storage/metrics/virtual-motherboard/disk
- vsphere/technology/storage/metrics/virtual-motherboard/datastore
images:
  - path: ../../images/vm-virtual-disk-latency-distribution-across-vms.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Disk Latency']
    image_type: distribution
    sample: '2,400 VMs'
source:
  document: Knowledge base
  path: The World of Metrics > Metrics Nuances > Complexity > Naming Complexity; Storage > Architecture > VM Layer > Performance; Storage > VM > Performance Metrics > Contention Metrics
corrections: []
review_notes: []
status: draft
```

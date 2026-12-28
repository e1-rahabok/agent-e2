# VM memory metrics compared

## Use cases
- At VM level, performance is essentially the only use case.
- Capacity: use Guest OS metrics. VM capacity metrics feed host capacity and the VM's memory footprint (for example, for migration).
- Some metrics exist for kernel memory management, not for operations.
- Relevance for operations, by group:
  - Latency: performance; the only wait counter, the memory input of the VM KPI as VCF Operations VM Memory Contention.
  - Swap, Compression, Host cache, Balloon: performance troubleshooting and capacity context; past reclamation, not a wait.
  - Consumed: capacity, the VM's footprint on ESXi. Granted, Shared, Zero pages: none; they explain Consumed.
  - Entitlement, Active, Active write, Overhead: kernel memory management; none for operations, except Active on a memory-tiered host (the capacity constraint against DRAM) and Overhead for the admission of large reservations.

## Performance checks, in order
1. Page-fault latency (Latency): the only counter that tracks actual performance.
![vCenter VM memory page-fault latency counter](../../images/vcenter-vm-memory-page-fault-latency-counter-table.png)
2. Swap: 6 metrics (Swap in, Swap in rate, Swap out, Swap out rate, Swap target, Swapped). Slower than compression.
3. Compression: Compressed, Compression rate, Compression saved, Decompression rate.
4. Host cache: Host cache consumed, swap in rate, swap out rate. Faster than disk if built on fast SSD. Deprecated from vSphere 9.0: only a host that still has it configured shows values.
![vCenter VM memory host cache counters](../../images/vcenter-vm-memory-host-cache-counters-table.png)
5. Balloon: Balloon target, Ballooned memory.
![vCenter VM memory balloon counters](../../images/vcenter-vm-memory-balloon-counters-table.png)
- Intel Optane memory has no metric: it is meant to be transparent to ESXi.
![vCenter VM memory swap counters](../../images/vcenter-vm-memory-swap-counters-table.png)
![vCenter VM memory compression counters](../../images/vcenter-vm-memory-compression-counters-table.png)

## Contention
- Only Latency is true contention. VCF Operations VM Memory Contention is the vCenter Latency counter.

## Consumption set
- Consumed (main), Granted, Entitlement, Shared, Host consumed %. Plus Active, Active write, Overhead, Zero pages.
- Reservation and allocation are properties.
![vCenter VM memory consumption counters](../../images/vcenter-vm-memory-consumption-counters-table.png)
![vCenter VM memory Active and Active write counters](../../images/vcenter-vm-memory-active-counters-table.png)
![vCenter VM memory Overhead and Zero pages counters](../../images/vcenter-vm-memory-overhead-and-zero-counters-table.png)

## Virtual view vs physical view
![Virtual and physical view of one VM's memory: Granted, Shared, Zero, Before Zip, Swapped, Host Cache, Ballooned, Free, Overhead](../../images/vm-memory-virtual-view-vs-physical-view.png)

| Item | View | Meaning |
|---|---|---|
| Configured | VM | What the Guest OS sees. The guest cannot see overhead. |
| Granted | VM | Mapped pages, minus ballooned, swapped, compressed, host cache. |
| Shared | VM | Pages pointing to the same ESXi page. Many are zero pages. |
| Compressed | VM and ESXi | Output of compression. Mutually exclusive with Swapped. |
| Swapped | VM and ESXi | Pages in the swap file. |
| Ballooned | VM | Held by the balloon driver while the Balloon Target holds. The bigger it is, the higher the chance the guest needs the data later. |
| Free | VM | Never touched since power-on. Drops toward 0 as the guest pages in and out. |
| Overhead | ESXi | Virtualization data structures. Small in use; reserved at power-on. |
| Entitlement | ESXi | Set by the ESXi scheduler. A kernel value. |
| Consumed | ESXi | Granted - sharing savings, capped by limit. |

- Targets: Zip/Swap Target covers pages before zip and swapped. Balloon Target covers ballooned pages.

## VM reservation across counters
- Test on a 9.1 lab VM, vCenter Advanced Performance, 20-second samples: the memory reservation was set to a value above the VM's Consumed and Granted, and 16 minutes later removed. Both changes were Reconfigure virtual machine tasks that completed in under a second.
- None of the VM counters moved at either change: Consumed, Granted, Overhead consumed, Ballooned memory and Entitlement kept their level and their ordinary sample-to-sample noise. Ballooned memory stayed 0.
- The reservation was above Consumed and Granted: a reservation does not make ESXi back the pages. Consumed rises only as the guest touches memory.
- Entitlement did not rise to the reservation ([`vsphere/technology/memory/metrics/virtual-motherboard/entitlement`](../virtual-motherboard/entitlement.md)).
- The reservation shows in the host counters Reservation consumed and Reservation available, which moved by the amount of the change ([`vsphere/technology/memory/metrics/comparisons/host-memory-metrics`](host-memory-metrics.md), section VM reservation across counters).
- To see a reservation on a VM, read its configuration (Edit Settings, or the task and event log). None of the memory counters on the lab VM chart carried it. The vSphere Client records each change as a task event that names the old and the new value: `config.memoryAllocation.reservation: <old> -> <new>` (MB).

## Demand
- vCenter has no memory Demand counter. CPU has one.
- Demand = met demand (used) + unmet demand.
- Broad view: VM-level unmet demand = Ballooned + Swapped + Compressed.
- Strict view: only contention is unmet demand. Ballooned, swapped and compressed memory is not; swap-in and decompression are.
- Problem with the strict view: host metrics cannot separate contention caused by limits. VM-level metrics must exclude it.
- A rising value of VM Memory Ballooned means that the host takes memory from the VM. Compressed and swapped memory makes the VM wait when it touches those pages again.

## Misconceptions
- "Use VM metrics to size the Guest OS" → use Guest OS metrics.
- "Ballooned, Swapped, Compressed are performance counters" → they measure space. Latency measures the wait.
- "Raising a VM's memory reservation raises its Consumed, Granted or Entitlement" → none of the VM counters moves. Only the host reservation counters do.
- "A VM with a reservation shows the reservation in its memory chart" → the memory counters on the lab VM chart did not carry it. Read it from the VM configuration or the reconfigure task.

## Metadata
```yaml
id: vsphere/technology/memory/metrics/comparisons/vm-memory-metrics
retriever_guide: metric-meaning
scope: vsphere
technology:
- memory
pillar:
- performance
- capacity
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
metric_class: consumption
internal_derive:
- vsphere/technology/memory/concepts/memory-layers
same_name: []
same_meaning: []
related:
- vsphere/technology/memory/metrics/virtual-motherboard/latency
- vsphere/technology/memory/metrics/virtual-motherboard/consumed
- vsphere/technology/memory/metrics/virtual-motherboard/granted
- vsphere/technology/memory/metrics/virtual-motherboard/shared
- vsphere/technology/memory/metrics/virtual-motherboard/active
- vsphere/technology/memory/metrics/virtual-motherboard/ballooned
- vsphere/technology/memory/metrics/virtual-motherboard/swapped
- vsphere/technology/memory/metrics/virtual-motherboard/compressed
- vsphere/technology/memory/metrics/virtual-motherboard/entitlement
- vsphere/technology/memory/metrics/virtual-motherboard/overhead
- vsphere/technology/memory/metrics/virtual-motherboard/usage
images:
  - path: ../../images/vcenter-vm-memory-page-fault-latency-counter-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Latency']
    image_type: table
  - path: ../../images/vcenter-vm-memory-host-cache-counters-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Host Cache Consumed', 'VM Memory Host Cache Swap In Rate', 'VM Memory Host Cache Swap Out Rate']
    image_type: table
  - path: ../../images/vcenter-vm-memory-balloon-counters-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Balloon Target', 'VM Memory Ballooned']
    image_type: table
  - path: ../../images/vcenter-vm-memory-swap-counters-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Swap In', 'VM Memory Swap Out', 'VM Memory Swap Target', 'VM Memory Swapped']
    image_type: table
  - path: ../../images/vcenter-vm-memory-compression-counters-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Compressed', 'VM Memory Compression Rate', 'VM Memory Decompression Rate']
    image_type: table
  - path: ../../images/vcenter-vm-memory-consumption-counters-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Consumed', 'VM Memory Granted', 'VM Memory Entitlement', 'VM Memory Shared']
    image_type: table
  - path: ../../images/vcenter-vm-memory-active-counters-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Active', 'VM Memory Active Write']
    image_type: table
  - path: ../../images/vcenter-vm-memory-overhead-and-zero-counters-table.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Memory Overhead', 'VM Memory Zero Pages']
    image_type: table
  - path: ../../images/vm-memory-virtual-view-vs-physical-view.png
    product: [vsphere]
    object: [VirtualMachine]
    topic: 'VM memory views'
    image_type: diagram
source:
  document: Knowledge base
  path: Memory > VM > Overview; Contention Metrics; Consumption Metrics; Demand
corrections: []
review_notes: []
status: draft
```

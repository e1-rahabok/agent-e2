# VM: capacity

## Definition
- Capacity of one VM is its sizing. Consumption sizes the VM; waste is read here.
- Used as the capacity step of the VM health check ([`vsphere/object-types/vm/vm-health-check`](vm-health-check.md)).

## Sizing
- CPU: Run, Usage, Demand. Usage includes Turbo; compare with Run before upsizing ([`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../../technology/cpu/metrics/comparisons/consumption-metrics.md)). Oversized → [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md). Asked for more vCPUs → [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../../technology/cpu/decision-tree/vm-needs-more-vcpus.md); Run and Used far apart → [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../../technology/cpu/metrics/comparisons/run-vs-used.md).
- Memory: VM Memory Consumed is the VM's footprint on ESXi, not the Guest OS need ([`vsphere/technology/memory/metrics/virtual-motherboard/consumed`](../../technology/memory/metrics/virtual-motherboard/consumed.md)); size the VM's memory from Guest OS metrics ([`guest-os/system/guest-os-sizing`](../../../guest-os/system/guest-os-sizing.md)).
- Storage: IOPS and throughput ([`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../../technology/storage/metrics/virtual-motherboard/iops.md)). Network: throughput ([`vsphere/technology/network/metrics/virtual-motherboard/throughput`](../../technology/network/metrics/virtual-motherboard/throughput.md)).
- Idle VM: [`vsphere/technology/cpu/metrics/virtual-motherboard/idle-vm`](../../technology/cpu/metrics/virtual-motherboard/idle-vm.md).

## Metadata
```yaml
id: vsphere/object-types/vm/vm-capacity
retriever_guide: how-it-works
scope: vsphere
technology:
- cpu
- memory
- storage
- network
pillar:
- capacity
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
same_name: []
same_meaning: []
related:
- vsphere/object-types/vm/vm-health-check
- vsphere/object-types/vm/vm-performance
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
- vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
- guest-os/system/guest-os-sizing
images:
source:
  document: Knowledge base
  path: Step 4 of the VM health check
corrections: []
review_notes:
status: draft
```

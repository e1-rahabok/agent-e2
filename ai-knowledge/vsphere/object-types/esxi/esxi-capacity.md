# ESXi: capacity

## Definition
- Capacity of one ESXi host has two host-level signals only: the memory state as the leading warning, and a hot host against its cluster.
- Used as the capacity step of the ESXi health check ([`vsphere/object-types/esxi/esxi-health-check`](esxi-health-check.md)).

## Signals
- Memory state: [`vsphere/technology/memory/metrics/host/state`](../../technology/memory/metrics/host/state.md).
- A hot host against its cluster: [`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../../technology/cpu/metrics/cluster/inter-host-imbalance.md).
- CPU headroom of this host → [`vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom`](../../technology/cpu/decision-tree/host-cpu-capacity-headroom.md).
- A host is sized as part of its cluster: [`vsphere/object-types/cluster/cluster-capacity`](../cluster/cluster-capacity.md), its Cluster Consumption and Cluster Risk.

## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-capacity
retriever_guide: how-it-works
scope: vsphere
technology:
- cpu
- memory
pillar:
- capacity
product:
- vsphere
- vcf-operations
object:
- HostSystem
same_name: []
same_meaning: []
related:
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/cluster/cluster-capacity
- vsphere/technology/memory/metrics/host/state
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom
images:
source:
  document: Knowledge base
  path: Step 4 of the ESXi health check
corrections: []
review_notes:
status: draft
```

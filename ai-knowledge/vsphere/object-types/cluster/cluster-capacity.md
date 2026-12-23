# Cluster: capacity

## Definition
- Capacity of one cluster is read in three parts: Cluster Consumption (%) and Cluster Risk (%), the closure decision, and inventory and waste.
- Used as the capacity steps of the cluster health check ([`vsphere/object-types/cluster/cluster-health-check`](cluster-health-check.md)).

## Cluster Consumption and Cluster Risk
- Cluster Consumption: utilization and saturation ([`vsphere/object-types/cluster/models/cluster-consumption`](models/cluster-consumption.md)). Limits: `catalog/thresholds-capacity`, sections `model` and `score`.
- Cluster Risk: highest host, reservation, overcommit, monster VMs; higher is worse ([`vsphere/object-types/cluster/models/cluster-risk`](models/cluster-risk.md)). Limits: `catalog/thresholds-risk`, sections `model` and `score`.
- HA and admission control reserve capacity that utilization does not show ([`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](concepts/admission-control-and-cluster-state.md)). Memory: [`vsphere/technology/memory/metrics/cluster/consumed`](../../technology/memory/metrics/cluster/consumed.md).
- Capacity across products: [`sp5-framework/capacity/capacity-management`](../../../sp5-framework/capacity/README.md).

## Closed for new VMs
- The decision from the KPI and the two models, against the closure rows `closure-*` in `catalog/thresholds-capacity`, section `decisions` → [`vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms`](decision-tree/can-cluster-take-more-vms.md).
- Close for Business gives it every period ([`vsphere/object-types/cluster/models/close-for-business`](models/close-for-business.md)).

## Inventory and waste
- Inventory: hosts, VMs and vCPUs over time, against the plan ([`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md), section Inventory over time).
- Waste, read inside capacity: capacity that can be returned: idle, oversized and unused VMs, snapshots, unmapped space ([`sp5-framework/capacity/reclamation`](../../../sp5-framework/capacity/reclamation.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/idle-vm`](../../technology/cpu/metrics/virtual-motherboard/idle-vm.md)). Oversized VMs → [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md).

## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-capacity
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
- ClusterComputeResource
same_name: []
same_meaning: []
related:
- vsphere/object-types/cluster/cluster-health-check
- vsphere/object-types/esxi/esxi-capacity
- vsphere/object-types/cluster/models/cluster-consumption
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms
- sp5-framework/capacity/reclamation
images:
source:
  document: Knowledge base
  path: Steps 4 to 6 of the cluster health check
corrections: []
review_notes:
status: draft
```

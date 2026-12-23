# vSphere cluster: health check

## Answers
- Is this vSphere cluster healthy? Which metrics matter most on a cluster, in what order: availability, performance, capacity, configuration, efficiency.
- Can it take more VMs: step 6.

## Purpose
- A scheduled or on-demand check of one cluster across every pillar: the what. What a health check is: [`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md). A failed step opens a troubleshooting flow: the why.

## Flow
```mermaid
flowchart TD
  S1[1. Cluster state, HA, availability] --> S2[2. Cluster Performance green?]
  S2 -->|no| T2[Cluster contention flow]
  S2 -->|yes| S3[3. Hosts balanced?]
  T2 --> S3
  S3 --> S4[4. Configuration: resource pools, limits]
  S4 --> S5[5. Cluster Consumption and Cluster Risk]
  S5 --> S6[6. Closed for new VMs?]
  S6 --> S7[7. Inventory and efficiency]
  S2 -->|VMs short in a DRS cluster| T2b["VM starved of resources in a DRS cluster"]
  T2b --> S3
  S6 -.->|decision| D6["Can this cluster take more VMs?"]
  S7 -.->|oversized VMs| D7["Downsizing a large, idle VM"]
  click T2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click T2b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md" "VM starved of resources in a DRS cluster" _blank
  click D6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms.md" "Can this cluster take more VMs?" _blank
  click D7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md" "Downsizing a large, idle VM" _blank
```

## Principle
- The cluster is the sweet spot for monitoring and troubleshooting. Manage at cluster level; drill to hosts and VMs when troubleshooting.
- Cluster metrics are averages, even totals. One suffering VM is hidden. Low cluster utilization does not rule out contention. See [`vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention`](concepts/cluster-utilization-vs-contention.md).
- Two dimensions of performance: depth (the worst VM) and breadth (how many VMs).
- One KPI and two models: Cluster Performance (KPI), Cluster Consumption (capacity model), Cluster Risk (risk model). Read them separately.

## Checks, in order
Order: availability, performance, security, capacity; within each pillar the what before the why ([`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md)).
1. Availability (ClusterComputeResource). Cluster state green or yellow or red, and HA failover capacity met ([`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](concepts/admission-control-and-cluster-state.md)). Cluster and ESXi availability: [`vsphere/object-types/cluster/metrics/availability`](metrics/availability.md). Flows for an availability failure (host down, HA did not restart VMs) are future, after 1.0: state what failed and stop. Otherwise → step 2.
2. Performance: Cluster Performance (%) (ClusterComputeResource). Depth from the worst VM, breadth from the 90th percentile, aggregated directly from VMs ([`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md)). Each sub-metric against its `kpi` row in `catalog/thresholds-performance` (rows with cluster-performance as `kb`); the score colour from the scoring rule ([`sp5-framework/performance/performance-kpi-design`](../../../sp5-framework/performance/performance-kpi-design.md), section Scoring). Green → step 3. Yellow or worse → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md); VMs short of CPU or memory in a DRS cluster → [`vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster`](../vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md). Then → step 3.
3. Performance, balance (ClusterComputeResource). Imbalance between hosts: a hot host causes contention while cluster totals stay low ([`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../../technology/cpu/metrics/cluster/inter-host-imbalance.md)). DRS Score measures execution efficiency (VM happiness), not contention ([`vsphere/object-types/cluster/configuration/drs-migration-levels`](configuration/drs-migration-levels.md)). → step 4.
4. Performance, configuration (ClusterComputeResource). Resource pools and limits first: they cause contention that load does not explain. [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md). Also the drill-down when an earlier step failed: a configuration issue can cause an availability, performance or security problem, and known bugs are mostly configuration (older version, incompatible settings). Features that raise operational complexity (HA, DRS, vSAN, resource pools): [`vsphere/object-types/cluster/concepts/cluster-operations`](concepts/cluster-operations.md). VM operations counts (vMotion, power, reconfigure): [`vsphere/object-types/cluster/metrics/vm-operations`](metrics/vm-operations.md). → step 5.
5. Capacity: Cluster Consumption (%) and Cluster Risk (%) (ClusterComputeResource).
   - Cluster Consumption: utilization and saturation ([`vsphere/object-types/cluster/models/cluster-consumption`](models/cluster-consumption.md)). Limits: `catalog/thresholds-capacity`, sections `model` and `score`.
   - Cluster Risk: highest host, reservation, overcommit, monster VMs; higher is worse ([`vsphere/object-types/cluster/models/cluster-risk`](models/cluster-risk.md)). Limits: `catalog/thresholds-risk`, sections `model` and `score`.
   - HA and admission control reserve capacity that utilization does not show ([`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](concepts/admission-control-and-cluster-state.md)). Memory: [`vsphere/technology/memory/metrics/cluster/consumed`](../../technology/memory/metrics/cluster/consumed.md).
   - Capacity across products: [`sp5-framework/capacity/capacity-management`](../../../sp5-framework/capacity/README.md). → step 6.
6. Closed for new VMs (ClusterComputeResource). The decision from the KPI and the two models, against the closure rows `closure-*` in `catalog/thresholds-capacity`, section `decisions` → [`vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms`](decision-tree/can-cluster-take-more-vms.md). Close for Business gives it every period ([`vsphere/object-types/cluster/models/close-for-business`](models/close-for-business.md)). → step 7.
7. Capacity, inventory and efficiency (ClusterComputeResource, VirtualMachine). Inventory: hosts, VMs and vCPUs over time, against the plan ([`sp5-framework/concepts/health-risk-efficiency`](../../../sp5-framework/concepts/health-risk-efficiency.md), section Inventory over time). Efficiency: Waste that can be returned: idle, oversized and unused VMs, snapshots, unmapped space ([`sp5-framework/capacity/reclamation`](../../../sp5-framework/capacity/reclamation.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/idle-vm`](../../technology/cpu/metrics/virtual-motherboard/idle-vm.md)). Oversized VMs → [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md).
- Not checked in 1.0: security and compliance (future phase).

## Order rationale
- Availability first: a cluster in red state has broken reservations; every later number stands on a broken base.
- Performance before capacity: contention overrides utilization. A cluster that cannot serve its VMs has no capacity left.
- Balance and configuration inside performance: a hot host, a resource pool or a limit explains contention that load does not.
- Efficiency last: work done when there is no problem and no risk.

## Interpretation
- Present health, risk and efficiency are read separately, never as one score.
- Cluster Performance red with low Cluster Consumption → contention from imbalance, limits, resource pools or storage; not from load. Step 5, then the cluster flow.
- Cluster Risk red alone does not close the cluster: it is a leading indicator.

## Misconceptions
- "Cluster CPU at 40%, so no VM waits" → check worst VM Ready and the share of VMs with Ready.
- "Few VMs affected, so the cluster is fine" → depth matters: one VM can be badly hit.
- "Average the VM KPIs to get the cluster KPI" → aggregate from VMs by worst and 90th percentile.
- "DRS Score 80%+ means no contention" → DRS Score measures execution efficiency (VM happiness), not contention; read VM Performance (%).
- "Cluster Risk is a KPI" → it is a risk model; the only cluster KPI is Cluster Performance.

## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-health-check
retriever_guide: health-check
scope: vsphere
technology:
- cpu
- memory
- storage
- network
pillar:
- availability
- performance
- capacity
- value
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
internal_derive:
- sp5-framework/concepts/health-risk-efficiency
- vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/cluster/models/cluster-consumption
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/models/close-for-business
- vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- sp5-framework/concepts/health-check
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- vsphere/object-types/cluster/metrics/availability
- sp5-framework/performance/performance-kpi-design
- vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/object-types/cluster/concepts/cluster-operations
- vsphere/object-types/cluster/metrics/vm-operations
- vsphere/technology/memory/metrics/cluster/consumed
- sp5-framework/capacity/capacity-management
- sp5-framework/capacity/reclamation
- vsphere/technology/cpu/metrics/virtual-motherboard/idle-vm
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
related:
- sp5-framework/concepts/health-check
- vsphere/object-types/vm/vm-health-check
- vsphere/object-types/esxi/esxi-health-check
- sp5-framework/capacity/capacity-management
- sp5-framework/capacity/reclamation
source:
  document: Knowledge base; vSphere 9.1 documentation
  path: Linked files in each step
corrections: []
review_notes:
- "Definition, first line: 'scheduled or on-demand check'. The author said the health check is not on-demand (2026-12-22); the on-request clause of sp5-framework/concepts/health-check is open for the author. Change this line with it."
status: draft
```

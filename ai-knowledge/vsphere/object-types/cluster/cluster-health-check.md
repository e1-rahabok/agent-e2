# vSphere cluster: health check

## Answers
- Is this vSphere cluster healthy? Which metrics matter most on a cluster, in what order: availability, performance, capacity, configuration.
- Can it take more VMs: step 6.

## Purpose
- A scheduled or on-demand check of one cluster across every pillar: the what. What a health check is: [`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md). A failed step opens a troubleshooting flow: the why.

## Flow
```mermaid
flowchart TD
  S1[1. Availability Check] --> S2[2. Performance Check]
  S2 -->|no| T2[Cluster contention flow]
  S2 -->|yes| S3[3. Security and Compliance Check]
  T2 --> S3
  S3 --> S4[4. Capacity Check]
  S4 --> S5[5. Closed for new VMs?]
  S5 --> S6[6. Inventory and waste]
  S6 --> S7[7. Configuration Check]
  S2 -->|VMs short in a DRS cluster| T2b["VM starved of resources in a DRS cluster"]
  T2b --> S3
  S5 -.->|decision| D5["Can this cluster take more VMs?"]
  S6 -.->|oversized VMs| D6["Downsizing a large, idle VM"]
  click T2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click T2b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md" "VM starved of resources in a DRS cluster" _blank
  click D5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms.md" "Can this cluster take more VMs?" _blank
  click D6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md" "Downsizing a large, idle VM" _blank
```

## Principle
- The cluster is the sweet spot for monitoring and troubleshooting. Manage at cluster level; drill to hosts and VMs when troubleshooting.
- Cluster metrics are averages, even totals. One suffering VM is hidden. Low cluster utilization does not rule out contention. See [`vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention`](concepts/cluster-utilization-vs-contention.md).
- Two dimensions of performance: depth (the worst VM) and breadth (how many VMs).
- One KPI and two models: Cluster Performance (KPI), Cluster Consumption (capacity model), Cluster Risk (risk model). Read them separately.

## Checks, in order
Order: availability, performance, security and compliance, capacity, configuration; within each pillar the what before the why ([`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md)).
1. Availability (ClusterComputeResource). Read it in [`vsphere/object-types/cluster/cluster-availability`](cluster-availability.md). → step 2.
2. Performance: Cluster Performance (%) (ClusterComputeResource). Depth from the worst VM, breadth from the 90th percentile, aggregated directly from VMs ([`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md)). Each sub-metric against its `kpi` row in `catalog/thresholds-performance` (rows with cluster-performance as `kb`); the score colour from the scoring rule ([`sp5-framework/performance/performance-kpi-design`](../../../sp5-framework/performance/performance-kpi-design.md), section Scoring). Green → step 3. Yellow or worse → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md); VMs short of CPU or memory in a DRS cluster → [`vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster`](../vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md). Then read the balance between hosts in the reading order of that file (section Reading order when the score is not green). → step 3.
3. Security and compliance (ClusterComputeResource). Future, after 1.0. State what was not checked. → step 4.
4. Capacity: Cluster Consumption (%) and Cluster Risk (%) (ClusterComputeResource). Read them in [`vsphere/object-types/cluster/cluster-capacity`](cluster-capacity.md), section Cluster Consumption and Cluster Risk. → step 5.
5. Closed for new VMs (ClusterComputeResource). Read the decision in [`vsphere/object-types/cluster/cluster-capacity`](cluster-capacity.md), section Closed for new VMs → [`vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms`](decision-tree/can-cluster-take-more-vms.md). → step 6.
6. Capacity, inventory and waste (ClusterComputeResource, VirtualMachine). Read them in [`vsphere/object-types/cluster/cluster-capacity`](cluster-capacity.md), section Inventory and waste. Oversized VMs → [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md). → step 7.
7. Configuration (ClusterComputeResource). Resource pools and limits first: they cause contention that load does not explain. [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md). The minor items the first four checks do not cover. Also read it when an earlier step failed: a configuration issue can cause an availability, performance or security problem, and known bugs are mostly configuration (older version, incompatible settings). Features that raise operational complexity (HA, DRS, vSAN, resource pools): [`vsphere/object-types/cluster/concepts/cluster-operations`](concepts/cluster-operations.md). VM operations counts (vMotion, power, reconfigure): [`vsphere/object-types/cluster/metrics/vm-operations`](metrics/vm-operations.md).

## Order rationale
- Availability first: a cluster in red state has broken reservations; every later number stands on a broken base.
- Performance before capacity: contention overrides utilization. A cluster that cannot serve its VMs has no capacity left.
- Balance and configuration inside performance: a hot host, a resource pool or a limit explains contention that load does not.
- Waste last: capacity that can be returned is read when there is no problem and no risk.

## Interpretation
- Present health and future health are read separately, never as one score.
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
- sp5-framework/concepts/health-check
- vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/cluster/models/cluster-consumption
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/models/close-for-business
- vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/cluster/configuration/cluster-configuration-review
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
- vsphere/object-types/cluster/cluster-availability
- vsphere/object-types/cluster/cluster-capacity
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

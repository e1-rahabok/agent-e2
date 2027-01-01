# vSphere cluster: health check

## Answers
- Is this vSphere cluster healthy? Which metrics matter most on a cluster, in what order: availability, performance, capacity, configuration.
- Can it take more VMs: step 4.

## Purpose
- A scheduled or on-demand check of one cluster across every pillar: the what. What a health check is: [`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md). A failed step opens a troubleshooting flow: the why.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S1[1. Availability Check] --> S2[2. Performance Check]
  S2 --> S3[3. Security and Compliance Check]
  S3 --> S4[4. Capacity Check]
  S4 --> S5[5. Configuration Check]
  S2 --> P2(["Details: Cluster performance health check"])
  S2 --> T2b(["Details: Cluster is slow"])
  S4 --> D5(["Details: Can this cluster take more VMs?"])
  S4 --> D6(["Details: Downsizing a large, idle VM"])
  click P2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-performance-health-check.md" "Cluster: performance health check" _blank
  click T2b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click D5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms.md" "Can this cluster take more VMs?" _blank
  click D6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md" "Downsizing a large, idle VM" _blank
  class P2,T2b,D5,D6 detail
```

## Principle
- The cluster is the sweet spot for monitoring and troubleshooting. Manage at cluster level; drill to hosts and VMs when troubleshooting.
- Cluster metrics are averages, even totals. One suffering VM is hidden. Low cluster utilization does not rule out contention. See [`vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention`](concepts/cluster-utilization-vs-contention.md).
- Two dimensions of performance: depth (the worst VM) and breadth (how many VMs).
- One KPI and two models: Cluster Performance (KPI), Cluster Consumption (capacity model), Cluster Risk (risk model). Read them separately.

## Checks, in order
Order: availability, performance, security and compliance, capacity, configuration; within each pillar the what before the why. Read the present health and the future health separately, never as one score ([`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md)). A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it.
1. Availability (ClusterComputeResource). Read it in [`vsphere/object-types/cluster/cluster-availability`](cluster-availability.md). → step 2.
2. Performance (ClusterComputeResource). Run the performance health check → [`vsphere/object-types/cluster/cluster-performance-health-check`](cluster-performance-health-check.md). It opens the cluster slow flow when it finds a problem. → step 3.
   - Cluster Performance (%) has the depth from the worst VM and the breadth from the 90th percentile, aggregated directly from VMs ([`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md)).
   - If Cluster Performance (%) is red and Cluster Consumption (%) is low, the contention comes from imbalance, limits, resource pools or storage, and not from load. Read step 5, then the cluster slow flow.
   - If VMs are short of CPU or memory in a DRS cluster, open the flow → [`vsphere/object-types/cluster/cluster-slow`](cluster-slow.md).
3. Security and compliance (ClusterComputeResource). Future, after 1.0. State what was not checked. → step 4.
4. Capacity (ClusterComputeResource, VirtualMachine). Read it in [`vsphere/object-types/cluster/cluster-capacity`](cluster-capacity.md), in three parts. → step 5.
   - Read Cluster Consumption (%) and Cluster Risk (%). A red risk alone does not close the cluster, because it is a leading indicator.
   - If the question is whether the cluster can take new VMs, open the tree → [`vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms`](decision-tree/can-cluster-take-more-vms.md).
   - If there is no problem and no risk, read the inventory and the waste last. For an oversized VM, open the tree → [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../technology/cpu/decision-tree/oversized-vm-downsizing.md).
5. Configuration (ClusterComputeResource). Compare the cluster with [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md).
   - Read the resource pools and the limits first: they cause contention that load does not explain.
   - Then read the items that the first four checks do not cover. Step 2 reads the settings that affect performance, such as the DRS settings and the EVC mode.
   - If an item differs from that file with no recorded reason, it is a finding. Advise the VMware admin to correct it.
   - Read the file also when an earlier step failed: a configuration issue can cause an availability or security problem, and known bugs are mostly configuration (older version, incompatible settings).
   - For the features that raise operational complexity (HA, DRS, vSAN, resource pools), see [`vsphere/object-types/cluster/concepts/cluster-operations`](concepts/cluster-operations.md). For the counts of the VM operations (vMotion, power, reconfigure), see [`vsphere/object-types/cluster/metrics/vm-operations`](metrics/vm-operations.md).

## Misconceptions
- "Cluster CPU at 40%, so no VM waits" → check worst VM Ready and the share of VMs with Ready.
- "Few VMs affected, so the cluster is fine" → depth matters: one VM can be badly hit.
- "DRS Score 80%+ means no contention" → DRS Score measures execution efficiency (VM happiness), not contention; read VM Performance (%).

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
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/object-types/cluster/concepts/cluster-operations
- vsphere/object-types/cluster/metrics/vm-operations
- vsphere/technology/memory/metrics/cluster/consumed
- sp5-framework/capacity/capacity-management
- sp5-framework/capacity/reclamation
- vsphere/technology/cpu/metrics/virtual-motherboard/idle-vm
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
- vsphere/object-types/cluster/cluster-performance-health-check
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

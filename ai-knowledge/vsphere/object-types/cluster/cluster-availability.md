# Cluster: availability

## Definition
- Availability of one cluster: the cluster state (green, yellow or red) and whether HA failover capacity is met ([`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](concepts/admission-control-and-cluster-state.md)).
- Cluster and ESXi availability metrics: [`vsphere/object-types/cluster/metrics/availability`](metrics/availability.md).
- The flows for an availability failure (host down, HA did not restart VMs) are future, after 1.0: state what failed and stop.
- Used as step 1 of the cluster health check ([`vsphere/object-types/cluster/cluster-health-check`](cluster-health-check.md)).

## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-availability
retriever_guide: how-it-works
scope: vsphere
technology:
- system
pillar:
- availability
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
same_name: []
same_meaning: []
related:
- vsphere/object-types/cluster/cluster-health-check
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/cluster/metrics/availability
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
images:
source:
  document: Knowledge base
  path: Step 1 of the cluster health check
corrections: []
review_notes:
status: draft
```

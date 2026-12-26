# Cluster and ESXi availability metrics

## Two kinds of availability
| Metric | Meaning |
|---|---|
| Operational availability (%) | Primary. Reflects operations maturity. A host can have perfect hardware but be in maintenance mode, quarantine or disconnected. |
| Hardware availability (%) | Redundant components (power, NICs, fans, memory) let a host keep running through component failures. Causes: manufacturing batch, heat, wear (finite SSD writes). |

- Relevance for operations: availability reporting of the infrastructure and operations maturity (hosts left in maintenance, disconnected or quarantined); not a performance or capacity counter.

## ESXi operational availability (%)
| State | Score |
|---|---|
| Powered off | 0% |
| Powered on | 25% |
| + not in maintenance mode | +25% |
| + not in quarantine | +25% |
| + connected to vCenter | +25% |

- Calculation: 0% when the host is not powered on. Otherwise 25% × the number of conditions met, 1 to 4. The other three conditions count only on a powered-on host: a powered-off host can run no VM, and its properties can still hold their last values, such as connected.
![ESXi operational availability states](../images/esxi-operational-availability-scoring-states.png)

## Restarts: sys.uptime
- vCenter stores `sys.uptime` on every VM and ESXi host at level 1: seconds since the last start, rollup latest.
- Uptime falls back toward 0 at every restart. A drop between two samples marks a reboot or power cycle, even when the object was down for less than one sample.
- The VM counter restarts with the VM (power cycle, reset, HA restart). A Guest OS reboot without a VM power cycle is a Guest OS event; a restart of the Guest OS requested through vSphere is counted in `vmop.numRebootGuest` ([`vsphere/object-types/cluster/metrics/vm-operations`](vm-operations.md)).
- The Guest OS has its own uptime counter on the VM: `sys.osUptime`, seconds since the last Guest OS boot, statistics level 4, so it keeps no history at the default level. `sys.uptime` counts since the last system startup (vSphere API 9.1, system counters).

## Cluster availability
- Not the average of hosts: HA matters.

| Metric | Rule |
|---|---|
| Operational availability (%) | Considers HA: N+1 reports 100% with 1 host unavailable (ignore the worst host, average the rest). Ignores hardware issues. |
| Actual availability (%) | Reality: a down is a down. Per host: average of operational and hardware availability (not the lowest). Cluster: average of all hosts, no HA. |

- Limitation, planned downtime: the operational availability metric of a cluster or an ESXi host counts approved planned downtime, because VCF Operations has no input for the approved start and end times. A host in maintenance mode loses 25% even when the change was approved. With N+1, one such host does not lower the cluster score, because the worst host is ignored.
- Capped at 100%. Uncapped, a small N+1 cluster could exceed a large N+2 cluster (a 2-node cluster would show 200%). The cap allows averaging and needs no explanation.
- Operational availability should be near 100%. 99.9% in a month signals operations to improve.
- Actual availability is likely lower.
- In VM-as-a-service, a cluster is internal: no official SLA.
![Cluster availability with HA](../images/cluster-operational-availability-with-ha.png)

## Roll-up (Datacenter, vCenter, vSphere World)
| Roll-up | Use |
|---|---|
| Average of cluster operational availability | Should be high except during large upgrade windows. |
| Worst cluster operational availability | Practical with a few dozen clusters. |
| Count of clusters below 100% | Best with hundreds of clusters. |

## Misconceptions
- "Cluster availability = average host availability" → HA changes it: with N+1, one host down still leaves the cluster able to run every VM, so operational availability ignores the worst host and averages the rest.
- "Operational availability of the cluster dropped, so there was an unplanned outage" → the metric in VCF Operations also counts approved maintenance. Compare the time of the drop with the change records.
- "VM uptime fell to 0, so the VM was powered off" → `sys.uptime` also restarts at a reset or an HA restart; a Guest OS reboot alone does not reset it. Check the VM events and `vmop` counts for which one happened.

## Metadata
```yaml
id: vsphere/object-types/cluster/metrics/availability
retriever_guide: metric-meaning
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
- HostSystem
metric_class: context
internal_derive:
- sp5-framework/concepts/sla-metrics
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
same_name: []
same_meaning: []
related:
- vsphere/object-types/cluster/metrics/vm-operations
- sp5-framework/capacity/supply
- vsphere/object-types/cluster/concepts/cluster-operations
images:
  - path: ../images/esxi-operational-availability-scoring-states.png
    product: [vcf-operations]
    object: [HostSystem]
    metric: ['ESXi Operational Availability']
    image_type: table
  - path: ../images/cluster-operational-availability-with-ha.png
    product: [vcf-operations]
    object: [ClusterComputeResource]
    metric: ['Cluster Operational Availability']
    image_type: diagram
source:
  document: Knowledge base; vSphere Web Services API 9.1 reference, system counters (sys.uptime, sys.osUptime)
  path: Provider Objects > Other Metrics > Availability
corrections: []
review_notes: []
status: draft
```

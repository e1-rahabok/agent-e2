# Cluster Memory slow

## Symptom
- Many VMs of one cluster wait for memory, or the memory rows of Cluster Performance (%) are yellow or worse.
- A past slow period: at the default statistics level, vCenter keeps the history of the swap-in rate and the balloon only. The other memory counters are level 2: read them in VCF Operations, or raise the level.
- Started from the Memory slow step of [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), from step 2.1 or step 3.5 of [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md), or from step 2.1 or step 3.5 of [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
- A cluster is a set of ESXi hosts and is not performing when its VMs wait for memory, the same definition as a host ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). It has no memory wait of its own: it is the wait of its VMs. The cause is a hot host, a cluster out of memory, or VMs that DRS cannot move.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Worst and 90th percentile VM memory latency"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Cluster-wide memory against usable capacity"]
    S22["2.2 DRS settings and rules"]
    S23["2.3 VMs that DRS cannot move"]
    S24["2.4 Reservations across the cluster"]
    S25["2.5 Memory size of the hosts"]
    S26["2.6 Memory tiering on some hosts only"]
    S27["2.7 Swap file location of the hosts"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27
  S11 -->|not green, or a guest pages under a balloon| S111["1.1.1 What the slow VMs share, and the worst host"]
  S111 -->|one host| TE(["Next object: ESXi Memory slow"])
  S111 -->|one pool| TR(["Next object: Resource pool Memory slow"])
  S111 -->|several hosts reclaim, or one host while others have free memory| Cause
  S26 -->|tiered host with NVMe wait| TT(["Details: Is memory tiering slowing this host?"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click TR "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click TT "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  class TE,TR,TT detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 1.1.1 follows 1.1 only. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Problem

1.1 Worst and 90th percentile VM memory latency (ClusterComputeResource).
   - Read VM Memory Latency and, on tiered hosts, NVMe wait of all the VMs of the cluster.
   - For the depth, compare the sum of the worst VM with the row `ClusterComputeResource/Worst VM Memory Latency`.
   - For the breadth, compare the 90th percentile with the row `ClusterComputeResource/90th Percentile VM Memory Latency`. This limit is lower than the depth limit.
   - If VMs are ballooned, read the guest page-in of the VMs with the largest balloon, as in step 3.1 of [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md).
   - If both rows are green and no guest pages in because of a balloon, stop: the cluster is not the cause.
   - Otherwise write down the worst VMs. → step 1.1.1.

1.1.1 What the slow VMs share, and the worst host (ClusterComputeResource, HostSystem).
   - Do this step only when Worst and 90th percentile VM memory latency is not green, or a guest pages in because of a balloon.
   - Read the rows `ClusterComputeResource/Worst ESXi Memory Ballooned` and `ClusterComputeResource/Worst ESXi Memory Zip Swap` of `catalog/thresholds-risk`.
   - If one of them is not green, at least one host holds memory that it took from its VMs. Name that host. These are amounts, which can be from the past: the ESXi Memory State shows if the host takes memory now.
   - Read ESXi Memory State of each host in the slow period. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md).
   - If the slow VMs are on one host, → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md). If that host reclaims and others have free memory, also do phase 2: it finds why DRS leaves the host full.
   - If the slow VMs are in one resource pool, on several hosts that have free memory, → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
   - If only one VM is slow, open the flow [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md).
   - If several hosts reclaim memory, or one host reclaims memory while other hosts have free memory, → phase 2.
   - If VMs wait and every host is High or Clear, read [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section Reading the state of a slow period. A limit on several VMs of one pool: the pool flow. A limit on single VMs: the VM flow. NVMe wait on tiered hosts: [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md).

### 2. Cause
Do this phase only when What the slow VMs share, and the worst host shows that several hosts reclaim memory, or that one host does while other hosts have free memory. Do all the steps, also when one of them finds a cause.

2.1 Cluster-wide memory against usable capacity (ClusterComputeResource).
   - Read the rows `ClusterComputeResource/Cluster-wide ESXi Memory Consumed`, `ClusterComputeResource/Cluster-wide ESXi Memory Ballooned` and `ClusterComputeResource/Cluster-wide ESXi Memory Zip Swap` of `catalog/thresholds-capacity`. See [`vsphere/object-types/cluster/models/cluster-consumption`](../../object-types/cluster/models/cluster-consumption.md).
   - The usable capacity is the total capacity minus the capacity that HA and the buffer keep for a host failure.
   - Consumed near the capacity is no shortage by itself: idle pages stay in Consumed. The cluster has no room only when several hosts are Soft or worse. Ballooned and swapped memory at 0 on every host means that the cluster is not short.
   - If there is no room, the capacity is the cause. Advise the VMware admin to add memory or hosts, or to reduce VMs. Ask if a host failed: it takes its memory away, and its return ends the shortage. Reducing a VM size needs a power-off. A new host helps after DRS has moved VMs to it.
   - If there is room and VMs wait, the capacity is not the cause. Either DRS leaves a hot host hot (steps 2.2 and 2.3), or a limit holds the VMs (step 1.1.1).

2.2 DRS settings and rules (ClusterComputeResource).
   - Read the pending DRS recommendations and faults first. They show that DRS wants to move a VM and does not.
   - Read the automation level and the migration threshold. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../object-types/cluster/configuration/drs-migration-levels.md). Read the VM and host rules that hold VMs in place.
   - If one host reclaims memory, other hosts have free memory, and DRS does not move VMs, the cause is in this step or in the step VMs that DRS cannot move.
   - If the cluster is uneven and no VM waits, no action is necessary. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../object-types/cluster/concepts/drs-overview.md).
   - If this step finds the cause, advise the VMware admin to apply the recommendations, to set the automation level to fully automated, or to relax the rule. It works at the next DRS run, once a minute. Each vMotion costs CPU and network for a short time.

2.3 VMs that DRS cannot move (VirtualMachine).
   - Read which VMs of the full host have one of these: an override set to Manual or Disabled, a passthrough device, a reservation too large for any other host, or a size that fits on no other host. Each one is a possible cause.
   - For the size, read the row `ClusterComputeResource/Highest Memory Monster VM to Host Ratio` of `catalog/thresholds-risk`. See [`vsphere/object-types/cluster/models/cluster-risk`](../../object-types/cluster/models/cluster-risk.md), section Monster VM.
   - The full list of blockers: [`vsphere/object-types/cluster/concepts/drs-overview`](../../object-types/cluster/concepts/drs-overview.md), section DRS blockers.
   - If an override is the cause, advise the VMware admin to remove it. For the other three, the advice is to move the other VMs away by hand.
   - If no VM has one of them, this step is not the cause.

2.4 Reservations across the cluster (ClusterComputeResource).
   - Read the row `ClusterComputeResource/Highest ESXi Memory Reservation` of `catalog/thresholds-risk`. See [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../object-types/cluster/concepts/admission-control-and-cluster-state.md).
   - Reserved memory that a VM touched cannot be reclaimed, so the other VMs give all the pages. Reservations that fully commit a host or the cluster can stop DRS from moving VMs.
   - Compare the reservation of each VM that should move with the unreserved memory of the peers. If no peer has enough, the reservations block the move.
   - If this step finds the cause, advise the VMware admin to lower the reservations that exceed the active working set of their VM.
   - If a peer has enough unreserved memory for each VM, the reservations do not block the move. They can still make the other VMs of the full host give all the pages.

2.5 Memory size of the hosts (HostSystem).
   - Compare the memory size of each host with its peers, beside its state. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../object-types/cluster/concepts/drs-overview.md), section Host homogeneity.
   - If the host that reclaims has less memory than its peers, the size is part of the cause. Advise the VMware admin to move large VMs to larger hosts now, and to make the hosts equal at the next hardware change.
   - If the hosts have the same size, this step is not the cause.

2.6 Memory tiering on some hosts only (HostSystem).
   - Read on each host if memory tiering is on. See [`vsphere/technology/memory/concepts/memory-tiering`](concepts/memory-tiering.md).
   - Compare the NVMe wait of the VMs between the hosts. VM Memory Latency leaves out NVMe fetches, so the same VM can wait on a tiered host and look well by Latency.
   - If the cluster is mixed, read the CPU use of the hosts without tiering. Above 75%, it lowers the efficiency of tiering.
   - For each tiered host whose VMs wait, → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md).
   - If no VM of a tiered host waits on NVMe, tiering is not the cause.

2.7 Swap file location of the hosts (HostSystem, Datastore).
   - Do this step only when a host has swap-in.
   - Compare the datastore where each host keeps the swap files of its VMs, and its latency. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - If one host uses a slower datastore, each swap-in on that host takes longer. Advise the VMware admin to use the same class of datastore on every host. The change applies at the next power-on, or at a vMotion to a host with another location.
   - If every host uses the same class of datastore, the swap file location is not a difference between the hosts.

Return to the parent flow: [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), the Cluster slow flow. Continue there at What the affected VMs share, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Metadata
```yaml
id: vsphere/technology/memory/cluster-memory-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- memory
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
internal_derive:
- vsphere/object-types/cluster/cluster-slow
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/memory/resource-pool-memory-slow
- vsphere/technology/memory/metrics/host/state
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/cluster/models/cluster-consumption
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/object-types/cluster/concepts/drs-overview
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- vsphere/technology/memory/concepts/memory-tiering
- vsphere/technology/memory/concepts/memory-limit
- vsphere/technology/memory/configuration/host-level-swapping
- vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
- guest-os/memory/guest-os-memory-pressure
related:
- vsphere/object-types/cluster/cluster-performance
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB articles listed in the source note
  path: 'project/sources/technology-slow-flows.md > Memory: causes at the cluster; vSphere 9.1 documentation (pp. 1825, 1900)'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.7 is Claude''s judgment, after the pattern of Cluster CPU slow; no source gives an order. The steps are independent, so the order is only for a person who does one at a time.'
- 'To check: Section ''Checks'', step 2.3 (VM overrides) comes from a search summary of Broadcom KB 398210, not read in full (https://knowledge.broadcom.com/external/article/398210).'
status: draft
```

# Cluster Memory slow

## Symptom
- Many VMs of one cluster wait for memory, or the memory rows of Cluster Performance (%) are yellow or worse.
- Started from the Memory slow step of [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), or from the cluster step of [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md) or [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
- A cluster is a set of ESXi hosts and is not performing when its VMs wait for memory, the same definition as a host ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). It has no memory wait of its own: it is the wait of its VMs. The cause is a hot host, a cluster out of memory, or VMs that DRS cannot move.

## Flow
```mermaid
flowchart TD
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
  S11 -->|not green| S111["1.1.1 What the slow VMs share, and the worst host"]
  S111 -->|one host| TE["ESXi Memory slow"]
  S111 -->|one pool| TR["Resource pool Memory slow"]
  S111 -->|several hosts reclaim, or one host while others have free memory| Cause
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click TR "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 1.1.1 follows 1.1 only.

### 1. Problem

1.1 Worst and 90th percentile VM memory latency (ClusterComputeResource).
   - Read VM Memory Latency of all the VMs of the cluster.
   - For the depth, compare the worst VM with the row `ClusterComputeResource/Worst VM Memory Latency`.
   - For the breadth, compare the 90th percentile with the row `ClusterComputeResource/90th Percentile VM Memory Latency`. This limit is lower than the depth limit.
   - If both rows are green, stop: the cluster is not the cause.
   - If one or both rows are not green, write down the worst VMs. → step 1.1.1.

1.1.1 What the slow VMs share, and the worst host (ClusterComputeResource, HostSystem).
   - Do this step only when Worst and 90th percentile VM memory latency is not green.
   - Read the rows `ClusterComputeResource/Worst ESXi Memory Ballooned` and `ClusterComputeResource/Worst ESXi Memory Zip Swap` of `catalog/thresholds-risk`.
   - Read ESXi Memory State of each host. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md).
   - If the slow VMs are on one host, open the flow → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).
   - If the slow VMs are in one resource pool, on several hosts that have free memory, open the flow → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
   - If only one VM is slow, open the flow [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md).
   - If several hosts reclaim memory, or one host reclaims memory while other hosts have free memory, → phase 2.

### 2. Cause
Do this phase only when What the slow VMs share, and the worst host shows that several hosts reclaim memory, or that one host does while other hosts have free memory. Do all the steps, also when one of them finds a cause.

2.1 Cluster-wide memory against usable capacity (ClusterComputeResource).
   - Read the rows `ClusterComputeResource/Cluster-wide ESXi Memory Consumed`, `ClusterComputeResource/Cluster-wide ESXi Memory Ballooned` and `ClusterComputeResource/Cluster-wide ESXi Memory Zip Swap` of `catalog/thresholds-capacity`. See [`vsphere/object-types/cluster/models/cluster-consumption`](../../object-types/cluster/models/cluster-consumption.md).
   - The usable capacity is the total capacity minus the capacity that HA and the buffer keep for a host failure.
   - If the cluster has no room, it needs more memory or fewer VMs. A host that failed also takes its memory away.
   - If the cluster has room and VMs wait, the cause is a hot host that DRS leaves hot.

2.2 DRS settings and rules (ClusterComputeResource).
   - Read the automation level and the migration threshold. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../object-types/cluster/configuration/drs-migration-levels.md).
   - Read the VM and host rules that hold VMs in place.
   - If one host reclaims memory, other hosts have free memory, and DRS does not move VMs, the cause is in this step or in the step VMs that DRS cannot move.
   - If the cluster is uneven and no VM waits, no action is necessary. Reason: DRS works for the DRS Score of the VMs, and an even spread of memory is not its goal. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../object-types/cluster/concepts/drs-overview.md).

2.3 VMs that DRS cannot move (VirtualMachine).
   - Find the VMs that have one of these: an override set to Manual or Disabled, a passthrough device, a reservation too large for any other host, or a size that fits on no other host.
   - For the size, read the row `ClusterComputeResource/Highest Memory Monster VM to Host Ratio` of `catalog/thresholds-risk`. See [`vsphere/object-types/cluster/models/cluster-risk`](../../object-types/cluster/models/cluster-risk.md), section Monster VM.

2.4 Reservations across the cluster (ClusterComputeResource).
   - Read the row `ClusterComputeResource/Highest ESXi Memory Reservation` of `catalog/thresholds-risk`.
   - Reason: no other VM can use reserved memory. When hosts are fully reserved, DRS has no place to move a VM to. See [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../object-types/cluster/concepts/admission-control-and-cluster-state.md).

2.5 Memory size of the hosts (HostSystem).
   - Compare the memory size of each host with its peers.
   - Reason: the same VMs take a larger part of a smaller host, so the smaller host reclaims memory first. A large VM also fits on fewer hosts.

2.6 Memory tiering on some hosts only (HostSystem).
   - Find out which hosts have memory tiering. See [`vsphere/technology/memory/concepts/memory-tiering`](concepts/memory-tiering.md).
   - If only some hosts have it, the same VM waits on one host and runs well on another.
   - A host with memory tiering can look better than it is. Reason: VM Memory Latency does not count the fetch from NVMe.

2.7 Swap file location of the hosts (HostSystem, Datastore).
   - Compare the datastore where each host keeps the swap files of its VMs. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - If a host keeps them on a slower datastore than its peers, each swap-in on that host is a longer wait.

Return to the parent flow: [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), the Cluster slow flow. Continue there at What the affected VMs share, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- The VMs' wait first, because it scores the cluster.
- What the slow VMs share next: one pool or one VM ends this flow early, and one host opens its own flow.
- The steps of phase 2 do not depend on each other. A person who does one step at a time reads capacity before DRS: DRS cannot balance memory that the cluster does not have.
- The settings of DRS, then the VMs it cannot move, then the reservations that leave it no room.
- That person reads the host differences last, because they are the slowest to change.

## Interpretation
- One host reclaims, the others are in the High State: a hot host that DRS leaves hot.
- Several hosts reclaim and the cluster is out of usable memory: capacity.
- VMs wait and no host reclaims: a limit on the VM or on its pool.
- Hosts differ in Consumed and no VM waits: no problem to fix.

## Misconceptions
- "Memory is uneven across hosts, so DRS is broken" → DRS works for the VMs' efficiency. Uneven memory with no wait is normal.
- "The cluster has free memory, so no VM waits" → one hot host, or a limit, hides in the cluster total.
- "The average memory latency of the cluster is low" → read the worst VM and the 90th percentile.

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
- vsphere/technology/memory/configuration/host-level-swapping
- vsphere/architecture/log-files
related:
- vsphere/object-types/cluster/cluster-performance
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB articles listed in the source note
  path: 'project/sources/technology-slow-flows.md > Memory: causes at the cluster; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.7 is Claude''s judgment, after the pattern of Cluster CPU slow; no source gives an order. The steps are independent, so the order is only for a person who does one at a time.'
- 'To check: Section ''Checks'', step 2.3 (VM overrides) comes from a search summary of Broadcom KB 398210, not read in full (https://knowledge.broadcom.com/external/article/398210).'
status: draft
```

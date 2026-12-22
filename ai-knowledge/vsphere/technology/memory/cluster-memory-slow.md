# Cluster Memory slow

## Symptom
- Many VMs of one cluster wait for memory, or the memory rows of Cluster Performance (%) are yellow or worse.
- Started from the Memory slow step of [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), or from the cluster step of [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md) or [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
- A cluster has no memory wait of its own: it is the wait of its VMs. The cause is a hot host, a cluster out of memory, or VMs that DRS cannot move.

## Flow
```mermaid
flowchart TD
  S1[1. Worst and 90th percentile VM memory latency] -->|green| E1[Stop: the cluster is not the cause]
  S1 -->|not green| S2[2. What the slow VMs share, and the worst host]
  S2 -.->|one host| TE[ESXi Memory slow]
  S2 -.->|one pool| TR[Resource pool Memory slow]
  S2 -.->|one VM| TV[VM Memory slow]
  S2 --> S3[3. Cluster-wide memory against usable capacity]
  S3 --> S4[4. DRS settings and rules]
  S4 --> S5[5. VMs that DRS cannot move]
  S5 --> S6[6. Reservations across the cluster]
  S6 --> S7[7. Memory size of the hosts]
  S7 --> S8[8. Memory tiering on some hosts only]
  S8 --> S9[9. Swap file location of the hosts]
  S9 --> S10[10. vCenter events]
  S10 --> S11[11. Logs of vCenter and the hosts]
  S11 --> S12[12. Broadcom KB articles]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click TR "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
```

## Checks, in order
1. Worst and 90th percentile VM memory latency (ClusterComputeResource). Read VM Memory Latency among all the VMs of the cluster. Depth: row `ClusterComputeResource/Worst VM Memory Latency`. Breadth: row `ClusterComputeResource/90th Percentile VM Memory Latency`, whose limit is lower. Both rows green → stop: the cluster is not the cause. Otherwise note the worst VMs → step 2.
2. What the slow VMs share, and the worst host (ClusterComputeResource, HostSystem). Read the rows `ClusterComputeResource/Worst ESXi Memory Ballooned` and `ClusterComputeResource/Worst ESXi Memory Zip Swap` of `catalog/thresholds-risk`, and ESXi Memory State of each host ([`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md)). The slow VMs sit on one host → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md). They sit in one resource pool, on several hosts with free memory → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md). One VM only → [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md). Several hosts reclaim → step 3.
3. Cluster-wide memory against usable capacity (ClusterComputeResource). Read the rows `ClusterComputeResource/Cluster-wide ESXi Memory Consumed`, `ClusterComputeResource/Cluster-wide ESXi Memory Ballooned` and `ClusterComputeResource/Cluster-wide ESXi Memory Zip Swap` of `catalog/thresholds-capacity` ([`vsphere/object-types/cluster/models/cluster-consumption`](../../object-types/cluster/models/cluster-consumption.md)). Usable capacity is the total less what HA and the buffer keep for a host failure. Out of room: the cluster needs memory, or fewer VMs. A failed host also takes its memory away. Room left, and VMs that wait: the cause is a hot host that DRS leaves hot. → step 4.
4. DRS settings and rules (ClusterComputeResource). The automation level, the migration threshold ([`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../object-types/cluster/configuration/drs-migration-levels.md)), and VM and host rules that hold VMs in place. DRS works for the DRS Score of the VMs. An even spread of memory is not its goal, so an uneven cluster with no waiting VM needs no action ([`vsphere/object-types/cluster/concepts/drs-overview`](../../object-types/cluster/concepts/drs-overview.md)). A host that reclaims beside hosts with free memory, and DRS not moving VMs → the cause is here or in step 5. → step 5.
5. VMs that DRS cannot move (VirtualMachine). A VM with an override set to Manual or Disabled, a passthrough device, a reservation too large for any other host, or a size that fits nowhere else: row `ClusterComputeResource/Highest Memory Monster VM to Host Ratio` of `catalog/thresholds-risk` ([`vsphere/object-types/cluster/models/cluster-risk`](../../object-types/cluster/models/cluster-risk.md), section Monster VM). → step 6.
6. Reservations across the cluster (ClusterComputeResource). Row `ClusterComputeResource/Highest ESXi Memory Reservation` of `catalog/thresholds-risk`. Reserved memory is out of reach for every other VM, and hosts that are fully reserved leave DRS no place to move a VM to ([`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../object-types/cluster/concepts/admission-control-and-cluster-state.md)). → step 7.
7. Memory size of the hosts (HostSystem). Compare the memory of each host with its peers. On the smaller host the same VMs take a larger part, so it reclaims first, and a large VM fits on fewer hosts. → step 8.
8. Memory tiering on some hosts only (HostSystem). The same VM waits on one host and runs well on another. On tiered hosts, VM Memory Latency does not count the fetch from NVMe, so a tiered host can look better than it is ([`vsphere/technology/memory/concepts/memory-tiering`](concepts/memory-tiering.md)). → step 9.
9. Swap file location of the hosts (HostSystem, Datastore). Compare where each host keeps the VM swap files. A host that keeps them on a slower datastore than its peers makes each swap-in a longer wait ([`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md)). → step 10.
10. vCenter events (ClusterComputeResource). Search the events of the cluster in the window for a host that failed or entered maintenance mode, HA restarts, a burst of DRS migrations, and a change of the DRS settings or of a reservation. The chance of a hit is low, because slowness does not typically cause an event. → step 11.
11. Logs of vCenter and the hosts (ClusterComputeResource, HostSystem). A cluster writes no log of its own. Search vpxd.log of the vCenter Server for the migrations that DRS ran and for a change of its automation level, and vmkernel.log of the hosts that reclaim for `MemSchedAdmit` and for memory error lines of a DIMM ([`vsphere/architecture/log-files`](../../architecture/log-files.md)). The chance of a hit is low, because slowness rarely leaves a log line. → step 12.
12. Broadcom KB articles (ClusterComputeResource). Search for "DRS memory imbalance" and "DRS load balancing issues VM overrides", with the vCenter and ESXi builds. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

## Order rationale
- The VMs' wait first, because it scores the cluster.
- What the slow VMs share next: one host or one pool ends this flow early.
- Capacity before DRS: DRS cannot balance memory that the cluster does not have.
- The settings of DRS, then the VMs it cannot move, then the reservations that leave it no room.
- Host differences last among the causes, because they are the slowest to change.
- Events, logs and KB last. The cluster has no log of its own, so the log step reads vCenter and the hosts.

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
- 'To check: Section ''Checks, in order'': the order of steps 3 to 9 is Claude''s judgment, after the pattern of Cluster CPU slow; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 5 (VM overrides) and step 12 (the second search term) come from a search summary of Broadcom KB 398210, not read in full (https://knowledge.broadcom.com/external/article/398210).'
- 'To check: Section ''Checks, in order'', step 11: the log words come from search summaries of Broadcom KB 411915, KB 386904, KB 434881 and KB 318439, not read in full (https://knowledge.broadcom.com/external/article/411915).'
status: draft
```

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
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Worst and 90th percentile VM memory latency (ClusterComputeResource).
   - Read VM Memory Latency of all the VMs of the cluster.
   - For the depth, compare the worst VM with the row `ClusterComputeResource/Worst VM Memory Latency`.
   - For the breadth, compare the 90th percentile with the row `ClusterComputeResource/90th Percentile VM Memory Latency`. This limit is lower than the depth limit.
   - If both rows are green, stop: the cluster is not the cause.
   - If one or both rows are not green, write down the worst VMs. → step 2.
2. What the slow VMs share, and the worst host (ClusterComputeResource, HostSystem).
   - Read the rows `ClusterComputeResource/Worst ESXi Memory Ballooned` and `ClusterComputeResource/Worst ESXi Memory Zip Swap` of `catalog/thresholds-risk`.
   - Read ESXi Memory State of each host. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md).
   - If the slow VMs are on one host, open the flow → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).
   - If the slow VMs are in one resource pool, on several hosts that have free memory, open the flow → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
   - If only one VM is slow, open the flow → [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md).
   - If several hosts reclaim memory, → step 3.
3. Cluster-wide memory against usable capacity (ClusterComputeResource).
   - Read the rows `ClusterComputeResource/Cluster-wide ESXi Memory Consumed`, `ClusterComputeResource/Cluster-wide ESXi Memory Ballooned` and `ClusterComputeResource/Cluster-wide ESXi Memory Zip Swap` of `catalog/thresholds-capacity`. See [`vsphere/object-types/cluster/models/cluster-consumption`](../../object-types/cluster/models/cluster-consumption.md).
   - The usable capacity is the total capacity minus the capacity that HA and the buffer keep for a host failure.
   - If the cluster has no room, it needs more memory or fewer VMs. A host that failed also takes its memory away.
   - If the cluster has room and VMs wait, the cause is a hot host that DRS leaves hot.
   - Go to → step 4.
4. DRS settings and rules (ClusterComputeResource).
   - Read the automation level and the migration threshold. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../object-types/cluster/configuration/drs-migration-levels.md).
   - Read the VM and host rules that hold VMs in place.
   - If one host reclaims memory, other hosts have free memory, and DRS does not move VMs, the cause is in this step or in step 5.
   - If the cluster is uneven and no VM waits, no action is necessary. Reason: DRS works for the DRS Score of the VMs, and an even spread of memory is not its goal. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../object-types/cluster/concepts/drs-overview.md).
   - Go to → step 5.
5. VMs that DRS cannot move (VirtualMachine).
   - Find the VMs that have one of these: an override set to Manual or Disabled, a passthrough device, a reservation too large for any other host, or a size that fits on no other host.
   - For the size, read the row `ClusterComputeResource/Highest Memory Monster VM to Host Ratio` of `catalog/thresholds-risk`. See [`vsphere/object-types/cluster/models/cluster-risk`](../../object-types/cluster/models/cluster-risk.md), section Monster VM.
   - Go to → step 6.
6. Reservations across the cluster (ClusterComputeResource).
   - Read the row `ClusterComputeResource/Highest ESXi Memory Reservation` of `catalog/thresholds-risk`.
   - Reason: no other VM can use reserved memory. When hosts are fully reserved, DRS has no place to move a VM to. See [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../object-types/cluster/concepts/admission-control-and-cluster-state.md).
   - Go to → step 7.
7. Memory size of the hosts (HostSystem).
   - Compare the memory size of each host with its peers.
   - Reason: the same VMs take a larger part of a smaller host, so the smaller host reclaims memory first. A large VM also fits on fewer hosts.
   - Go to → step 8.
8. Memory tiering on some hosts only (HostSystem).
   - Find out which hosts have memory tiering. See [`vsphere/technology/memory/concepts/memory-tiering`](concepts/memory-tiering.md).
   - If only some hosts have it, the same VM can wait on one host and run well on another.
   - A host with memory tiering can look better than it is. Reason: VM Memory Latency does not count the fetch from NVMe.
   - Go to → step 9.
9. Swap file location of the hosts (HostSystem, Datastore).
   - Compare the datastore where each host keeps the swap files of its VMs. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - If a host keeps them on a slower datastore than its peers, each swap-in on that host is a longer wait.
   - Go to → step 10.
10. vCenter events (ClusterComputeResource).
   - Search the events of the cluster in the slow period for a host that failed or entered maintenance mode, and for HA restarts.
   - Search for a burst of DRS migrations, and for a change of the DRS settings or of a reservation.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 11.
11. Logs of vCenter and the hosts (ClusterComputeResource, HostSystem).
   - A cluster has no log of its own. Search vpxd.log of the vCenter Server for the migrations that DRS ran and for a change of its automation level. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Search vmkernel.log of the hosts that reclaim memory for `MemSchedAdmit` and for the memory error lines of a DIMM.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 12.
12. Broadcom KB articles (ClusterComputeResource).
   - Search for "DRS memory imbalance" and "DRS load balancing issues VM overrides". Add the vCenter and ESXi builds.
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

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

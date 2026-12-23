# Resource pool Memory slow

## Symptom
- The VMs of one resource pool wait for memory, or show ballooned, compressed or swapped memory, while VMs of other pools on the same hosts do not; or the resource pool memory contention alert fired.
- Started from the Memory slow step of [`vsphere/object-types/resource-pool/resource-pool-slow`](../../object-types/resource-pool/resource-pool-slow.md), from step 3 of [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), or from the alert ([`vsphere/object-types/resource-pool/resource-pool-alerts`](../../object-types/resource-pool/resource-pool-alerts.md)).
- A resource pool provides memory to its VMs: its contention is the contention of its VMs. The drill down goes below the pool: the host where its VMs wait, and the cluster that holds the pool.

## Flow
```mermaid
flowchart TD
  S1[1. Memory wait and reclaimed memory of the pool's VMs, memory State of their hosts] -->|the wait follows the pool| S2[2. Memory limit on the pool or a parent]
  S1 -.->|other pools wait too| TE[ESXi Memory slow]
  S2 --> S3[3. Shares against sibling pools]
  S3 --> S4[4. Pools and VMs at one level]
  S4 --> S5[5. Crowded pool]
  S5 --> S6[6. Reservations of siblings and parents]
  S6 --> S7[7. Expandable reservation]
  S7 --> S8[8. vCenter events]
  S8 --> S9[9. Logs of vCenter and the hosts]
  S9 --> S10[10. Broadcom KB articles]
  S6 -.-> TC[Cluster Memory slow]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Where the wait sits (ResourcePool, VirtualMachine, HostSystem).
   - Read these metrics for each VM of the pool, on each host that it runs on:
     - VM Memory Latency (row `VirtualMachine/Memory Wait`).
     - VM Memory Ballooned (row `VirtualMachine/Memory Ballooned`).
     - VM Memory Compressed and Swapped (row `VirtualMachine/Memory Zip Swap`).
   - Compare them with the VMs of other pools on the same hosts.
   - Read ESXi Memory State of those hosts. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md).
   - If the state is High and only the VMs of one pool have ballooned, compressed or swapped memory, the problem is in the pool.
   - If only the VMs of this pool wait, → step 2.
   - If other pools on the same hosts also wait, and the state is Soft or worse, the host is the cause. Open the flow → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).
2. Memory limit on the pool or a parent (ResourcePool).
   - Read the memory Limit of the pool and of every parent pool up to the cluster. Reason: a VM that shows Unlimited can be under the limit of a parent pool.
   - If there is a limit, the limit is the cause. The total Consumed of the pool then stays flat near the limit.
   - Reason: ESXi enforces a limit at all times. The VMs balloon, compress and swap while the host has free memory. See [`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md).
   - After someone raises the limit, the wait ends slowly. Reason: a swapped page comes back only when the guest touches it.
   - Go to → step 3.
3. Shares against sibling pools (ResourcePool).
   - If the hosts have free memory, the shares are not the cause. Reason: shares act only under contention, and only on the memory that the reservations leave. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md), section Shares.
   - Compare the memory shares of the pool with its sibling pools. Example: if Gold must get twice the memory of Silver, Gold needs twice the shares.
   - Read the active memory of the VMs also. Reason: ESXi takes more memory from a VM that has much idle memory.
   - Go to → step 4.
4. Pools and VMs at one level (ResourcePool).
   - Look for VMs at the same level as the pool. Each level must hold only pools or only VMs. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Siblings and Scalable Shares.
   - Reason: a VM beside a pool competes with the whole pool as an equal. Each VM that is added at that level makes the part of the pool smaller.
   - Go to → step 5.
5. Crowded pool (ResourcePool).
   - If Scalable Shares is on, this step is not the cause. Reason: the shares of the pool follow its VMs.
   - If Scalable Shares is off, divide the shares of the pool by the number of its VMs. Compare the result with a VM of a sibling pool.
   - Reason: with Scalable Shares off, all the VMs divide the shares of the pool. Each VM gets less when the pool has more VMs.
   - Go to → step 6.
6. Reservations of siblings and parents (ResourcePool).
   - Read the memory reservations of the sibling pools, the parent pools and the VMs. Reason: shares divide only the memory that the reservations leave, so a large reservation leaves less for this pool.
   - A VM reservation holds memory harder than a pool reservation. A VM keeps the memory that it touched once, even when the VM is idle. A pool reservation goes to the VMs of the pool that use their memory. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Reservation and overcommit on the host and the cluster.
   - To read the capacity and the balance, open the cluster flow → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md). Reason: the settings of a pool apply across the cluster. Then continue here.
   - Go to → step 7.
7. Expandable reservation (ResourcePool).
   - Read the memory reservation type of the pool and of each parent pool: Expandable or Fixed. Expandable is the default. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md).
   - One expandable child pool can take all the spare reservation of the parent and leave none for its siblings.
   - When no reservation is left, a VM cannot power on and shows an error message. This does not slow the VMs that already run.
   - Go to → step 8.
8. vCenter events (ResourcePool).
   - Search the events of the cluster in the slow period for a change of the memory limit, the shares or the reservation of the pool or a parent pool.
   - Search for VMs that moved into or out of the pool, and for an HA restart.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 9.
9. Logs of vCenter and the hosts (ResourcePool, HostSystem).
   - A resource pool has no log of its own, and a change of a pool is a vCenter operation. Search vpxd.log of the vCenter Server for the name of the pool. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Search vmkernel.log of the hosts of the slow VMs for `MemSchedAdmit`, a memory request that the host refused.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 10.
10. Broadcom KB articles (ResourcePool).
   - Search for "resource pool limit", "ballooning swapping free memory limit" and "parent resource pool are insufficient". Add the vCenter and ESXi builds.
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- Where the wait sits first: a pool problem follows the pool across hosts, and a host problem follows the host. This one read picks the flow.
- Limit before shares: a limit explains reclaimed memory with free host memory on one read; shares need a host short of memory.
- Shares, then the two structures that dilute them, then the reservations that decide what the shares divide.
- Expandable after reservation: it changes who holds the spare reservation.
- Events, logs and KB last. The pool has no log of its own, so the log step reads vCenter and the hosts.

## Interpretation
- Reclaimed memory in the pool only, hosts in the High State: a limit on the pool or on a parent.
- Reclaimed memory in the pool, hosts Soft or worse, a High pool with many VMs: dilution of shares.
- Reclaimed memory in many pools on the same hosts: the host is short of memory; the ESXi flow finds why.
- Swapped memory above 0 and no memory wait: past pressure. The guest has not asked for those pages since.

## Misconceptions
- "The hosts have free memory, so the pool cannot be short" → a limit on the pool is enforced on a host with free memory too.
- "A pool reservation is split equally among its VMs" → it goes to the VMs that use their memory.
- "A pool with High shares protects each of its VMs" → without Scalable Shares the pool's shares are divided among its VMs; a crowded High pool can give each VM less than a sibling VM.
- "Raising the limit ends the slowness at once" → swapped pages return only when the guest touches them.

## Metadata
```yaml
id: vsphere/technology/memory/resource-pool-memory-slow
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
- ResourcePool
internal_derive:
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/resource-pool/resource-pool-alerts
- vsphere/technology/memory/metrics/host/state
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/memory/concepts/memory-limit
- vsphere/architecture/resource-controls
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/technology/memory/cluster-memory-slow
- vsphere/architecture/log-files
related: []
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB articles listed in the source note
  path: 'project/sources/technology-slow-flows.md > Memory: causes at the resource pool; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 2 to 7 is Claude''s judgment, after the pattern of Resource pool CPU slow; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 10: the third search term comes from a search summary of Broadcom KB 426967, not read in full (https://knowledge.broadcom.com/external/article/426967).'
- 'To check: Section ''Checks, in order'', step 9: `MemSchedAdmit` comes from search summaries of Broadcom KB 434881 and KB 318439, not read in full (https://knowledge.broadcom.com/external/article/318439).'
status: draft
```

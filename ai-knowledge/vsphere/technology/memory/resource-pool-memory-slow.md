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
1. Where the wait sits (ResourcePool, VirtualMachine, HostSystem). Read for each VM of the pool, on each host it runs on, and against the VMs of other pools on the same hosts: VM Memory Latency (row `VirtualMachine/Memory Wait`), VM Memory Ballooned (row `VirtualMachine/Memory Ballooned`), and VM Memory Compressed and Swapped (row `VirtualMachine/Memory Zip Swap`). Then read ESXi Memory State of those hosts ([`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md)): a host in High with reclaimed VMs of one pool only makes it a pool problem. The wait follows the pool → step 2. Other pools on the same hosts wait too, and the State is Soft or worse → the cause is the host: [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).
2. Memory limit on the pool or a parent (ResourcePool). Read the memory Limit of the pool and of every parent pool up to the cluster. ESXi enforces a limit at all times: the VMs balloon, compress and swap while the host has free memory ([`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md)). The total Consumed of the pool stays flat near the limit. A VM that shows Unlimited can sit under a limit on a parent. A limit found → the cause. After the limit is raised, swapped pages come back only when the guest touches them, so the wait ends slowly. → step 3.
3. Shares against sibling pools (ResourcePool). Shares act only under contention, and only on the memory that reservations leave ([`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md), section Shares); hosts with free memory make them irrelevant. Compare the memory shares of the pool with its siblings: if Gold should get twice the memory of Silver, its shares must give twice. ESXi also takes more from a VM with much idle memory, so active memory counts beside the shares. → step 4.
4. Pools and VMs at one level (ResourcePool). A VM beside a pool competes with the whole pool as an equal, so each VM added at that level shrinks the pool's part. Each level holds only pools or only VMs ([`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Siblings and Scalable Shares). → step 5.
5. Crowded pool (ResourcePool). With Scalable Shares off, the shares of the pool are divided among all its VMs: the more VMs in the pool, the less each gets. Divide the shares of the pool by its VMs, and compare the result with a VM of a sibling pool. With Scalable Shares on, the shares of the pool follow its VMs, and this cause drops out. → step 6.
6. Reservations of siblings and parents (ResourcePool). Shares divide only what the reservations leave. A large memory reservation on a sibling pool, a parent or a VM shrinks the memory left for this pool. A VM reservation is the harder one: the VM keeps the memory it once touched, also when idle. A pool reservation goes to the VMs of the pool that use their memory ([`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Reservation and overcommit on the host and the cluster). The settings apply across the cluster, so capacity and balance are read in the cluster flow → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md); then → step 7.
7. Expandable reservation (ResourcePool). Whether the pool and each parent is Expandable or Fixed for memory. Expandable is the default. One expandable child pool can take all the spare reservation of the parent and leave its siblings without any. With no reservation left, a VM fails to power on, with an error message. The VMs that already run do not slow down from it ([`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md)). → step 8.
8. vCenter events (ResourcePool). Search the events of the cluster in the window for a change of the memory limit, shares or reservation of the pool or a parent, for VMs moved into or out of the pool, and for an HA restart. The chance of a hit is low, because slowness does not typically cause an event. → step 9.
9. Logs of vCenter and the hosts (ResourcePool, HostSystem). A resource pool writes no log of its own, and a change of a pool is a vCenter operation. Search vpxd.log of the vCenter Server for the name of the pool, and vmkernel.log of the hosts of the slow VMs for `MemSchedAdmit`, a memory request that the host refused ([`vsphere/architecture/log-files`](../../architecture/log-files.md)). The chance of a hit is low, because slowness rarely leaves a log line. → step 10.
10. Broadcom KB articles (ResourcePool). Search for "resource pool limit", "ballooning swapping free memory limit" and "parent resource pool are insufficient", with the vCenter and ESXi builds. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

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

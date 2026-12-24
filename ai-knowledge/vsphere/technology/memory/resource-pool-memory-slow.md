# Resource pool Memory slow

## Symptom
- The VMs of one resource pool wait for memory, or show ballooned, compressed or swapped memory, while VMs of other pools on the same hosts do not; or the resource pool memory contention alert fired.
- Started from the Memory slow step of [`vsphere/object-types/resource-pool/resource-pool-slow`](../../object-types/resource-pool/resource-pool-slow.md), from step 2.2 of [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), or from the alert ([`vsphere/object-types/resource-pool/resource-pool-alerts`](../../object-types/resource-pool/resource-pool-alerts.md)).
- A resource pool provides memory to its VMs: its contention is the contention of its VMs. The drill down goes below the pool: the host where its VMs wait, and the cluster that holds the pool.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 Where the wait sits: wait and reclaimed memory of the pool's VMs, State of their hosts"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Memory limit on the pool or a parent"]
    S22["2.2 Shares against sibling pools"]
    S23["2.3 Pools and VMs at one level"]
    S24["2.4 Crowded pool"]
    S25["2.5 Reservations of siblings and parents"]
    S26["2.6 Expandable reservation"]
  end
  S21 ~~~ S24
  S22 ~~~ S25
  S23 ~~~ S26
  S11 ~~~ S21
  S11 -->|the wait follows the pool| Cause
  S11 -->|other pools wait too| TE["ESXi Memory slow"]
  S25 -->|hosts short of memory| TC["Cluster Memory slow"]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together.

### 1. Problem

1.1 Where the wait sits (ResourcePool, VirtualMachine, HostSystem).
   - Read these metrics for each VM of the pool, on each host that it runs on:
     - VM Memory Latency (row `VirtualMachine/Memory Wait`).
     - VM Memory Ballooned (row `VirtualMachine/Memory Ballooned`).
     - VM Memory Compressed and Swapped (row `VirtualMachine/Memory Zip Swap`).
   - Compare them with the VMs of other pools on the same hosts.
   - Read ESXi Memory State of those hosts. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md).
   - If the state is High and only the VMs of one pool have ballooned, compressed or swapped memory, the problem is in the pool.
   - If only the VMs of this pool wait, → phase 2.
   - If other pools on the same hosts also wait, and the state is Soft or worse, the host is the cause. Open the flow → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).

### 2. Cause
Do this phase only when Where the wait sits shows that the wait follows the pool. Do all the steps, also when one of them finds a cause.

2.1 Memory limit on the pool or a parent (ResourcePool).
   - Read the memory Limit of the pool and of every parent pool up to the cluster. Reason: a VM that shows Unlimited can be under the limit of a parent pool.
   - If there is a limit, the limit is the cause. The total Consumed of the pool then stays flat near the limit.
   - Reason: ESXi enforces a limit at all times. The VMs balloon, compress and swap while the host has free memory. See [`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md).
   - After someone raises the limit, the wait ends slowly. Reason: a swapped page comes back only when the guest touches it.

2.2 Shares against sibling pools (ResourcePool).
   - If the hosts have free memory, the shares are not the cause. Reason: shares act only under contention, and only on the memory that the reservations leave. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md), section Shares.
   - Compare the memory shares of the pool with its sibling pools. Example: if Gold must get twice the memory of Silver, Gold needs twice the shares.
   - Read the active memory of the VMs also. Reason: ESXi takes more memory from a VM that has much idle memory.

2.3 Pools and VMs at one level (ResourcePool).
   - Look for VMs at the same level as the pool. Each level must hold only pools or only VMs. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Siblings and Scalable Shares.
   - Reason: a VM beside a pool competes with the whole pool as an equal. Each VM that is added at that level makes the part of the pool smaller.

2.4 Crowded pool (ResourcePool).
   - If Scalable Shares is on, this step is not the cause. Reason: the shares of the pool follow its VMs.
   - If Scalable Shares is off, divide the shares of the pool by the number of its VMs. Compare the result with a VM of a sibling pool.
   - Reason: with Scalable Shares off, all the VMs divide the shares of the pool. Each VM gets less when the pool has more VMs.

2.5 Reservations of siblings and parents (ResourcePool).
   - Read the memory reservations of the sibling pools, the parent pools and the VMs. Reason: shares divide only the memory that the reservations leave, so a large reservation leaves less for this pool.
   - A VM reservation holds memory harder than a pool reservation. A VM keeps the memory that it touched once, even when the VM is idle. A pool reservation goes to the VMs of the pool that use their memory. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Reservation and overcommit on the host and the cluster.
   - If the hosts are short of memory, open the cluster flow to read the capacity and the balance → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md). Reason: the settings of a pool apply across the cluster.

2.6 Expandable reservation (ResourcePool).
   - Read the memory reservation type of the pool and of each parent pool: Expandable or Fixed. Expandable is the default. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md).
   - One expandable child pool can take all the spare reservation of the parent and leave none for its siblings.
   - When no reservation is left, a VM cannot power on and shows an error message. This does not slow the VMs that already run.

Return to the parent flow: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../object-types/resource-pool/resource-pool-slow.md), the Resource pool slow flow. Continue there at What the slow VMs share, and the neighbours, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- Where the wait sits first: a pool problem follows the pool across hosts, and a host problem follows the host. This one read picks the flow.
- The steps of phase 2 are independent. Read by hand, the limit comes before the shares: a limit explains reclaimed memory with free host memory on one read; shares need a host short of memory.
- Shares, then the two structures that dilute them, then the reservations that decide what the shares divide.
- Expandable after reservation: it changes who holds the spare reservation.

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
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.6 is Claude''s judgment, after the pattern of Resource pool CPU slow; no source gives an order. The steps are independent, so the order is only for a person who does one at a time.'
status: draft
```

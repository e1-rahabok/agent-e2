# Resource pool Memory slow

## Symptom
- The VMs of one resource pool wait for memory, or show ballooned, compressed or swapped memory, while VMs of other pools on the same hosts do not; or the resource pool memory contention alert fired.
- A past slow period: at the default statistics level, vCenter keeps the history of the swap-in rate and the balloon only. The other memory counters are level 2: read them in VCF Operations, or raise the level.
- Started from the Memory slow step of [`vsphere/object-types/resource-pool/resource-pool-slow`](../../object-types/resource-pool/resource-pool-slow.md), from step 2.1 or step 3.2 of [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), or from the alert ([`vsphere/object-types/resource-pool/resource-pool-alerts`](../../object-types/resource-pool/resource-pool-alerts.md)).
- A resource pool provides memory to its VMs: its contention is the contention of its VMs. The drill down goes below the pool: the host where its VMs wait, and the cluster that holds the pool.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Where the wait sits: the pool's VMs and the State of their hosts"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Memory limit on the pool or a parent"]
    S32["3.2 Shares against sibling pools"]
    S33["3.3 Pools and VMs at one level"]
    S34["3.4 Crowded pool"]
    S35["3.5 Reservations of siblings and parents"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35
  S11 -->|VMs wait or page under a balloon| Alone
  S21 -->|own cause| Cause
  S21 -->|pools on the same hosts too, Soft or worse| TE(["Next object: ESXi Memory slow"])
  S21 -->|pools on other hosts too| TC
  S11 -->|only one VM waits| TV(["Next object: VM Memory slow"])
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  S35 -->|hosts Soft or worse| TC(["Next object: Cluster Memory slow"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
  class TE,TC,TV detail
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Problem

1.1 Where the wait sits (ResourcePool, VirtualMachine, HostSystem).
   - Read these metrics for each VM of the pool, on each host that it runs on:
     - VM Memory Latency, plus NVMe wait on a tiered host (row `VirtualMachine/Memory Wait`).
     - VM Memory Ballooned (row `VirtualMachine/Memory Ballooned`).
     - VM Memory Compressed and Swapped (row `VirtualMachine/Memory Zip Swap`).
     - The swap-in rate of the VM: it is the wait for pages that ESXi took.
   - For the ballooned VMs, read the guest page-in, as in step 3.1 of [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md). If a ballooned VM has no page-in, its balloon costs nothing now.
   - Read ESXi Memory State of those hosts in the slow period. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md) and [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section Reading the state of a slow period.
   - If only one VM of the pool waits, open the flow → [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md).
   - If VMs have swapped memory and do not wait, the pressure is in the past. The guest did not ask for those pages since.
   - If the VMs of the pool wait or page under a balloon, → phase 2.
   - If no VM of the pool waits or pages under a balloon, the memory of the pool is not the cause. Return to the parent flow.

### 2. Am I alone?
Do this phase only when Where the wait sits (step 1.1) shows VMs that wait or page under a balloon.

2.1 Am I alone? (ResourcePool).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - Read VM Memory Latency plus NVMe wait, ballooned memory with the guest page-in, and compressed and swapped memory on the VMs of the other pools, same period: pools on the same hosts, then on other hosts of the cluster.
   - A group, most pools, or an outlier: only on the same hosts, ESXi Memory State Soft or worse: → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md). On other hosts too: → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md).
   - Other pools wait and the state is High or Clear: read the memory Limit of each parent that the pools share, then NVMe wait: [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md).
   - Own cause: → phase 3, in any host state.

### 3. Cause
Do this phase only when Am I alone? finds that the cause is in this pool. Do all the steps, also when one of them finds a cause. The limit acts at all times. Shares and reservations act only when the hosts or a parent pool are short of memory.

3.1 Memory limit on the pool or a parent (ResourcePool).
   - Read the memory Limit of the pool and of every parent pool up to the cluster, and the total Consumed of the pool.
   - The limit is the cause when the pool total is flat at or near it, the VMs have reclaimed memory and the hosts are High or Clear. If the limit is far above the Consumed of the pool, it is not the cause. The limit is for the whole cluster and divided between the hosts, so VMs on one host can be held while the total is a little under it. See [`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md).
   - Read the free memory of the hosts: with a higher limit, the pool takes more. Advise the VMware admin to raise the limit, which works on a running pool. The wait ends as the guests touch their pages. When a contract sets the limit, the advice is to reduce the VM sizes, which needs a power-off.

3.2 Shares against sibling pools (ResourcePool).
   - Read if memory is short: the hosts are Soft or worse, or a parent pool is at its limit. If neither is true, the shares are not the cause. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md), section Shares.
   - Compare the memory shares of the pool with its sibling pools, beside the reclaimed memory of their VMs.
   - If the pool has fewer shares than a sibling pool with the same demand, and its VMs lose more memory, the shares are a possible cause.
   - Read the active memory of the VMs. If it is low, the pool loses pages first, because ESXi charges idle memory more than active memory.
   - If this step finds the cause, advise the VMware admin to change the shares, which works at once and takes memory from the siblings.

3.3 Pools and VMs at one level (ResourcePool).
   - Do this step only when shares act. A VM beside a pool competes with the whole pool as one child.
   - Read which VMs stand at the same level as the pool. Each level must hold only pools or only VMs. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Siblings and Scalable Shares.
   - If a VM stands beside the pool, this level is a possible cause: that VM alone can get as much as the whole pool. If the level holds only pools, it is not the cause.
   - If this step finds the cause, advise the VMware admin to move the VM into a pool of its own level, which works on a running VM.

3.4 Crowded pool (ResourcePool).
   - Do this step only when shares act. If Scalable Shares is on, this step is not the cause.
   - Divide the pool shares by the configured memory of its powered-on VMs, and compare with the sibling pools.
   - If this pool has fewer shares for each GB than its siblings, crowding is a possible cause. If not, it is not the cause.
   - If this step finds the cause, advise the VMware admin to turn on Scalable Shares, or to raise the shares of the pool.

3.5 Reservations of siblings and parents (ResourcePool).
   - Do this step only when the hosts are Soft or worse.
   - Read the memory reservations of the sibling pools, the parent pools and the VMs.
   - Read the VM reservations apart from the pool reservations. A VM keeps the reserved memory that it touched once, even when it is idle. A pool reservation goes to the VMs of the pool that use their memory. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../object-types/resource-pool/resource-pool-design.md), section Reservation and overcommit on the host and the cluster.
   - If the siblings have large reservations, these move the shortage to this pool and are a possible cause. Advise the VMware admin to lower a sibling reservation that exceeds the active memory of its VMs, or to give this pool a reservation.
   - Open the cluster flow to read the capacity and the balance → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md).

Return to the parent flow: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../object-types/resource-pool/resource-pool-slow.md), the Resource pool slow flow. Continue there at What the slow VMs share, and the neighbours, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
- guest-os/memory/guest-os-memory-pressure
related: []
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB articles listed in the source note
  path: 'project/sources/technology-slow-flows.md > Memory: causes at the resource pool; vSphere 9.1 documentation (p. 2037)'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.5 is Claude''s judgment, after the pattern of Resource pool CPU slow; no source gives an order. The steps are independent, so the order is only for a person who does one at a time.'
status: draft
```

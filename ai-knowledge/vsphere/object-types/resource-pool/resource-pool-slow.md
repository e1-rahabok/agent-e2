# Resource pool is slow

## Symptom
- The VMs of one resource pool are slow, or the resource pool CPU or memory contention alert fired ([`vsphere/object-types/resource-pool/resource-pool-alerts`](resource-pool-alerts.md)). VMs of other pools on the same hosts are fine.
- A resource pool is a provider that divides CPU and memory: its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md)). The pool has no disk and no network of its own.
- A pool can be slow while its hosts have spare CPU and memory. A limit is enforced at all times, so the VMs wait or reclaim memory with the host green.
- Every VM of the host or cluster is slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md) or [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  S1[1. Breadth: the pool's VMs against other pools on the same hosts] -->|one VM| E1[That VM's flow]
  S1 -->|other pools wait too| E2[ESXi host flow]
  S1 -->|the wait follows the pool| S2[2. Which resource: CPU or memory]
  S2 -->|CPU| T2a[Resource pool CPU contention]
  S2 -->|memory| T2b[VM memory latency is high]
  T2a & T2b --> S3[3. Limits on the pool and its parents]
  S3 --> S4[4. Shares, reservations and overcommit]
  S4 --> S5[5. Pool structure: nesting and siblings of VMs]
  S4 -.->|hosts busy, high overcommit| E2
  S5 --> S6[6. Known bug and log]
  S6 --> E6[Cause and action]
  click E1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
  click E2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click T2a "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high.md" "Resource pool limit or shares hold back VMs" _blank
  click T2b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-latency-high.md" "VM memory latency (contention) is high" _blank
```

## Checks, in order
1. Breadth (ResourcePool, VirtualMachine). Are all the VMs of the pool slow in the same window, and are the VMs of other pools on the same hosts fine? One VM → that VM's flow ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md)). Other pools wait too → the host is the cause ([`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md)). The wait follows the pool across hosts → step 2.
2. Which resource (ResourcePool, VirtualMachine). CPU Ready of the pool's VMs, or memory contention, each against its row in `catalog/thresholds-performance`.
   - CPU Ready with spare host CPU → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high`](../../technology/cpu/troubleshooting/resource-pool-cpu-contention-high.md).
   - Memory contention, balloon, compression or swap with free host memory → [`vsphere/technology/memory/vm-memory-latency-high`](../../technology/memory/vm-memory-latency-high.md).
   - Then → step 3.
3. Limits (ResourcePool). The CPU and memory Limit of the pool and of every parent up to the cluster. A CPU limit shows as Ready with spare host CPU, and the pool's total CPU Usage stays flat near a round number. A memory limit is enforced at all times: the VMs balloon, compress and swap while the host has free memory ([`vsphere/technology/memory/concepts/memory-limit`](../../technology/memory/concepts/memory-limit.md)). A VM that shows Unlimited can sit under a limit on a parent. → step 4.
4. Shares, reservations and overcommit (ResourcePool, HostSystem, ClusterComputeResource). Shares act only under contention, and only on what reservations leave. Compare the pool with its sibling pools: a Gold pool that should get twice a Silver pool needs twice the shares. A large reservation on a sibling or a parent shrinks what is left, and the reservations of all pools and VMs add up on each host and on the cluster as the derived reservation ([`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Reservation and overcommit on the host and the cluster). Then the overcommit of the hosts the pool's VMs run on: the allocation of the pool added to the others, against the physical capacity ([`sp5-framework/capacity/overcommit`](../../../sp5-framework/capacity/overcommit.md)). High overcommit with a busy host is contention → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md). → step 5.
5. Pool structure (ResourcePool). Pools and VMs side by side at one level, nested pools, and Scalable Shares off with many VMs in the pool dilute the shares of each VM ([`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md)). → step 6.
6. Known bug and log (ResourcePool). The vCenter events of the window for a change of limit, shares or reservation and for VMs moved into or out of the pool, then Broadcom KB articles for the vSphere build. The pool has no log of its own.

## Order rationale
- Breadth first: a pool problem follows the pool across hosts, and a host problem follows the host. One read picks the flow.
- Resource before limits: the sign of a CPU limit and of a memory limit differ, and each has its own detail flow.
- Limits before shares: a limit explains a wait with spare host capacity on one read; shares need a busy host.
- Shares before structure: shares are the setting that is wrong most often; structure explains why the same values act differently.
- Known bug and log last: they add what the counters do not show.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Ready in the pool only, host CPU spare, pool CPU Usage flat at a round number | CPU limit on the pool or a parent | Raise or remove the limit. |
| Balloon, compression or swap in the pool only, host memory free | Memory limit on the pool or a parent | Raise or remove the limit. |
| Ready in a busy host, a High pool with many VMs | Dilution of shares inside the pool | Turn Scalable Shares on, or give the pool shares that follow its VMs. |
| Ready in many pools on the same hosts | The host is busy | The ESXi host flow. |
| Ready in the pool, hosts busy, high overcommit of the hosts | The allocation of all pools exceeds the capacity | The ESXi host flow; then capacity. |
| Shares divide little, large derived reservation on the host | Reservations of other pools and VMs leave little | Lower the reservations or add capacity. |
| Sibling pool waits, this pool does not | Limit on the sibling pool itself | Read the sibling's limit. |

## Misconceptions
- "The hosts have spare CPU and memory, so the resource pool is not slow" → a limit holds back the pool's VMs with spare host CPU and memory. The host KPI cannot show it.
- "A limit on one pool starves its sibling pool" → a limit caps only its own pool and frees capacity for the others.
- "A pool with High shares protects each of its VMs" → without Scalable Shares the pool's shares are divided among its VMs; a crowded High pool can give each VM less than a sibling VM.
- "A pool with a reservation is overcommitted when its VMs are many" → a reservation is a guarantee and cannot be overcommitted; only the allocation of vCPU and memory is.
- "Unlimited on the VM means no limit" → a parent pool can hold the limit.

## Metadata
```yaml
id: vsphere/object-types/resource-pool/resource-pool-slow
retriever_guide: troubleshooting
up_front: 'The hosts have spare CPU and memory, so the resource pool is not slow'
scope: vsphere
technology:
- cpu
- memory
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ResourcePool
steps:
- step: 1
  kind: handoff
  flow: vsphere/object-types/vm/troubleshooting/vm-slow
  relationship: rp-vm
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
    relationship: rp-esxi
  then: {follows the pool: 2}
- step: 2
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high
  handoffs:
  - flow: vsphere/technology/memory/vm-memory-latency-high
    relationship: rp-vm
  then: {cpu or memory: 3}
- step: 3
  kind: setting
  object: ResourcePool
  path: Edit Settings, CPU and Memory, Limit, on the pool and every parent
  expected: Unlimited
  then: {otherwise: 4}
- step: 4
  kind: setting
  object: ResourcePool
  path: Edit Settings, CPU and Memory, Shares and Reservation, against the sibling pools and the derived reservation of the host
  compare: sibling pools
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
    relationship: rp-esxi
  then: {otherwise: 5}
- step: 5
  kind: setting
  object: ResourcePool
  path: Pool tree, Scalable Shares, nesting, VMs beside pools
  compare: resource-pool-design
  then: {otherwise: 6}
- step: 6
  kind: event
  object: ResourcePool
  window: the slow window
  search: limit, shares or reservation change; VMs moved into or out of the pool
  then: {nothing found: end}
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/architecture/resource-controls
- vsphere/object-types/resource-pool/resource-pool-alerts
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high
- vsphere/technology/memory/vm-memory-latency-high
- vsphere/technology/memory/concepts/memory-limit
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- sp5-framework/capacity/overcommit
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: steps 3 and 4 read the pool reservation roll-up and the overcommit of a pool from resource-pool-design, section Reservation and overcommit on the host and the cluster. That section rests on vSphere 6.7 and 7.0 pages (Resource Pool Admission Control) and the Broadcom page https://developer.broadcom.com/xapis/virtual-infrastructure-json-api/9.0/data-structures/ResourcePoolResourceUsage/ only; check it against the vSphere 9.1 resource management documentation. The chart words derived reservation and overcommit have no vendor page; the reading of overcommit against a pool own limit has none either.'
status: draft
```

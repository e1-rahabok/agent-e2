# Resource pool is slow

## Symptom
- The VMs of one resource pool are slow, or the resource pool CPU or memory contention alert fired ([`vsphere/object-types/resource-pool/resource-pool-alerts`](resource-pool-alerts.md)). VMs of other pools on the same hosts are fine.
- A resource pool is a provider that divides CPU and memory: its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md)). The pool has no disk and no network of its own.
- A pool can be slow while its hosts have spare CPU and memory. A limit is enforced at all times, so the VMs wait or reclaim memory with the host green.
- Every VM of the host or cluster is slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md) or [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. CPU slow]
    S2[2. Memory slow]
  end
  S1 & S2 --> S3[3. Active alerts]
  S1 -.-> H1[Resource pool CPU slow]
  S2 -.-> H6[Resource pool Memory slow]
  S3 --> S4[4. What the slow VMs share, and the neighbours]
  S4 -.-> H2[VM Memory slow]
  S4 -.-> H3[ESXi host flow]
  S4 -.-> H4[Cluster flow]
  S4 -.-> H5[VM flow]
  S4 --> S5[5. CPU limit of the pool and its parents]
  S5 --> S6[6. Memory limit of the pool and its parents]
  S6 --> S7[7. Shares against the sibling pools]
  S7 --> S8[8. Reservations of the siblings and parents]
  S8 --> S9[9. Expandable reservation]
  S9 --> S10[10. Pool structure]
  S10 --> S11[11. Scalable Shares]
  S11 --> S12[12. Tasks and events of known impact]
  S12 --> S13[13. Catch-all events and tasks]
  S13 --> S14[14. Log]
  S14 --> S15[15. Known bug]
  S15 --> END[Stop: the cause is outside the pool, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
Do steps 1 and 2 in any order, because they do not depend on each other. Read both results before you start step 3. Each of the two steps opens the flow of one technology, and that flow reads the metrics of the technology. A resource pool divides only CPU and memory, so this flow has no storage step and no network step. When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. CPU slow (ResourcePool).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../technology/cpu/troubleshooting/resource-pool-cpu-slow.md). It reads the VM CPU Ready and VM CPU Co-stop of the VMs in the pool, the CPU Usage of the pool and the spare CPU of the hosts. It also checks the limit, the shares and the other CPU causes.
   - After steps 1 and 2, go to → step 3.
2. Memory slow (ResourcePool).
   - Open the flow → [`vsphere/technology/memory/resource-pool-memory-slow`](../../technology/memory/resource-pool-memory-slow.md). It reads the memory latency and the ballooned, compressed and swapped memory of the VMs in the pool, and the memory state of their hosts. It also checks the limit, the shares and the other memory causes.
   - After steps 1 and 2, go to → step 3.
3. Active alerts (ResourcePool).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the pool and its VMs. Include the CPU and memory contention alerts of the resource pool. See [`vsphere/object-types/resource-pool/resource-pool-alerts`](resource-pool-alerts.md).
   - Read the alerts before you read the settings. Reason: an alert is a conclusion that the platform has already made.
   - Go to → step 4.
4. What the slow VMs share, and the neighbours (ResourcePool).
   - Before you open another flow, find what the slow VMs share.
   - If other pools on the same hosts also wait, the host is the cause. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - If every host of the cluster is slow, open the flow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).
   - If only one VM of the pool is slow and its memory latency is high, open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md).
   - If only one VM of the pool is slow and it has any other complaint, open the flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md).
   - Go to → step 5.
5. CPU limit (ResourcePool).
   - Read the CPU Limit of the pool and of every parent pool up to the cluster. Reason: a VM that shows Unlimited can be under the limit of a parent pool.
   - If VM CPU Ready is high while the host has spare CPU, suspect a CPU limit.
   - Go to → step 6.
6. Memory limit (ResourcePool).
   - Read the memory Limit of the pool and of every parent pool. See [`vsphere/technology/memory/concepts/memory-limit`](../../technology/memory/concepts/memory-limit.md).
   - Reason: ESXi enforces a memory limit at all times. The VMs balloon, compress and swap while the host has free memory.
   - Go to → step 7.
7. Shares (ResourcePool).
   - Compare the shares of the pool with its sibling pools. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md). Example: a Gold pool that must get twice as much as a Silver pool needs twice the shares.
   - Reason: shares act only under contention, and only on the resources that the reservations leave.
   - Go to → step 8.
8. Reservations (ResourcePool, HostSystem, ClusterComputeResource).
   - Read the reservations of the sibling pools and the parent pools. Reason: a large reservation on one of them leaves less for this pool.
   - Read the derived reservation of each host and of the cluster. It is the sum of the reservations of all the pools and VMs. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Reservation and overcommit on the host and the cluster.
   - Go to → step 9.
9. Expandable reservation (ResourcePool).
   - Read the reservation type of the pool and of each parent pool, for CPU and for memory: Expandable or Fixed. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).
   - An expandable pool borrows reservation from its parent. One expandable child pool can take all the spare reservation of the parent and leave none for its siblings.
   - A Fixed pool is isolated. It holds back only its own reservation.
   - Go to → step 10.
10. Pool structure (ResourcePool).
   - Look for pools and VMs at the same level, and for nested pools. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).
   - Reason: both structures dilute the shares of each VM.
   - Go to → step 11.
11. Scalable Shares (ResourcePool).
   - Read the Scalable Shares setting of the pool. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).
   - If Scalable Shares is off and the pool has many VMs, the shares of each VM are diluted.
   - Go to → step 12.
12. Tasks and events of known impact (ResourcePool).
   - Search the tasks and events for a change of the limit, the shares or the reservation of the pool or a parent pool.
   - Search for VMs that moved into or out of the pool.
   - Compare the time of each change with the slow period. Reason: each of these changes the share that the pool gets.
   - Go to → step 13.
13. Catch-all events and tasks (ResourcePool).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a pool that was created or removed, a cluster reconfiguration.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.
   - Go to → step 14.
14. Log (ResourcePool).
   - A resource pool has no log of its own, and a change of a pool is a vCenter operation. Search the vCenter Server log for the changes of the pool in the slow period.
   - Search the vmkernel log of the hosts in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 15.
15. Known bug (ResourcePool).
   - Search the Broadcom knowledge base for known bugs of the vCenter and ESXi builds, resource pools and Scalable Shares. Add the words of the complaint.
   - If no step found a cause, say that the cause is outside the pool.

## Order rationale
- The problem steps are independent: one step for each technology that a pool divides, CPU and memory.
- Alerts first among the causes: the platform has already reached a conclusion, which is cheaper to read than to rebuild.
- What the slow VMs share and the neighbours come next, before the pool's own settings.
- The settings of the pool and its parents follow, one for each: limits, shares, reservations, expandable reservation, structure and Scalable Shares.
- Catch-all events, the log and the knowledge base come last, the same for every object.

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
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
  then: {done: 3}
- step: 2
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/resource-pool-memory-slow
  then: {done: 3}
- step: 3
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the pool and its VMs in the window
  object: ResourcePool
  then: {otherwise: 4}
- step: 4
  phase: cause
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  relationship: rp-vm
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: rp-esxi}
  - {flow: vsphere/object-types/cluster/cluster-slow, relationship: rp-cluster}
  - {flow: vsphere/object-types/vm/troubleshooting/vm-slow, relationship: rp-vm}
  then: {otherwise: 5}
- step: 5
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.limit of the pool and of every parent
  expected: Unlimited
  then: {otherwise: 6}
- step: 6
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.memoryAllocation.limit of the pool and of every parent
  expected: Unlimited
  then: {otherwise: 7}
- step: 7
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.shares and config.memoryAllocation.shares
  compare: the sibling pools
  then: {otherwise: 8}
- step: 8
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.reservation and config.memoryAllocation.reservation of the siblings and parents
  compare: the capacity left on the hosts
  then: {otherwise: 9}
- step: 9
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.expandableReservation and config.memoryAllocation.expandableReservation of the pool and its parents
  compare: the reservation the pool needs against the unreserved capacity of its parent
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: setting
  object: ResourcePool
  path: Pools and VMs at one level, nesting depth
  compare: the design of the resource pool
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: setting
  object: ResourcePool
  path: Scalable Shares of the cluster
  expected: On, where the pool holds many VMs
  then: {otherwise: 12}
- step: 12
  phase: cause
  kind: event
  object: ResourcePool
  window: the slow window
  search: pool limit, shares or reservation changed; VM moved into or out of the pool
  then: {otherwise: 13}
- step: 13
  phase: closing
  kind: event
  object: ResourcePool
  window: the slow window
  search: a change after a vCenter or ESXi update, a pool created or removed, a cluster reconfiguration
  then: {otherwise: 14}
- step: 14
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the pool and the vmkernel log of its hosts
  object: ResourcePool
  keywords: pool name, resource allocation changes, in the window
  unlikely: true
  then: {otherwise: 15}
- step: 15
  phase: closing
  kind: known-bug
  terms: vCenter and ESXi build, resource pool, Scalable Shares
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/architecture/resource-controls
- vsphere/object-types/resource-pool/resource-pool-alerts
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/memory/concepts/memory-limit
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- sp5-framework/capacity/overcommit
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/memory/resource-pool-memory-slow
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: steps 8 and 9 read the pool reservation roll-up, the Fixed against Expandable setting and the overcommit of a pool from resource-pool-design, section Reservation and overcommit on the host and the cluster. That section rests on vSphere 6.7 and 7.0 pages (Resource Pool Admission Control) and the Broadcom page https://developer.broadcom.com/xapis/virtual-infrastructure-json-api/9.0/data-structures/ResourcePoolResourceUsage/ only; check it against the vSphere 9.1 resource management documentation. The chart words derived reservation and overcommit have no vendor page; the reading of overcommit against a pool own limit has none either.'
status: draft
```

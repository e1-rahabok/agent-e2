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
    S1[1. CPU Ready of the pool VMs]
    S2[2. CPU Co-stop of the pool VMs]
    S3[3. Memory latency of the pool VMs]
    S4[4. Memory ballooned]
    S5[5. Memory compressed and swapped]
    S6[6. CPU Usage of the pool]
    S7[7. Spare CPU of the hosts]
    S8[8. Free memory of the hosts]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 --> S9[9. Active alerts]
  S9 --> S10[10. Technology flows and the neighbours]
  S10 -.-> H1[Pool CPU flow]
  S10 -.-> H2[VM memory flow]
  S10 -.-> H3[ESXi host flow]
  S10 -.-> H4[Cluster flow]
  S10 -.-> H5[VM flow]
  S10 --> S11[11. CPU limit of the pool and its parents]
  S11 --> S12[12. Memory limit of the pool and its parents]
  S12 --> S13[13. Shares against the sibling pools]
  S13 --> S14[14. Reservations of the siblings and parents]
  S14 --> S15[15. Expandable reservation]
  S15 --> S16[16. Pool structure]
  S16 --> S17[17. Scalable Shares]
  S17 --> S18[18. Tasks and events of known impact]
  S18 --> S19[19. Catch-all events and tasks]
  S19 --> S20[20. Log]
  S20 --> S21[21. Known bug]
  S21 --> END[Stop: the cause is outside the pool, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high.md" "Resource pool limit or shares hold back VMs" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-latency-high.md" "VM memory latency (contention) is high" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
Steps 1 to 8 are independent: read them in any order, then read every result before step 9. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. CPU Ready of the pool VMs (ResourcePool). Read VM CPU Ready. The peak of each VM of the pool in the window, Row `VirtualMachine/CPU Ready`. → step 9.
2. CPU Co-stop of the pool VMs (ResourcePool). Read VM CPU Co-stop. The peak of each VM of the pool, Row `VirtualMachine/CPU Co-Stop`. → step 9.
3. Memory latency of the pool VMs (ResourcePool). Read VM Memory Latency. The peak of each VM of the pool, Row `VirtualMachine/Memory Wait`. → step 9.
4. Memory ballooned (ResourcePool). Read VM Memory Ballooned. The ballooned memory of the VMs of the pool, Row `VirtualMachine/Memory Ballooned`. Ballooning while the host has free memory points to a limit. → step 9.
5. Memory compressed and swapped (ResourcePool). Read VM Memory Swapped. The compressed and swapped memory of the VMs of the pool, Row `VirtualMachine/Memory Zip Swap`. → step 9.
6. CPU Usage of the pool (ResourcePool). Read VM CPU Usage. The total CPU Usage of the VMs of the pool. Flat near a round number, with Ready and spare host CPU, points to a CPU limit. → step 9.
7. Spare CPU of the hosts (HostSystem). Read ESXi CPU Core Utilization. The core utilization of the hosts the pool's VMs run on ([`vsphere/technology/cpu/metrics/host/core-utilization`](../../technology/cpu/metrics/host/core-utilization.md)). Ready with spare host CPU is a pool problem; Ready with a full host is a host problem. → step 9.
8. Free memory of the hosts (HostSystem). Read ESXi Memory State. The memory state of the hosts the pool's VMs run on ([`vsphere/technology/memory/metrics/host/state`](../../technology/memory/metrics/host/state.md)). Balloon, compression or swap with a free host is a limit of the pool. → step 9.
9. Active alerts (ResourcePool). The vCenter alarms and the VCF Operations alerts on the pool and its VMs in the window, including the resource pool CPU and memory contention alerts ([`vsphere/object-types/resource-pool/resource-pool-alerts`](resource-pool-alerts.md)). The platform has already drawn a conclusion; read it before the settings. → step 10.
10. Technology flows (ResourcePool). CPU Ready with spare host CPU → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high`](../../technology/cpu/troubleshooting/resource-pool-cpu-contention-high.md). Memory contention, balloon, compression or swap with free host memory → [`vsphere/technology/memory/vm-memory-latency-high`](../../technology/memory/vm-memory-latency-high.md). Before the hand-off to a child, look for what the slow VMs share. Other pools on the same hosts wait too: the host is the cause → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md). Every host of the cluster slow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md). One VM of the pool stands out → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). → step 11.
11. CPU limit (ResourcePool). The CPU Limit of the pool and of every parent up to the cluster. A CPU limit shows as Ready with spare host CPU. A VM that shows Unlimited can sit under a limit on a parent. → step 12.
12. Memory limit (ResourcePool). The memory Limit of the pool and of every parent. A memory limit is enforced at all times: the VMs balloon, compress and swap while the host has free memory ([`vsphere/technology/memory/concepts/memory-limit`](../../technology/memory/concepts/memory-limit.md)). → step 13.
13. Shares (ResourcePool). Shares act only under contention, and only on what reservations leave. Compare the pool with its sibling pools: a Gold pool that should get twice a Silver pool needs twice the shares ([`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md)). → step 14.
14. Reservations (ResourcePool, HostSystem, ClusterComputeResource). A large reservation on a sibling or a parent shrinks what is left. The reservations of all pools and VMs add up on each host and on the cluster as the derived reservation ([`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Reservation and overcommit on the host and the cluster). → step 15.
15. Expandable reservation (ResourcePool). Whether the pool and each parent is Expandable or Fixed, for CPU and for memory. An expandable pool borrows reservation from its parent, and one expandable child pool can take all of the parent's spare reservation and leave none for its siblings. A Fixed pool is isolated, and holds back only its own reservation ([`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md)). → step 16.
16. Pool structure (ResourcePool). Pools and VMs side by side at one level, and nested pools, dilute the shares of each VM ([`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md)). → step 17.
17. Scalable Shares (ResourcePool). With Scalable Shares off and many VMs in the pool, the shares of each VM are diluted ([`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md)). → step 18.
18. Tasks and events of known impact (ResourcePool). A change of limit, shares or reservation on the pool or a parent, and VMs moved into or out of the pool. Each changes the share the pool gets; read it against the time of the slowness. → step 19.
19. Catch-all events and tasks (ResourcePool). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a pool created or removed, a cluster reconfiguration. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 20.
20. Log (ResourcePool). Search the vCenter Server log for the pool changes and the hosts' vmkernel log in the window. A pool has no log of its own, and its changes are vCenter operations. The chance of a hit is low because slowness rarely leaves a log line. → step 21.
21. Known bug (ResourcePool). Search Broadcom knowledge base articles for known bugs of the vCenter and ESXi builds, resource pools and Scalable Shares, with the symptom words. Nothing found in any step → the cause is outside the pool: say so.

## Order rationale
- The metrics of the pool's VMs and of the hosts are the problem steps: the host steps tell a pool problem (spare host) from a host problem (full host). Each reads one metric and the steps are independent.
- Alerts first among the causes, then the technology flows and the look for what the slow VMs share, before the hand-off to a child.
- Limits first among the settings: a limit is enforced at all times and explains Ready with spare host CPU. Shares and reservations follow, then whether a pool is expandable, and then the structure. The overcommit of the hosts is a risk, not a cause, and is left out.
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
  kind: metric
  object: ResourcePool
  metric: VM CPU Ready
  test: VirtualMachine/CPU Ready
  then: {done: 9}
- step: 2
  phase: problem
  kind: metric
  object: ResourcePool
  metric: VM CPU Co-stop
  test: VirtualMachine/CPU Co-Stop
  then: {done: 9}
- step: 3
  phase: problem
  kind: metric
  object: ResourcePool
  metric: VM Memory Latency
  test: VirtualMachine/Memory Wait
  then: {done: 9}
- step: 4
  phase: problem
  kind: metric
  object: ResourcePool
  metric: VM Memory Ballooned
  test: VirtualMachine/Memory Ballooned
  then: {done: 9}
- step: 5
  phase: problem
  kind: metric
  object: ResourcePool
  metric: VM Memory Swapped
  test: VirtualMachine/Memory Zip Swap
  then: {done: 9}
- step: 6
  phase: problem
  kind: metric
  object: ResourcePool
  metric: VM CPU Usage
  test: {compare: the CPU limit of the pool and of every parent}
  then: {done: 9}
- step: 7
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi CPU Core Utilization
  test: {compare: the other pools on the same hosts}
  then: {done: 9}
- step: 8
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Memory State
  test: {compare: the memory state bands of the host}
  then: {done: 9}
- step: 9
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the pool and its VMs in the window
  object: ResourcePool
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high
  handoffs:
  - {flow: vsphere/technology/memory/vm-memory-latency-high, relationship: rp-vm}
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: rp-esxi}
  - {flow: vsphere/object-types/cluster/cluster-slow, relationship: rp-cluster}
  - {flow: vsphere/object-types/vm/troubleshooting/vm-slow, relationship: rp-vm}
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.limit of the pool and of every parent
  expected: Unlimited
  then: {otherwise: 12}
- step: 12
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.memoryAllocation.limit of the pool and of every parent
  expected: Unlimited
  then: {otherwise: 13}
- step: 13
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.shares and config.memoryAllocation.shares
  compare: the sibling pools
  then: {otherwise: 14}
- step: 14
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.reservation and config.memoryAllocation.reservation of the siblings and parents
  compare: the capacity left on the hosts
  then: {otherwise: 15}
- step: 15
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.expandableReservation and config.memoryAllocation.expandableReservation of the pool and its parents
  compare: the reservation the pool needs against the unreserved capacity of its parent
  then: {otherwise: 16}
- step: 16
  phase: cause
  kind: setting
  object: ResourcePool
  path: Pools and VMs at one level, nesting depth
  compare: the design of the resource pool
  then: {otherwise: 17}
- step: 17
  phase: cause
  kind: setting
  object: ResourcePool
  path: Scalable Shares of the cluster
  expected: On, where the pool holds many VMs
  then: {otherwise: 18}
- step: 18
  phase: cause
  kind: event
  object: ResourcePool
  window: the slow window
  search: pool limit, shares or reservation changed; VM moved into or out of the pool
  then: {otherwise: 19}
- step: 19
  phase: closing
  kind: event
  object: ResourcePool
  window: the slow window
  search: a change after a vCenter or ESXi update, a pool created or removed, a cluster reconfiguration
  then: {otherwise: 20}
- step: 20
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the pool and the vmkernel log of its hosts
  object: ResourcePool
  keywords: pool name, resource allocation changes, in the window
  unlikely: true
  then: {otherwise: 21}
- step: 21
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
- vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high
- vsphere/technology/memory/vm-memory-latency-high
- vsphere/technology/memory/concepts/memory-limit
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- sp5-framework/capacity/overcommit
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/memory/metrics/host/state
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: steps 14 and 15 read the pool reservation roll-up, the Fixed against Expandable setting and the overcommit of a pool from resource-pool-design, section Reservation and overcommit on the host and the cluster. That section rests on vSphere 6.7 and 7.0 pages (Resource Pool Admission Control) and the Broadcom page https://developer.broadcom.com/xapis/virtual-infrastructure-json-api/9.0/data-structures/ResourcePoolResourceUsage/ only; check it against the vSphere 9.1 resource management documentation. The chart words derived reservation and overcommit have no vendor page; the reading of overcommit against a pool own limit has none either.'
status: draft
```

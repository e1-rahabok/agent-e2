# Resource pool: performance health check

## Purpose
- Prevents slowness of one resource pool. No user complains and no problem is known. The check looks for what can make it slow later.
- It covers performance only. Agent E2 has no health check of the other pillars for this object yet, so say that they were not checked.
- If users report slowness, do not start here. Open [`vsphere/object-types/resource-pool/resource-pool-slow`](resource-pool-slow.md), which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 CPU problem"]
    S13["1.3 Memory problem"]
    S14["1.4 VM memory problem"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the wait for CPU"]
    S22["2.2 Trend of the reclaimed memory"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 CPU limit of the pool and its parents"]
    S32["3.2 Memory limit of the pool and its parents"]
    S33["3.3 Shares against the sibling pools"]
    S34["3.4 Reservations of the siblings and parents"]
    S35["3.5 Expandable reservation"]
    S36["3.6 Pool structure"]
    S37["3.7 Scalable Shares"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S21 ~~~ S22 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S37 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T["Resource pool is slow"]
  S12 -->|problem| T["Resource pool is slow"]
  S13 -->|problem| T["Resource pool is slow"]
  S14 -->|problem| T["Resource pool is slow"]
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds.

### 1. Rule out a problem
Read only the first phase of each technology flow, and do not open the flows that it names. This phase asks only if something is slow now. Open the slow flow also when the technology flow says that this object is not the cause. Reason: the slow flow finds where the cause is. If a step finds a problem, open the resource pool slow flow once. Then do phases 2 to 4 of this flow. A pool divides only CPU and memory, so it has no storage step and no network step. It has no performance score.

1.1 Active alerts (ResourcePool).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the pool and its VMs. Include the CPU and memory contention alerts of the pool.
   - If an alert is about performance, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](resource-pool-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 CPU problem (ResourcePool).
   - Read phase 1 of [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../technology/cpu/troubleshooting/resource-pool-cpu-slow.md), the phase Problem. It names the readings and their limits.
   - If a reading is above its limit, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](resource-pool-slow.md).

1.3 Memory problem (ResourcePool).
   - Read phase 1 of [`vsphere/technology/memory/resource-pool-memory-slow`](../../technology/memory/resource-pool-memory-slow.md), the phase Problem. It names the readings and their limits.
   - If VM Memory Latency is above its row, there is a problem, also when it is one VM only. Open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](resource-pool-slow.md).
   - If only the ballooned, compressed or swapped memory is above its row, no VM waits yet, so it is an early sign. Read it in phase 2. The next step reads the paging of the Guest OS, which makes it a problem.

1.4 VM memory problem (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md), the phase Problem, for the VMs with the highest readings. It names the readings and their limits.
   - If a reading leads to the next phase of that flow, there is a problem. Open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](resource-pool-slow.md).
   - If the paging of the Guest OS is not known, the balloon alone is no problem yet. Report that the paging is not known.

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit.

2.1 Trend of the wait for CPU (VirtualMachine).
   - Read VM CPU Ready of the VMs in the pool, now and over a longer period. The limit is the row `VirtualMachine/CPU Ready`.
   - If it is still green and keeps rising in the pool, and not in the VMs of other pools on the same hosts, it is an early sign. Reason: the wait follows the pool, so the pool gets short of CPU before its hosts do. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Reading a pool with limit set.

2.2 Trend of the reclaimed memory (VirtualMachine).
   - Read VM Memory Ballooned of the VMs in the pool. The limit is the row `VirtualMachine/Memory Ballooned`. Read also the compressed and swapped memory. The limit is the row `VirtualMachine/Memory Zip Swap`.
   - If one is above the first level of its row or keeps rising while the hosts have free memory, it is an early sign. Reason: a memory limit of the pool is enforced at all times. See [`vsphere/technology/memory/concepts/memory-limit`](../../technology/memory/concepts/memory-limit.md).

### 3. Settings
Do this phase in every case. Each step asks if the setting can cause slowness when the load grows. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded.

3.1 CPU limit of the pool and its parents (ResourcePool).
   - Read the CPU limit of the pool and of every parent pool up to the cluster.
   - If there is a limit, it is a finding, unless a contract sets it. Reason: when the load grows, the VMs wait while the hosts have spare CPU. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).

3.2 Memory limit of the pool and its parents (ResourcePool).
   - Read the memory limit of the pool and of every parent pool.
   - If there is a limit, it is a finding, unless a contract sets it. Reason: the VMs balloon, compress and swap while the host has free memory. See [`vsphere/technology/memory/concepts/memory-limit`](../../technology/memory/concepts/memory-limit.md).

3.3 Shares against the sibling pools (ResourcePool).
   - Compare the shares of the pool with the shares of its sibling pools and with the class of service that it is meant to give.
   - If the shares do not follow the class, it is a finding. Reason: shares act only under contention, so the wrong value stays unseen until then. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Siblings and Scalable Shares.

3.4 Reservations of the siblings and parents (ResourcePool).
   - Read the reservations of the sibling pools and the parent pools.
   - If they leave little for this pool, it is a finding. Reason: shares divide only what the reservations leave. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Reservation and overcommit on the host and the cluster.

3.5 Expandable reservation (ResourcePool).
   - Read the reservation type of the pool and of its siblings: Expandable or Fixed.
   - If a sibling is expandable and this pool must be protected, it is a finding. Reason: one expandable pool can take all the spare reservation of the parent. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Cluster-wide pool settings.

3.6 Pool structure (ResourcePool).
   - Look for VMs at the same level as a pool, for nested pools, and for a pool that is used as a folder.
   - If there is one, it is a finding. Reason: the weight of each VM changes with every VM that is added. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), sections Siblings and Scalable Shares and Nested pools.

3.7 Scalable Shares (ResourcePool).
   - Read the Scalable Shares setting.
   - If it is off, it is a finding. Reason: the shares of a pool are divided among its VMs, so each new VM lowers the share of the others. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Siblings and Scalable Shares.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. A resource pool has no log of its own. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (ResourcePool).
   - Search the vCenter tasks of the pool and its parent pools for a change of a limit, the shares or a reservation, for a pool that was created or removed, and for VMs that moved into or out of the pool.
   - Count the VMs that were added. Reason: with Scalable Shares off, each one lowers the share of the others.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (ResourcePool).
   - Search the vCenter events of the VMs in the pool for a power-on that failed, and of the cluster for an HA restart.
   - If a power-on failed because the reservation could not be given, it is a finding. Reason: the pool or its parent has no reservation left. See [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../cluster/concepts/admission-control-and-cluster-state.md).
   - If an event repeats, report how often.

4.3 Logs (ResourcePool).
   - Search the vCenter Server log for errors and warnings that name the pool, and the vmkernel log of the hosts that run its VMs. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report. Reason: almost all log lines are not useful.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (ResourcePool).
   - Search the Broadcom knowledge base for performance bugs of the vCenter and ESXi builds, resource pools and Scalable Shares.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Order rationale
- The problem comes first. An object that is slow now needs its cause, and a list of settings delays it.
- The early signs come before the settings, because they show movement on this object. A setting shows only what is possible.
- The phases after the first run also when there is a problem. The next problem does not wait for this one.
- The limits come first among the settings, because a limit holds the VMs back at any load. Shares and reservations act only when the hosts are busy.

## Interpretation
- Report in this order: the problem and what the slow flow found, then the early signs, then the settings, then the tasks, events, logs and known bugs.
- No problem and no finding → the object is healthy for performance. Say that the other pillars were not checked.
- No problem and a setting to correct → plan the correction as a normal change, and do not call the setting a cause.
- Many findings on one pool with no contract and no class of service behind it → ask if the pool is needed.

## Misconceptions
- "No VM of the pool waits, so the pool is set up well" → shares show their effect only under contention. Read them before it comes.
- "The limit has room, so it is safe" → the room is gone when the load grows, and the hosts do not show it.
- "One more VM in a High pool costs nothing" → without Scalable Shares, it lowers the share of every VM in the pool.

## Metadata
```yaml
id: vsphere/object-types/resource-pool/resource-pool-performance-health-check
retriever_guide: health-check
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
- step: '1.1'
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the pool and its VMs. Include the CPU and memory contention alerts of the pool
  object: ResourcePool
  handoffs:
  - flow: vsphere/object-types/resource-pool/resource-pool-slow
- step: '1.2'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/resource-pool/resource-pool-slow
- step: '1.3'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/memory/resource-pool-memory-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/resource-pool/resource-pool-slow
- step: '1.4'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/memory/vm-memory-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/resource-pool/resource-pool-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM CPU Ready
  test: VirtualMachine/CPU Ready
- step: '2.2'
  phase: early-sign
  kind: metric
  object: VirtualMachine
  metric: VM Memory Ballooned
  test: VirtualMachine/Memory Ballooned
- step: '3.1'
  phase: setting
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.limit of the pool and of every parent
  expected: Unlimited
- step: '3.2'
  phase: setting
  kind: setting
  object: ResourcePool
  path: config.memoryAllocation.limit of the pool and of every parent
  expected: Unlimited
- step: '3.3'
  phase: setting
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.shares and config.memoryAllocation.shares
  compare: the sibling pools
- step: '3.4'
  phase: setting
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.reservation and config.memoryAllocation.reservation of the siblings and parents
  compare: the capacity left on the hosts
- step: '3.5'
  phase: setting
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.expandableReservation and config.memoryAllocation.expandableReservation of the pool and its parents
  compare: the reservation the pool needs against the unreserved capacity of its parent
- step: '3.6'
  phase: setting
  kind: setting
  object: ResourcePool
  path: Pools and VMs at one level, nesting depth
  compare: the design of the resource pool
- step: '3.7'
  phase: setting
  kind: setting
  object: ResourcePool
  path: Scalable Shares of the cluster
  expected: On, where the pool holds many VMs
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the pool and its parents - a change of a limit, the shares or a reservation, VMs moved into or out of the pool, and every task that ended in error
  object: ResourcePool
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the VMs in the pool and of the cluster - a power-on that failed, an HA restart
  object: ResourcePool
- step: '4.3'
  phase: change
  kind: log
  file: the vCenter Server log (vpxd) for the pool and the vmkernel log of its hosts
  object: ResourcePool
  keywords: the pool name, errors and warnings that are new or more frequent since the last health check
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: vCenter and ESXi build, resource pool, Scalable Shares, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
- vsphere/technology/memory/resource-pool-memory-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/technology/memory/concepts/memory-limit
- vsphere/architecture/tasks-and-events
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- vsphere/architecture/log-files
related:
- vsphere/object-types/resource-pool/resource-pool-slow
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```

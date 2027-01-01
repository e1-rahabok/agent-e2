# Resource pool is slow

## Symptom
- The VMs of one resource pool are slow, or the resource pool CPU or memory contention alert fired ([`vsphere/object-types/resource-pool/resource-pool-alerts`](resource-pool-alerts.md)). VMs of other pools on the same hosts are fine.
- A resource pool is a provider that divides CPU and memory: its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md)). The pool has no disk and no network of its own.
- A pool can be slow while its hosts have spare CPU and memory. A limit is enforced at all times, so the VMs wait or reclaim memory with the host green.
- Every VM of the host or cluster is slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md) or [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Metrics["2. Metrics"]
    S21["2.1 Check CPU of the pool"]
    S22["2.2 Check memory of the pool"]
  end
  subgraph Scope["3. Scope"]
    S31["3.1 What the slow VMs share, and the neighbours"]
  end
  subgraph Config["4. Configuration"]
    S41["4.1 CPU limit of the pool and its parents"]
    S42["4.2 Memory limit of the pool and its parents"]
    S43["4.3 Shares against the sibling pools"]
    S44["4.4 Reservations of the siblings and parents"]
    S45["4.5 Expandable reservation"]
    S46["4.6 Pool structure"]
    S47["4.7 Scalable Shares"]
  end
  subgraph Events["5. Events, logs and known bugs"]
    S51["5.1 Tasks and events of known impact"]
    S52["5.2 Catch-all events and tasks"]
    S53["5.3 Log"]
    S54["5.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S31 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44 ~~~ S45 ~~~ S46 ~~~ S47 ~~~ S51 ~~~ S52 ~~~ S53 ~~~ S54
  S31 -->|one VM, memory wait| TA(["Next object: VM Memory slow"])
  S31 -->|other pools on the hosts wait too| TB(["Next object: ESXi host is slow"])
  S31 -->|every host slow| TC(["Next object: Cluster is slow"])
  S31 -->|one VM, other complaint| TD(["Next object: Users say the VM is slow"])
  click LS21 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  click LS22 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click TD "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-slow.md" "Users say the VM is slow" _blank
  S21 -->|always| LS21(["Details: Resource pool CPU slow"])
  S22 -->|always| LS22(["Details: Resource pool Memory slow"])
  class LS21,LS22,TA,TB,TC,TD detail
```

## Checks
Steps of one section, such as 2.1 and 2.2, are independent: do them together. Steps 2.1 and 2.2 each open the flow of one technology, and that flow reads the metrics of the technology. A resource pool divides only CPU and memory, so this flow has no storage step and no network step. A resource pool has no Performance (%) score, so this flow has no section for it. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Alerts

1.1 Active alerts (ResourcePool).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the pool and its VMs. Include the CPU and memory contention alerts of the resource pool. See [`vsphere/object-types/resource-pool/resource-pool-alerts`](resource-pool-alerts.md).
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the pool.

### 2. Metrics
Do this phase in every case.

2.1 CPU slow (ResourcePool).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../technology/cpu/troubleshooting/resource-pool-cpu-slow.md). It reads the VM CPU Ready and VM CPU Co-stop of the VMs in the pool, the CPU Usage of the pool, the spare CPU of the hosts and Max Limited, which finds a limit. It also checks the limit, the shares and the other CPU causes.

2.2 Memory slow (ResourcePool).
   - Open the flow → [`vsphere/technology/memory/resource-pool-memory-slow`](../../technology/memory/resource-pool-memory-slow.md). It reads the memory wait of the VMs in the pool, NVMe wait included, their ballooned, compressed and swapped memory, the guests that page under a balloon, and the memory state of their hosts. It also checks the limit, the shares and the other memory causes.

### 3. Scope
Do this phase in every case. Read the results of section 2 first.

3.1 What the slow VMs share, and the neighbours (ResourcePool).
   - Before you open another flow, read the host of each slow VM, and if the other VMs of that host are slow too.
   - If the VMs of other pools on the same hosts are not slow, the wait follows this pool. The settings of section 4 are the possible causes.
   - If the VMs of the pool have high Ready and the hosts are busy with a high overcommit, the allocation of all the pools can exceed the capacity. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), and advise the VMware admin to plan the capacity.
   - If every host of the cluster is slow, open the flow → [`vsphere/object-types/cluster/cluster-slow`](../cluster/cluster-slow.md).
   - If only one VM of the pool is slow and its memory wait is not green or its guest pages under a balloon, open the flow → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md).
   - If only one VM of the pool is slow and it has any other complaint, open the flow → [`vsphere/object-types/vm/vm-slow`](../vm/vm-slow.md).

### 4. Configuration
Do this phase in every case.

4.1 CPU limit (ResourcePool).
   - Read the CPU Limit of the pool and of every parent pool up to the cluster.
   - If Max Limited of the waiting VMs is above 0, a limit of the VM, the pool or a parent holds them: step 3.1 of the flow [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../technology/cpu/troubleshooting/resource-pool-cpu-slow.md) finds whose.
   - If VM CPU Ready is high while the host has spare CPU, a CPU limit is a possible cause.
   - If the pool and every parent pool have no CPU limit, the limit of a pool is not the cause. The VM can still have a limit of its own.
   - If VM CPU Ready is high in this pool only, the host has spare CPU, and the CPU Usage of the pool stays flat at a round number, the limit of the pool or of a parent is the probable cause. Advise the VMware admin to raise the limit, or to remove it.
   - If a sibling pool waits and this pool does not, read the limit of the sibling pool. The limit of this pool cannot make the sibling pool wait.

4.2 Memory limit (ResourcePool).
   - Read the memory Limit of the pool and of every parent pool. See [`vsphere/technology/memory/concepts/memory-limit`](../../technology/memory/concepts/memory-limit.md).
   - If the VMs of this pool only balloon, compress or swap, and the host has free memory, the limit of the pool or of a parent is the probable cause. Advise the VMware admin to raise the limit, or to remove it.
   - If the pool and every parent pool have no memory limit, the limit of a pool is not the cause.
   - For the values to compare, read step 3.1 of [`vsphere/technology/memory/resource-pool-memory-slow`](../../technology/memory/resource-pool-memory-slow.md).

4.3 Shares (ResourcePool).
   - Compare the shares of the pool with its sibling pools. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).
   - If the shares do not follow the ratio that the owner wants between the pools, they are a possible cause only while the hosts are busy. Advise the VMware admin to correct the shares.
   - For CPU, read step 3.2 of [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../technology/cpu/troubleshooting/resource-pool-cpu-slow.md). It says when the shares are the cause.
   - For memory, read step 3.2 of [`vsphere/technology/memory/resource-pool-memory-slow`](../../technology/memory/resource-pool-memory-slow.md).

4.4 Reservations (ResourcePool, HostSystem, ClusterComputeResource).
   - Read the reservations of the sibling pools and the parent pools.
   - Read the derived reservation of each host and of the cluster. It is the sum of the reservations of all the pools and VMs. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md), section Reservation and overcommit on the host and the cluster.
   - If the derived reservation of the host is large and the VMs of the pool wait, little is left for the shares to divide. This is a possible cause. Advise the VMware admin to lower the reservations of the other pools and VMs, or to add capacity.
   - For CPU, read step 3.3 of [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../technology/cpu/troubleshooting/resource-pool-cpu-slow.md). Do not report an unused CPU reservation as lost, because others can use it.
   - For memory, read step 3.5 of [`vsphere/technology/memory/resource-pool-memory-slow`](../../technology/memory/resource-pool-memory-slow.md).

4.5 Expandable reservation (ResourcePool).
   - Read the reservation type of the pool and of each parent pool, for CPU and for memory: Expandable or Fixed. Expandable is the default. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).
   - If a VM cannot power on and a sibling pool is Expandable, the sibling pool can hold all the spare reservation of the parent. Advise the VMware admin to set that pool to Fixed, or to lower its reservations.
   - Do not report this setting as the cause of slowness. It slows no VM that already runs.

4.6 Pool structure (ResourcePool).
   - Read which pools and VMs stand at each level of the pool tree. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).
   - If a level holds both pools and VMs, each of these VMs competes with a whole pool. This is a possible cause while the hosts are busy. Advise the VMware admin to move the VMs, so that each level holds only pools or only VMs.
   - If a pool is inside another pool, report the extra level of sharing. Read the limit and the shares of each parent pool.

4.7 Scalable Shares (ResourcePool).
   - Read the Scalable Shares setting of the pool. See [`vsphere/object-types/resource-pool/resource-pool-design`](resource-pool-design.md).
   - If Scalable Shares is off and the pool has many VMs, the shares of the pool are divided among all of them. On a busy host, this is a possible cause of high Ready, also in a High pool. Advise the VMware admin to turn Scalable Shares on, or to give the pool shares that follow its VMs.
   - If Scalable Shares is on, the number of VMs in the pool is not the cause.

### 5. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps.

5.1 Tasks and events of known impact (ResourcePool).
   - Search the tasks and events for a change of the limit, the shares or the reservation of the pool or a parent pool.
   - Search for VMs that moved into or out of the pool.
   - Compare the time of each change with the slow period. If the slow period started after the change, the change is a possible cause. Report it with its time.

5.2 Catch-all events and tasks (ResourcePool).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a pool that was created or removed, a cluster reconfiguration.
   - If there is a change, report it and its time, for the VMware admin to interpret. Do not recommend a remediation for it.
   - If there is none, report that no change was found.

5.3 Log (ResourcePool).
   - A resource pool has no log of its own, and a change of a pool is a vCenter operation. Search the vCenter Server log for the changes of the pool in the slow period.
   - Search the vmkernel log of the hosts in the slow period.
   - If there is an entry, report it and its time. If there is none, the log does not rule out a cause.

5.4 Known bug (ResourcePool).
   - Search the Broadcom knowledge base for known bugs of the vCenter and ESXi builds, resource pools and Scalable Shares. Add the words of the complaint.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If no step found a cause, say that the cause is outside the pool.
## Metadata
```yaml
id: vsphere/object-types/resource-pool/resource-pool-slow
retriever_guide: troubleshooting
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
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the pool and its VMs in the window
  object: ResourcePool
- step: '2.1'
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
- step: '2.2'
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/resource-pool-memory-slow
- step: '3.1'
  phase: cause
  kind: handoff
  flow: vsphere/technology/memory/vm-memory-slow
  relationship: rp-vm
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: rp-esxi}
  - {flow: vsphere/object-types/cluster/cluster-slow, relationship: rp-cluster}
  - {flow: vsphere/object-types/vm/vm-slow, relationship: rp-vm}
- step: '4.1'
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.limit of the pool and of every parent
  expected: Unlimited
- step: '4.2'
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.memoryAllocation.limit of the pool and of every parent
  expected: Unlimited
- step: '4.3'
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.shares and config.memoryAllocation.shares
  compare: the sibling pools
- step: '4.4'
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.reservation and config.memoryAllocation.reservation of the siblings and parents
  compare: the capacity left on the hosts
- step: '4.5'
  phase: cause
  kind: setting
  object: ResourcePool
  path: config.cpuAllocation.expandableReservation and config.memoryAllocation.expandableReservation of the pool and its parents
  compare: the reservation the pool needs against the unreserved capacity of its parent
- step: '4.6'
  phase: cause
  kind: setting
  object: ResourcePool
  path: Pools and VMs at one level, nesting depth
  compare: the design of the resource pool
- step: '4.7'
  phase: cause
  kind: setting
  object: ResourcePool
  path: Scalable Shares of the cluster
  expected: On, where the pool holds many VMs
- step: '5.1'
  phase: cause
  kind: event
  object: ResourcePool
  window: the slow window
  search: pool limit, shares or reservation changed; VM moved into or out of the pool
- step: '5.2'
  phase: closing
  kind: event
  object: ResourcePool
  window: the slow window
  search: a change after a vCenter or ESXi update, a pool created or removed, a cluster reconfiguration
- step: '5.3'
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the pool and the vmkernel log of its hosts
  object: ResourcePool
  keywords: pool name, resource allocation changes, in the window
  unlikely: true
- step: '5.4'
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
- vsphere/object-types/vm/vm-slow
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
- vsphere/object-types/resource-pool/resource-pool-performance-health-check
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: steps 4.4 and 4.5 read the pool reservation roll-up, the Fixed against Expandable setting and the overcommit of a pool from resource-pool-design, section Reservation and overcommit on the host and the cluster. That section rests on vSphere 6.7 and 7.0 pages (Resource Pool Admission Control) and the Broadcom page https://developer.broadcom.com/xapis/virtual-infrastructure-json-api/9.0/data-structures/ResourcePoolResourceUsage/ only; check it against the vSphere 9.1 resource management documentation. The chart words derived reservation and overcommit have no vendor page; the reading of overcommit against a pool own limit has none either.'
status: draft
```

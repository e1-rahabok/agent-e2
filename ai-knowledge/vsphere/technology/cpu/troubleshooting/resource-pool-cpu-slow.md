# Resource pool CPU slow

## Symptom
- The VMs of one resource pool show CPU Ready on every host they run on, while VMs of other pools on the same hosts show little or none; or the resource pool CPU contention alert fired.
- Started from step 2.1, step 3.1, step 3.2 or step 3.2.1 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), or from the resource pool CPU contention alert ([`vsphere/object-types/resource-pool/resource-pool-alerts`](../../../object-types/resource-pool/resource-pool-alerts.md)).
- A resource pool is a provider of CPU for its VMs: its contention is the contention of its VMs. The drill down goes below the pool: the host where its VMs wait, and the cluster that holds the pool.

- Past slow period: vCenter level 1 keeps only Ready; read VCF Operations.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Where the wait sits: the pool's VMs and their hosts"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Limit on the pool or a parent"]
    S32["3.2 Shares against sibling pools"]
    S33["3.3 Reservations of siblings and parents"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33
  S11 -->|Ready or Co-stop not green| Alone
  S21 -->|own cause| Cause
  S21 -->|other pools on the same hosts wait too| TE(["Next object: ESXi CPU slow"])
  S21 -->|pools on other hosts wait too| TC(["Next object: Cluster CPU slow"])
  S11 -->|only one VM waits| TV(["Next object: VM CPU slow"])
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  S32 -->|hosts busy| TC
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
  class TE,TC,TV detail
```

## Checks

Do not reopen the flow that opened this one; return to it with the result. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

Steps such as 3.1 and 3.2 are independent: do them together. Phase 2 follows phase 1 and comes before the Cause.

### 1. Problem

1.1 Where the wait sits (ResourcePool, VirtualMachine, HostSystem).
   - Read the peaks of the VMs in the pool (rows `VirtualMachine/CPU Ready` and `VirtualMachine/CPU Co-Stop`), their Max Limited, the total CPU Usage of the pool, and the ESXi CPU Thread Utilization and Core Utilization of their hosts ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)). Use the table of step 3.2 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md): Core Utilization at 100% can leave half of the threads free.
   - If the hosts have free threads, the problem is in the pool. If a host is busy, the problem is in the host.
   - If Max Limited is above 0, a limit holds the VMs back. A total CPU Usage that stays flat is also a sign of a limit, also at a number that is not round.
   - Read the row CPU Ready of VM Performance (%) in `catalog/thresholds-performance` for the VMs of the pool, on each host that they run on. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../../object-types/resource-pool/resource-pool-design.md), section Reading a pool with limit set.
   - If only one VM of the pool waits, open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If the VMs of the pool show Ready or Co-stop that is not green, → phase 2.
   - If Ready and Co-stop are green on every VM of the pool, no VM waits because of the pool. Return to the parent flow.

### 2. Am I alone?
Do this phase only when Where the wait sits shows Ready or Co-stop that is not green.

2.1 Am I alone? (ResourcePool).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../../sp5-framework/performance/am-i-alone.md).
   - Read VM CPU Ready and VM CPU Co-stop that are not green on the VMs of the other resource pools: pools on the same ESXi hosts, then on other hosts of the cluster. A blocked pool has low usage, so it counts.
   - A weak group or a group only on the same hosts, or an outlier: → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md). A group on other hosts too, or most pools: → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md).
   - A group with a setting in common (limit, shares, reservation) and no host: do phase 3 and read that setting on the affected pools too.
   - Own cause (also after a weak group or an outlier): → phase 3.

### 3. Cause
Do this phase only when Am I alone? finds that the cause of the wait is in this pool. Do all the steps, also when one of them finds a cause. If you do one step at a time, read the limit, then the shares, then the reservations.

3.1 Limit on the pool or a parent (ResourcePool).
   - Read the CPU Limit of the pool and of every parent pool up to the cluster.
   - Read Max Limited in vCenter, or %MLMTD in esxtop, of the waiting VMs. It is the part of VM CPU Ready that a limit holds back. Above 0, a limit is the cause; at 0, no limit is. It does not say whose limit: read the VM's own limit first, then each pool up to the cluster.
   - If Max Limited was not kept: only this pool waits, its hosts have free threads and its total CPU Usage stays flat shows a limit of the pool or of a parent.
   - If Max Limited is 0 and the CPU Usage of the pool stays well below the limit, the limit is not the cause.
   - Do not name the limit of this pool as the cause of a wait in a sibling pool. A limit caps only its own pool and the pools and VMs below it, and it frees CPU for the siblings.
   - If a sibling pool has VM CPU Ready while the hosts have spare CPU, read the CPU Limit of that sibling pool.
   - Do not clear the limit because this host is idle. It applies across the cluster, so the load of the pool on other hosts can cap a VM on this host.
   - If a limit is the cause, advise the VMware admin to raise it or to remove it, which works at once. Read the free threads of the hosts first: the pool then takes more CPU from the cluster.

3.2 Shares against sibling pools (ResourcePool).
   - Read the shares before the reservations: they are wrong most often.
   - If the hosts are not busy and no parent pool is at its limit, the shares are not the cause: a parent pool at its limit divides by shares with free threads. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares.
   - Compare the shares of the pool with its sibling pools, divided by the vCPUs of their running VMs. If one pool must get twice the CPU of another, it needs twice the shares.
   - Read the Scalable Shares setting. If it is off, the pool has one fixed value that all its VMs divide. Each VM gets less when the pool has more VMs, while a sibling VM keeps all its shares. If it is on, the shares of the pool follow its VMs.
   - If threads are short and each vCPU of this pool gets less than a vCPU of the sibling pool, the shares are the cause. Advise the VMware admin to turn on Scalable Shares or to raise the shares of the pool; both act at once and take CPU from the siblings. When all hosts are short, shares only choose who waits.
   - If each vCPU of this pool gets as much as a vCPU of the sibling pools and of the VMs at the same level, the shares are not the cause.
   - Read which pools and VMs stand at the level of this pool. Each level must hold only pools or only VMs. If the level holds both and a host is busy, a High pool with many VMs can give each VM less than a sibling VM gets: this dilution of shares explains the Ready. Advise the VMware admin to put the sibling VMs in a pool of their own.
   - If the hosts are busy, open the cluster flow to read the capacity and the balance → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md).

3.3 Reservations of siblings and parents (ResourcePool).
   - Read the CPU reservation of each sibling pool and parent pool beside its CPU Usage. A sibling uses only what it needs: reserved CPU that stays idle goes to others. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Reservation: CPU vs memory.
   - If the hosts are not busy and no parent pool is at its limit, the reservations are not the cause.
   - If the hosts are busy or a parent pool is at its limit, and a sibling uses a large reservation, less CPU is left for this pool, and that reservation is a possible cause. If it is larger than the need of its pool, advise the VMware admin to lower it, which works at once and removes that guarantee.

Return to the parent flow: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../../object-types/resource-pool/resource-pool-slow.md), the Resource pool slow flow. Continue there at What the slow VMs share, and the neighbours, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Metadata
```yaml
id: vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- cpu
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ResourcePool
internal_derive:
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/architecture/resource-controls
- vsphere/object-types/resource-pool/resource-pool-alerts
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
status: draft
```

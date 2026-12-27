# Resource pool CPU slow

## Symptom
- The VMs of one resource pool show CPU Ready on every host they run on, while VMs of other pools on the same hosts show little or none; or the resource pool CPU contention alert fired.
- Started from step 2.1, step 2.2 or step 2.2.1 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), or from the resource pool CPU contention alert ([`vsphere/object-types/resource-pool/resource-pool-alerts`](../../../object-types/resource-pool/resource-pool-alerts.md)).
- A resource pool is a provider of CPU for its VMs: its contention is the contention of its VMs. The drill down goes below the pool: the host where its VMs wait, and the cluster that holds the pool.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Where the wait sits: the pool's VMs against other pools on the same hosts"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Limit on the pool or a parent"]
    S22["2.2 Shares against sibling pools"]
    S23["2.3 Reservations of siblings and parents"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23
  S11 -->|the wait follows the pool| Cause
  S11 -->|other pools wait too| TE(["Next object: ESXi CPU slow"])
  S22 -->|hosts busy| TC(["Next object: Cluster CPU slow"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
  class TE,TC detail
```

## Checks

Steps such as 2.1 and 2.2 are independent: do them together.

### 1. Problem

1.1 Where the wait sits (ResourcePool, VirtualMachine, HostSystem).
   - Read the peaks of the VMs in the pool (rows `VirtualMachine/CPU Ready` and `VirtualMachine/CPU Co-Stop`), the total CPU Usage of the pool, and the ESXi CPU Core Utilization of their hosts ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)).
   - If the hosts have spare CPU, the problem is in the pool. If a host is full, the problem is in the host. Reason: a pool problem follows the pool across hosts, and a host problem follows the host.
   - If the total CPU Usage of the pool stays flat near a round number, suspect a CPU limit.
   - Read the row CPU Ready of VM Performance (%) in `catalog/thresholds-performance` for the VMs of the pool, on each host that they run on. Compare them with the VMs of other pools on the same hosts. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../../object-types/resource-pool/resource-pool-design.md), section Reading a pool with limit set.
   - If the VMs of this pool wait and the other pools on the same hosts wait little, → phase 2.
   - If the other pools on the same hosts also wait, the host is the cause. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md).

### 2. Cause
Do this phase only when Where the wait sits shows that the wait follows the pool. Do all the steps, also when one of them finds a cause. If you do one step at a time, read the limit, then the shares, then the reservations. Reason: a limit explains Ready with spare host CPU on one read, and shares need a busy host. Read the shares before the reservations, because shares are the setting that is wrong most often.

2.1 Limit on the pool or a parent (ResourcePool).
   - Read the CPU Limit of the pool and of every parent pool up to the cluster.
   - If the pool or a parent pool has a limit, the limit is the cause. A pool at its limit has a flat total CPU Usage, near a round number, while its hosts have spare CPU. The total CPU Usage of a pool that is not capped varies with its load.
   - Reason: VM CPU Ready includes the time that a limit holds the VM back. vCenter reports this time as Max Limited, and esxtop counts it as %MLMTD inside %RDY.
   - A limit caps only its own pool and the pools and VMs below it. It cannot cause contention in a sibling pool, and it frees CPU for the siblings.
   - If a sibling pool has VM CPU Ready while the hosts have spare CPU, look for a limit on that sibling pool.
   - The limit applies across the cluster. The load of the pool on other hosts can thus cap a VM on this host.

2.2 Shares against sibling pools (ResourcePool).
   - If the hosts are not busy, the shares are not the cause. Reason: shares act only under contention, and only on the CPU that the reservations leave. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares.
   - Compare the shares of the pool with its sibling pools. Example: if Gold must get twice the CPU of Silver, Gold needs twice the shares.
   - Read the Scalable Shares setting. If it is off, the pool has one fixed value that all its VMs divide. Each VM gets less when the pool has more VMs, while a sibling VM keeps all its shares. If it is on, the shares of the pool follow its VMs.
   - Look for pools and VMs at the same level. A level with both is a mistake. Each level must hold only pools or only VMs. A High pool with many VMs can give each VM less than a sibling VM gets: on a busy host, this dilution of shares explains the Ready.
   - If the hosts are busy, open the cluster flow to read the capacity and the balance → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md). Reason: the settings of a pool apply across the cluster.

2.3 Reservations of siblings and parents (ResourcePool).
   - Read the CPU reservations of the sibling pools and the parent pools. Reason: shares divide only the CPU that the reservations leave, so a large reservation leaves less for this pool.
   - A reservation is important only under contention.
   - Read the reservation type: fixed or expandable. One expandable child pool can take all the spare reservation of the parent.

Return to the parent flow: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../../object-types/resource-pool/resource-pool-slow.md), the Resource pool slow flow. Continue there at What the slow VMs share, and the neighbours, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Misconceptions
- "Many VMs show high Ready, so the cluster needs more hosts" → check pool and VM limits first. Ready with spare host CPU, confined to one pool, is a limit.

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
- vsphere/architecture/log-files
- vsphere/object-types/resource-pool/resource-pool-slow
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
status: draft
```

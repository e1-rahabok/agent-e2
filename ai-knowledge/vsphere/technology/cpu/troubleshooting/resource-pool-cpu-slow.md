# Resource pool CPU slow

## Symptom
- The VMs of one resource pool show CPU Ready on every host they run on, while VMs of other pools on the same hosts show little or none; or the resource pool CPU contention alert fired.
- Started from step 2 or step 4 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), or from the resource pool CPU contention alert ([`vsphere/object-types/resource-pool/resource-pool-alerts`](../../../object-types/resource-pool/resource-pool-alerts.md)).
- A resource pool is a provider of CPU for its VMs: its contention is the contention of its VMs. The drill down goes below the pool: the host where its VMs wait, and the cluster that holds the pool.

## Flow
```mermaid
flowchart TD
  S1[1. Ready of the pool's VMs against other pools on the same hosts] -->|the wait follows the pool| S2[2. Limit on the pool or a parent]
  S1 -.->|other pools wait too| TE[ESXi CPU contention]
  S2 --> S3[3. Shares against sibling pools]
  S3 --> S4[4. Reservations of siblings and parents]
  S4 --> S5[5. vCenter events]
  S5 --> S6[6. Logs of vCenter and the hosts]
  S6 --> S7[7. Broadcom KB articles]
  S3 -.-> TC[Cluster CPU contention]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Where the wait sits (ResourcePool, VirtualMachine, HostSystem).
   - Read the peaks of the VMs in the pool (rows `VirtualMachine/CPU Ready` and `VirtualMachine/CPU Co-Stop`), the total CPU Usage of the pool, and the ESXi CPU Core Utilization of their hosts ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)).
   - If the hosts have spare CPU, the problem is in the pool. If a host is full, the problem is in the host.
   - If the total CPU Usage of the pool stays flat near a round number, suspect a CPU limit.
   - Read the row CPU Ready of VM Performance (%) in `catalog/thresholds-performance` for the VMs of the pool, on each host that they run on. Compare them with the VMs of other pools on the same hosts. See [`vsphere/object-types/resource-pool/resource-pool-design`](../../../object-types/resource-pool/resource-pool-design.md), section Reading a pool with limit set.
   - If the VMs of this pool wait and the other pools on the same hosts wait little, → step 2.
   - If the other pools on the same hosts also wait, the host is the cause. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md).
2. Limit on the pool or a parent (ResourcePool).
   - Read the CPU Limit of the pool and of every parent pool up to the cluster.
   - If the pool or a parent pool has a limit, the limit is the cause. A pool at its limit has a flat total CPU Usage, near a round number, while its hosts have spare CPU. The total CPU Usage of a pool that is not capped varies with its load.
   - Reason: VM CPU Ready includes the time that a limit holds the VM back. vCenter reports this time as Max Limited, and esxtop counts it as %MLMTD inside %RDY.
   - A limit caps only its own pool and the pools and VMs below it. It cannot cause contention in a sibling pool, because it frees CPU for the siblings.
   - If a sibling pool has VM CPU Ready while the hosts have spare CPU, look for a limit on that sibling pool.
   - The limit applies across the cluster. The load of the pool on other hosts can thus cap a VM on this host.
   - Go to → step 3.
3. Shares against sibling pools (ResourcePool).
   - If the hosts are not busy, the shares are not the cause. Reason: shares act only under contention, and only on the CPU that the reservations leave. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares.
   - Compare the shares of the pool with its sibling pools. Example: if Gold must get twice the CPU of Silver, Gold needs twice the shares.
   - Read the Scalable Shares setting. If it is off, the pool has one fixed value that all its VMs divide. Each VM gets less when the pool has more VMs, while a sibling VM keeps all its shares. If it is on, the shares of the pool follow its VMs.
   - Look for pools and VMs at the same level. A level with both is a mistake. Each level must hold only pools or only VMs. A High pool with many VMs can give each VM less than a sibling VM gets.
   - To read the capacity and the balance, open the cluster flow → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md). Reason: the settings of a pool apply across the cluster. Then → step 4.
4. Reservations of siblings and parents (ResourcePool).
   - Read the CPU reservations of the sibling pools and the parent pools. Reason: shares divide only the CPU that the reservations leave, so a large reservation leaves less for this pool.
   - A reservation is important only under contention.
   - Read the reservation type: fixed or expandable. One expandable child pool can take all the spare reservation of the parent.
   - Go to → step 5.
5. vCenter events (ResourcePool).
   - Search the events of the cluster in the slow period for a change of the limit, the shares or the reservation of the pool.
   - Search for VMs that moved into or out of the pool.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 6.
6. Logs of vCenter and the hosts (ResourcePool, HostSystem).
   - A resource pool has no log of its own, and a change of a pool is a vCenter operation. Search vpxd.log of the vCenter Server for the name of the pool. See [`vsphere/architecture/log-files`](../../../architecture/log-files.md).
   - Search vmkernel.log of the hosts of the slow VMs for warnings in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 7.
7. Broadcom KB articles (ResourcePool).
   - Search for known bugs of the vSphere build, with resource pool limits and shares.
   - Use these search terms: "resource pool limit", "parent resource pool are insufficient".
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- Where the wait sits first: a pool problem follows the pool across hosts, and a host problem follows the host. This one read picks the flow.
- Limit before shares: a limit explains Ready with spare host CPU on one read; shares need a busy host.
- Shares before reservations: shares are the setting that is wrong most often. Reservations decide what the shares divide.
- Events, logs and KB last: they add what the counters do not show. The pool has no log of its own, so the log step reads vCenter and the hosts.
- Host and cluster are the lower layers, and a drill down goes down.

## Interpretation
- Pool CPU Usage flat at a round number, hosts with spare CPU, Ready in the pool only: a limit on the pool.
- Ready in a sibling pool with spare host CPU: a limit on that pool itself.
- Ready in the pool on a busy host, a High pool with many VMs: dilution of shares.
- Ready in many pools on the same hosts: the host is busy; the ESXi flow finds why.

## Misconceptions
- "A CPU limit on one pool starves the VMs of its sibling pool" → a limit caps only its own pool and frees CPU for the others.
- "A pool limit is felt the same on every host" → the limit is cluster-wide; a VM on one host can be capped by load elsewhere in the pool.
- "A pool with High shares protects each of its VMs" → without Scalable Shares the pool's shares are divided among its VMs; a crowded High pool can give each VM less than a sibling VM.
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
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'', steps 5 to 7: the events and log lines about a pool change worth searching, against field practice; in step 7, the search terms come from project/sources/technology-slow-flows.md, section Known bug search terms, which rests on search summaries of Broadcom KB articles, not read in full.'
status: draft
```

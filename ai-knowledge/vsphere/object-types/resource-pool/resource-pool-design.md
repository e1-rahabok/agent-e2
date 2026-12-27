# Resource pool design

## Pool use cases
- Use resource pools sparingly. A pool divides resources; it is not a folder for VMs.
- A Supervisor creates one resource pool per vSphere Namespace (VCF 9.1 documentation, What is a vSphere Namespace?). The namespace sets the resource boundary of its vSphere Pods, VMs and VKS clusters. A VKS environment therefore adds many sibling and child pools: the tree gets hard to operate, and a mistake is easy to make in a large cluster. A vSphere Namespace is not a Kubernetes namespace; Kubernetes itself is a later release.
- Delegated resource management: a pool sold as a service, where the tenant's contract sets the pool's reservation and limit. A tenant that bought 1 TB of RAM with no burst gets a 1 TB limit.
- A multi-tier service: group its VMs in one pool, so resources go to the service as a whole.
- One pool alone makes no operational sense. Create at least two, or none.
- Reservation and shares on the parent pool are easier to keep consistent than per-VM values for the VMs of one application.
- Read pool and VM shares and reservations together; with Scalable Shares, more so.

## Cluster-wide pool settings
- A pool's reservation, limit and shares apply across the cluster, while each of its VMs runs on one host. In a large cluster, the pool limit or share setting can hurt its VMs in ways that are hard to see from one host.
- Fixed vs expandable reservation is a design choice: Fixed isolates the pool (only its own reservation is admitted); expandable is flexible, but one child pool can take all of the parent's spare reservation. To isolate a pool fully, set it to Fixed with a reservation and a limit. How the admission check walks the tree: [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../cluster/concepts/admission-control-and-cluster-state.md).

## Reading a pool with limit set
- A pool at its CPU limit will show the pool total CPU Usage flat over time, near a round number, while its ESXi hosts have spare CPU. A pool that is not capped varies with its load.
- Its VMs show Ready on every host they run on, while VMs of other pools on the same hosts show little or none: the wait follows the pool, not the host. Ready includes time held back by a limit; vCenter shows it as Max Limited; esxtop counts %MLMTD inside %RDY.
- A limit on one pool caps only that pool and its descendants. It cannot cause contention in a sibling pool. In fact, it frees ESXi resource for the siblings. 

## Siblings and Scalable Shares
- Rule: pools and VMs are not siblings. Each level of the tree holds only pools or only VMs. The rule holds with Scalable Shares off or on; only the reason changes.
- Scalable Shares (vSphere 7.0 and later) is set per cluster or per resource pool and is inherited. Off is the default.
- Off: a pool gets a fixed default share value (Normal: 4,000 CPU, 163,840 memory), divided among all its VMs. The more VMs in the pool, the less each gets, while a sibling VM keeps its full shares: dilution.
- On: a pool's shares follow its VMs: the sum of its VMs' shares × 4, 2 or 1 for High, Normal or Low. Dilution inside the pool is gone.
- On, with siblings: a Normal pool's VMs weigh twice a sibling Normal VM, and that weight moves with every VM added to the pool. Hard to read, so siblings stay a design error.
- Recommend Scalable Shares on for clusters with pools.
- When the VMs of a pool wait on busy hosts, shares are the setting that is wrong most often. Read them before the reservations.
- Compare sibling pool values: if Gold should get 2x Silver, its shares must give 2x.
- Default share values per level: [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md), section Shares.
- A VM beside a pool competes with the whole pool as an equal. Each VM added at that level makes the part of the pool smaller.

## Reservation and overcommit on the host and the cluster
- The Level 1 chart shows two values that no setting holds: the derived reservation of the host and of the cluster, and the overcommit of both. They come from the pools and VMs below them.
- Derived reservation: a pool reservation is subtracted from the unreserved capacity of its parent, a host or a pool, whether or not VMs use it. The host or the cluster holds no reservation of its own; the sum of the reservations of the pools and VMs placed on it is what it holds, and its capacity minus that sum is what is left for new reservations and for admission control ([`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../cluster/concepts/admission-control-and-cluster-state.md)). The vSphere API reports it per pool as `reservationUsed` and `unreserved`.
- Shares divide only what the derived reservation leaves. A large derived reservation shrinks the CPU and memory that the shares of every pool divide, on that host or cluster.
- Overcommit of a pool: its share of the allocation, the configured vCPU and memory of its powered-on VMs, against the physical capacity of the hosts they run on ([`sp5-framework/capacity/overcommit`](../../../sp5-framework/capacity/overcommit.md)). The pool adds its allocation to the overcommit of the host and of the cluster. A reservation is a guarantee and cannot be overcommitted.
- A limit caps what the pool may use and leaves its allocation as it is. A pool whose VMs together are configured above its limit is overcommitted against its own limit, and its VMs compete for that limit.

## Nested pools
- Nested pools are often folders by mistake. Each level adds complexity to performance management; avoid sub-pools.
- A VM that shows Unlimited can be under the limit of a parent pool.

## Misconceptions
- "A resource pool is a folder for VMs" → it divides resources; a single or nested pool adds complexity without purpose.
- "Resource pools and VMs can be siblings once Scalable Shares is on" → dilution is gone, but the pool's VMs then weigh 2x a sibling VM at Normal and the weight changes as VMs are added. Keep each level pools only or VMs only.
- "A pool with High shares protects each of its VMs" → without Scalable Shares the pool's shares are divided among its VMs; a crowded High pool can give each VM less than a sibling VM.
- "A pool reservation is split equally among its VMs" → it goes to the VMs that use their memory.
- "A pool limit is felt the same on every host" → the limit is cluster-wide; a VM on one host can be capped by load elsewhere in the pool.
- "A CPU limit on one pool starves the VMs of its sibling pool" → a limit caps only its own pool and frees CPU for the others. Ready in the sibling pool with spare host CPU points to a limit on that pool itself.
- "Many VMs show high Ready, so the cluster needs more hosts" → check pool and VM limits first: Ready with spare host CPU, confined to one pool, is a limit.

## Metadata
```yaml
id: vsphere/object-types/resource-pool/resource-pool-design
retriever_guide: what-to-set
scope: vsphere
technology:
- cpu
- memory
pillar:
- performance
product:
- vsphere
object:
- ClusterComputeResource
- VirtualMachine
internal_derive:
- vsphere/architecture/resource-controls
related:
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- vsphere/object-types/vm/configuration/resource-settings-guidance
- vsphere/object-types/cluster/concepts/drs-overview
source:
  document: Knowledge base; Performance Best Practices for VMware vSphere 9.1 (revision 20260624); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number); VCF 9.1 vSphere Supervisor Installation and Configuration, What is a vSphere Namespace? (TechDocs, updated 2026-11-16)
  path: 'VMware Distributed Resource Scheduler (DRS) > DRS in General (p. 77); DRS Cluster Sizing and Resource Settings (p. 78); Configuration Management > Review List > Resource Pool; vSphere 9.1 Create a Resource Pool, scalable shares (pp. 1889-1890); Edit Cluster Settings, Scalable Shares (p. 1900); esxtop CPU panel, %MLMTD included in %RDY (p. 2154)'
corrections: []
review_notes:
- 'To check: Section ''Siblings and Scalable Shares'': the 4, 2, 1 multiplier of High, Normal and Low on the sum of the VM shares; neither the vSphere 9.1 documentation (pp. 1889-1890, 1900) nor Performance Best Practices 9.1 (p. 77) states it (vSphere 9.1 Resource Management, Scalable Shares).'
- 'To check against vSphere 9.1: section Reservation and overcommit on the host and the cluster. The roll-up of reservations (a pool reservation is subtracted from the unreserved capacity of its parent, Fixed against Expandable) is read from the vSphere 6.7 and 7.0 pages https://docs.vmware.com/en/VMware-vSphere/6.7/com.vmware.vsphere.resmgmt.doc/GUID-25AAD7FD-5579-4F7E-AB3A-60CF8D982A06.html and https://docs.vmware.com/en/VMware-vSphere/7.0/com.vmware.vsphere.resmgmt.doc/GUID-25AAD7FD-5579-4F7E-AB3A-60CF8D982A06.html (Resource Pool Admission Control), and the fields reservationUsed and unreserved from the Broadcom vSphere API page https://developer.broadcom.com/xapis/virtual-infrastructure-json-api/9.0/data-structures/ResourcePoolResourceUsage/ (9.0). Only these Internet pages back it, so it is unverified for 9.1: read the 9.1 resource management documentation. The words derived reservation and overcommit of a pool come from the author chart: no vendor page uses them. The last bullet of the section, overcommit against a pool own limit, is a reading of the limit with no vendor page.'
status: draft
```

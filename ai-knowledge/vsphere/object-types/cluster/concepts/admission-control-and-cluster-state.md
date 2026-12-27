# Cluster admission control

## Admission control
- At power-on, and at every reservation or resource pool change, the system checks that all reservations can still be guaranteed.
- Host and DRS admission control run at every power-on, reservation change and pool change, and cannot be turned off. Only HA admission control can be disabled.
- HA admission control keeps failover capacity for the reservations. With it off, VMs power on into that capacity; after a host failure HA restarts a VM only where its CPU, memory and vNIC reservations plus overhead fit, so reserved VMs are the first to stay down.
- HA slot policy: the largest CPU and the largest memory reservation (plus overhead) set one slot size for every VM, so one large reservation cuts the slot count (cap with das.slotcpuinmhz, das.slotmeminmb). Cluster resource percentage, the default policy: reservations are summed against the failover capacity, each costing its own size. A memory tiering cluster does not use the slot policy.
- It compares the VM's reservation with the unreserved capacity of its host, resource pool or cluster. Not enough → the power-on fails with Insufficient Resources.
- Admission control counts reservations, not usage. A host at 10% CPU usage can refuse a VM if its capacity is already reserved.
- Per-VM overhead memory counts as reserved, on top of the memory reservation.
- A VM with no reservation passes CPU and memory admission control; its overhead memory is still checked.
- CPU admission control ignores CPU affinity. A pinned VM can be admitted and still not receive its full reservation.
- vCenter stores `clusterServices.failover` on the cluster (level 1, rollup latest). Its counter summary: vSphere HA number of failures that can be tolerated. Low priority.
- HA sizes the failover reserve on the largest hosts: the slot policy assumes the largest host fails first, and the cluster resources percentage in auto mode with memory tiering reserves the DRAM of the n largest hosts, n being the failures to tolerate (vSphere 9.1 documentation, pp. 1970, 1972, 1978).
- With DPM, capacity of hosts in standby counts as available; DRS recommends powering them on when a VM cannot be admitted without them.
- Reserved memory is not available to other VMs. When the hosts are fully reserved, DRS has no host to move a VM to.

## HA performance degradation threshold
- HA admission control checks reservations, so VMs without reservations can fill the cluster past what the hosts left after a failure can run. The VM resource reduction threshold (UI label: Performance degradation VMs tolerate) is the HA setting that compares usage with that capacity.
- The threshold only raises a configuration warning. It does not block power-ons, migrations or reservation changes; that stays the job of the admission control policy.
- Default 100%: no warning, because any degradation is tolerated. 0%: a warning as soon as the current cluster usage exceeds the capacity left after the failover capacity is removed.
- Between the two, the tolerated reduction is current usage × the threshold. A threshold of 20% warns when current usage minus 20% of it exceeds the capacity left after a failure.
- Worked case: 4 identical hosts at 80% CPU usage carry 3.2 hosts of load. After one host fails, 3 hosts would run at about 107%: the VMs restart, then contend. At 0% the cluster warns; at 100% it is silent.
- The threshold needs vSphere DRS turned on. With DRS off the setting is not available, and only the reservation-based policy remains.

## Fixed vs expandable reservation (resource pools)
| Type | Admission check |
|---|---|
| Fixed | Only the pool's own unreserved capacity. |
| Expandable (default) | The pool's own capacity, then its parent's, recursively up the tree while each ancestor is expandable. |

- A resource pool reservation is subtracted from the parent at creation, whether or not VMs use it.
- Expandable reservations give flexibility but lose isolation: one child pool can take all of the parent's spare reservation, leaving none for its siblings.

## Worked example
- RP-MOM reserves 6 GHz and runs VM-M1 with 1 GHz reserved. Child RP-KID (expandable) reserves 2 GHz.
- VM-K1 (2 GHz) powers on from RP-KID's own 2 GHz.
- VM-K2 (2 GHz) borrows from RP-MOM: 6 - 1 - 2 = 3 GHz unreserved. It powers on.
- If RP-MOM instead runs 3 GHz of VM reservations: 6 - 3 - 2 = 1 GHz unreserved. VM-K2 cannot power on.

## Cluster state (DRS)
- **Valid**
  - Condition: Every reservation in the resource pool tree fits within its parent and within cluster capacity.
  - Running VMs: All get their reservations.
- **Overcommitted (yellow)**
  - Condition: The tree is consistent, but cluster capacity no longer covers all resource pool reservations. Typical cause: a host fails or leaves.
  - Running VMs: Still covered: the VMs of the lost host are no longer running.
  - Fix: Add hosts, or lower resource pool reservations.
- **Invalid (red)**
  - Condition: The tree is inconsistent: children's reservations exceed a parent's fixed reservation. Can happen at any level, even with free capacity at the root.
  - Running VMs: Some may not get their reservations.
  - Fix: Power off or move VMs, or edit the pool settings. Adding capacity does not fix red.

- A cluster also turns red when HA can no longer meet its failover capacity.
- Changing a pool reservation while a VM is failing over can turn the cluster red: the failing-over VM is not charged to the pool until the failover completes.

## Headroom
- The documentation advises leaving at least 10% of capacity unreserved.
- Near 100% reserved, reservation changes and resource pool edits fail admission control.
- Reservations that fully commit a host or the cluster stop DRS from migrating VMs: no destination can admit them.
- Leave headroom for per-VM memory virtualization overhead and for migration overhead, both reserved on top of the VMs' reservations.
- A cluster in red state has broken reservations, so every later capacity number stands on a broken base.

## Misconceptions
- "With one host failure to tolerate, HA reserves 1/N of the cluster" → with hosts of different sizes, the slot policy and the tier-aware percentage policy reserve for the loss of the largest hosts, so the reserve is more than 1/N of the capacity. Size the reserve from the largest hosts.
- "The host is at 30% CPU, so the VM will power on" → admission control counts reservations, not usage: a host at low usage can refuse a power-on.
- "Yellow cluster means VMs are starving" → running VMs still have their reservations; resource pool reservations cannot all be met.
- "Add a host to fix a red cluster" → red is an inconsistency in the tree; fix the reservations.
- "Expandable pools isolate departments" → only Fixed pools isolate.
- "HA admission control keeps enough failover capacity for the running VMs" → it counts reservations only; usage after a failure is checked by the performance degradation threshold, which is off (100%) by default.
- "The HA performance degradation warning stops new VMs from powering on" → it is a configuration warning only.
- "With a failover percentage kept, the configured memory of all VMs must fit in the rest" → the percentage policy sums reservations plus overhead only; unreserved VMs pass whatever their size or usage, and fully reserved VMs (vGPU, passthrough) count in full.

## Metadata
```yaml
id: vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
retriever_guide: how-it-works
up_front: 'The host is at 30% CPU, so the VM will power on'
scope: vsphere
technology:
- cpu
- memory
pillar:
- performance
- capacity
product:
- vsphere
object:
- ClusterComputeResource
- ResourcePool
- HostSystem
- VirtualMachine
internal_derive:
- vsphere/architecture/resource-controls
related:
- vsphere/object-types/cluster/cluster-health-check
- vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms
- vsphere/object-types/vm/configuration/resource-settings-guidance
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster
- vsphere/technology/memory/concepts/memory-overhead
source:
  document: VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: vSphere Resource Management > Admission Control in vSphere, Resource Allocation Settings Suggestions, Potential Issues with CPU Affinity, Resource Pool Admission Control, Expandable Reservations Examples, DRS Cluster Validity, DRS Troubleshooting > Cluster Problems (pp. 1825-1826, 1831, 1891-1892, 1908-1911, 1950); vSphere Availability > vSphere HA Admission Control, Cluster Resources Percentage, Slot Policy, Performance degradation VMs tolerate (pp. 1970-1972, 1978, 1988)
corrections: []
review_notes: []
status: draft
```

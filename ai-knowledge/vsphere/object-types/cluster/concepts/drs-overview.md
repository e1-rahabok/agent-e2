# DRS overview

## Dependencies
- From vCenter 9.0, DRS and HA do not depend on vCLS, which is deprecated: [`vsphere/object-types/cluster/concepts/vcls`](vcls.md).

## Cluster health indicators
- Watch for manual recommendations. Unaddressed manual recommendations can stop DRS from generating new recommendations.
- Watch for DRS faults caused by affinity rule violations. Fixing them can significantly help load balancing.
- Since vSphere 7.0, the Cluster DRS Score replaces the cluster balance metric. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../configuration/drs-migration-levels.md).
- DRS balances for the DRS Score of the VMs, and an even spread of memory across hosts is not its goal. A cluster with uneven host memory and no waiting VM needs no action.
- DRS moves VMs between hosts and cannot add memory. When the cluster as a whole has no free usable memory, DRS has nothing to balance.

## Host homogeneity
- Group hosts that are as similar as possible in CPU and memory. This improves predictability and stability.
- When hosts have compatible CPUs but different frequencies or memory amounts, DRS prefers hosts with more memory and higher CPU frequency for VMs, other things being equal.
- Reason: those hosts have more capacity for peak loads.
- A smaller host holds a larger part of the same VMs, so it reclaims memory first. A large VM also fits on fewer hosts.

## vMotion compatibility
- vMotion is not supported across incompatible CPUs.
- CPU compatibility requires:
  - the same CPU vendor,
  - similar CPU families,
  - matching SSE instruction-set capability.
- Enhanced vMotion Compatibility (EVC) allows vMotion between different CPU generations. See KB 1003212.
- Other blockers Performance Best Practices 9.1 lists (p. 76):
  - vMotion network adapters not connected by a 1 Gb/s or faster Ethernet link,
  - misconfigured vMotion gateway,
  - incompatible security policies between source and destination hosts,
  - VM hardware version incompatibility,
  - VM network not available on the destination host.
- More vMotion-compatible hosts give DRS more options for recommendations.
- ESX 9.1 supports virtual hardware version 22 (Performance Best Practices 9.1, p. 26). VMs on version 22 run only on ESX 9.0 or later hosts. Pre-9.0 hosts in the cluster limit vMotion choices for DRS and DPM.
- Connectivity: every host in a DRS cluster should reach the full set of datastores that the other hosts reach.

## DRS blockers
- A host is oversubscribed while the cluster has room: DRS leaves the load there for one of these reasons. Check them for the VM, then for the other VMs of the host.
  - A VM/VM or VM/Host rule requires the current placement.
  - DRS is deactivated (automation overridden) for the VM.
  - A host device, such as a CD-ROM or a USB device, is mounted to the VM.
  - The reservation of the VM is too large for any other host.
  - The VM is not compatible with any other host (CPU, network, storage).
  - vMotion is not configured on the hosts.
  - The migration threshold is conservative, so only mandatory moves happen. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../configuration/drs-migration-levels.md).
  - The load is unstable, or the vMotion cost exceeds the expected gain.
- Action: remove the blocker, or move the migration threshold toward Aggressive and check again.

## VM size and memory
- Smaller VMs (less memory and fewer vCPUs) give DRS more migration opportunities.
- Larger VMs add constraints to migration.
- Since vSphere 7.0, DRS uses granted memory (total RAM available to the VM) when it evaluates a VM memory demand for vMotion recommendations.
- Over-provisioned VM memory therefore constrains DRS migration options more than in earlier versions.
- Configure each VM with only as many vCPUs and as much memory as its workload requires.

## Powered-on idle VMs
- Powered-on VMs consume memory, and typically some CPU, even when idle.
- Idle VMs can affect DRS decisions.
- Shutting down or suspending VMs that are not in use can give a marginal performance gain.

## Affinity rules
- VM/VM affinity: keeps VMs on the same host.
- VM/VM anti-affinity: keeps VMs on different hosts.
- VM/Host affinity: a group of VMs runs only on, or preferably on, a group of hosts.
- VM/Host anti-affinity: a group of VMs never runs on, or preferably does not run on, a group of hosts.
- Default affinity setting types:
  - Keep Virtual Machines Together: lower communication latency between VMs.
  - Separate Virtual Machines: higher availability. Co-locating I/O-intensive VMs can saturate host I/O capacity.
  - Virtual Machines to Hosts: Must run on, Should run on, Must not run on, Should not run on. Useful for licensing or availability zone requirements.
- In most cases, leave the affinity settings at their defaults. In rare cases, rules improve performance.

## Flexibility guidance
- Place VMs on shared datastores accessible from all hosts in the cluster.
- Do not connect VMs to host devices that prevent them from moving off the host.
- DRS includes NetIOC bandwidth reservations in its calculations.
- Leave unused and unreserved CPU capacity in the cluster for vMotion. ESX reserves some CPU resources for each vMotion operation.
- A VM-host or VM-VM affinity rule can hold VMs together or apart.
- When the hosts of a cluster differ, a VM performs differently after a move to another host.
- EVC hides CPU features and does not lower the CPU frequency, so software that needs the hidden features can be slow with no Ready or Co-stop.

## Misconceptions
- "DRS is enabled, so it balances" → rules, mounted devices, overrides, incompatibility and the threshold can all stop it.
- "The cluster DRS Score is fine, so this VM is fine" → the cluster score is a weighted average of VM scores; check the VM's own DRS score.
- "Increase the VM's reservation to fix contention" → only effective when the cluster has unreserved capacity; it can also block DRS moves.
- "Memory is uneven across hosts, so DRS is broken" → DRS works for the VMs' efficiency. Uneven memory with no wait is normal.

## Metadata
```yaml
id: vsphere/object-types/cluster/concepts/drs-overview
retriever_guide: how-it-works
scope: vsphere
technology:
- cpu
- memory
pillar:
- performance
- capacity
- availability
product:
- vsphere
object:
- ClusterComputeResource
- VirtualMachine
- HostSystem
internal_derive: []
related:
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/object-types/cluster/concepts/vcls
- vsphere/object-types/cluster/concepts/dpm
- vsphere/object-types/vm/configuration/resource-settings-guidance
- vsphere/architecture/resource-controls
source:
  document: Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: VMware Distributed Resource Scheduler (DRS) > DRS in General (p. 76); DRS Cluster Configuration Settings (pp. 76-77); DRS Cluster Sizing and Resource Settings (p. 78); virtual hardware version 22 (p. 26). VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), vSphere Resource Management > DRS Troubleshooting Information > DRS Seldom or Never Performs vMotion Migrations, DRS Does Not Move Any Virtual Machines from a Host (pp. 1950-1955)
corrections: []
review_notes: []
status: draft
```

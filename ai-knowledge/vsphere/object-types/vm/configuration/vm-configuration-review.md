# VM configuration review

## VMware Tools
- Essential for workloads on VCF: drivers and observability. Benefits list: Broadcom KB 315382.
- **Installed?** The usual reason it is missing: the ISV of an appliance refuses software it has not certified.
- **Running?** Application teams sometimes stop it. Document why it must run at all times and tell them.
- **Current?** Up to date and compatible with the VM hardware version.
  - Older Tools versions do not report some Guest OS counters: CPU run queue, context switches, disk queue length, memory used.
  - Too many Tools versions; newer ones give better observability.

## VM hardware and settings
- Outdated VM hardware versions, and too many of them.
- Advanced settings: as few as possible, each per the standard.
- Multiple networks: a VM that is not a network appliance should not span more than one network. Several vNICs can bridge networks: a security and network risk. One vNIC can also reach several networks with several interfaces, each with its own IP: check the configuration, not only the vNIC count.
- Drivers: correct and current.

## Compute
- **Relative size**: the VM must not exceed its ESXi host. Count the host's threads divided by the threads per core (2 with Hyper-Threading): 48 host threads allow 24 vCPUs.
- **NUMA**:
  - more vCPUs than threads per NUMA node → the VM spans NUMA nodes and reads remote memory. Keep it within one NUMA node;
  - more vCPUs than threads per L3 domain (AMD CCD or CCX, Intel compute tile with SNC on) → the VM pays a cache cost. The domain size depends on the CPU generation: read it from the host ([`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md), section Size per class);
  - vSocket and vCore configured per vNUMA practice: [`vsphere/technology/cpu/concepts/virtual-numa`](../../../technology/cpu/concepts/virtual-numa.md).
- **Large VMs**:
  - vMotion, Storage vMotion and backup take longer;
  - a monster VM running hot hurts other VMs: default shares scale with size, so it gets more under contention. Others get CPU only when it is under-utilized.
- **Hot add**: CPU and memory hot add only on the VMs that use it. CPU hot add deactivates vNUMA, so memory is interleaved across nodes. Use it only when the benefit outweighs that cost.

- **EVC mode**: not behind the CPU of the host. A VM can have a mode of its own, or keep an old mode since its last power-on: [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](../../cluster/configuration/cluster-configuration-review.md), section EVC mode.

## Fault Tolerance
- Fault Tolerance only on the VMs meant to have it: it brings its own complexity, and it costs performance.
- With Fault Tolerance, a Primary VM runs on one host and a Secondary VM on another host as its copy. ESXi slows the Primary VM when the Secondary VM gets too little CPU, storage bandwidth or logging bandwidth, so that the Secondary VM can keep up.
- A slow Primary VM on a host with idle CPU time points to the host of the Secondary VM.
- Fault Tolerance adds packet latency to the VM, in the order of milliseconds. Use a logging network of at least 10 Gbps with low latency, and keep vMotion traffic off it.
- Turning Fault Tolerance on, a power-on and a failover each start a full synchronization of memory and disks, which can fill the vMotion network and raise CPU use for a time.
- Place the Primary VM and the Secondary VM on hosts with similar CPU speed, load and power management settings.
- A CPU reservation on the Primary VM also applies to the Secondary VM, so both get their CPU cycles.
- DRS does not balance VMs with Fault Tolerance, except VMs with legacy Fault Tolerance: spread them over the hosts by hand.

## Storage
- **Virtual disk**:
  - thin and under-used: other VMs can share the datastore, but track snapshots closely; a large thin disk raises the risk of a full datastore;
  - unmap reclamation: how much space can be returned;
  - monitor each virtual disk (IOPS, throughput, latency), not only the VM. More disks, more to monitor and troubleshoot;
  - several disks for performance: name the counter that proves one disk is not enough. One may be.
- **Snapshot**: removed within one day of the change request. A forgotten snapshot grows and slows the VM: [`vsphere/technology/storage/concepts/snapshot-impact`](../../../technology/storage/concepts/snapshot-impact.md).
- **Disaster recovery**: vSphere Replication settings drift when owners do not report changes. Check that every VM protected by Site Recovery is still meant to be protected; review the recovery plan: how often it runs, when it last ran.
- **vVols**: per design practice. vVols are deprecated from VCF 9.0, still supported in vSphere 9.1, and to be removed in a future major release ([`vsphere/technology/storage/storage-configuration-review`](../../../technology/storage/storage-configuration-review.md)).
- **Shared disks**: VMs sharing a VMDK or RDM.
- **Guest partition to virtual disk**: 1:1 is simplest. Logical volumes across disks in Windows or Linux add complexity.
- **VM to datastore**: avoid VMs spanning datastores. M:N mapping complicates troubleshooting and capacity planning.
- **RDM**: keep few. RDMs cause LUN sprawl and leave unused RDM objects on the array. Look for RDMs used where a VMDK would do, unused or hardly used, and oversized.
- A VM on an old virtual hardware version lacks the newer virtual devices. A VM with a version above the version of the host cannot move to that host.
- A VM is sized to fit the smallest host of its cluster, because the VM can move there.
- A VM that HA restarted shows that something failed, and it can fail again.

## Misconceptions
- "The VM has 48 vCPUs and the host has 48 logical processors, so it fits" → divide the threads by 2 with Hyper-Threading: the limit is 24 vCPUs. 48 vCPUs on 24 cores competes for cores.
- "A VM within one NUMA node shares one cache" → an AMD socket has several L3 domains (CCD or CCX); a VM larger than one domain spans them, even inside one NUMA node.
- "Enable CPU hot add on every VM for flexibility" → it deactivates vNUMA; large VMs lose memory locality.
- "Guest OS run queue is missing, so the Guest OS is fine" → an old VMware Tools version does not report it. Check the Tools version.
- "One vNIC, so the VM is on one network" → one vNIC can carry several interfaces on several networks.
- "Several virtual disks always perform better" → prove it with the per-disk counter; one disk may meet the demand.
- "Keep the snapshot until the change is fully accepted" → remove it within a day; it grows and slows the VM.

## Metadata
```yaml
id: vsphere/object-types/vm/configuration/vm-configuration-review
retriever_guide: what-to-set
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
- availability
- security
- capacity
product:
- vsphere
object:
- VirtualMachine
internal_derive:
- sp5-framework/concepts/configuration-management
related:
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- guest-os/system/guest-os-configuration-review
- vsphere/technology/storage/storage-configuration-review
- vsphere/object-types/vm/configuration/resource-settings-guidance
- vsphere/technology/cpu/concepts/virtual-numa
- vsphere/technology/cpu/concepts/idle-and-unused-vcpus
- vsphere/technology/storage/concepts/snapshot-impact
source:
  document: Knowledge base; Broadcom KB 401070 (vVols deprecation); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), pp. 654-656, 1488, 1996-1997, 2008-2009; Performance Best Practices for VMware vSphere 9.1 (revision 20260624), pp. 84-85
  path: 'Configuration Management > Review List > Consumer Objects > Tools; VM; Compute-related; Storage-related Configuration; project/sources/evc-fault-tolerance-disk-extension.md'
corrections: []
review_notes: []
status: draft
```

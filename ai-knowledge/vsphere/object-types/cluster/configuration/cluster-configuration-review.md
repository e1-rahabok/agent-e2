# Cluster configuration review

## The cluster as one computer
- A cluster is the smallest logical building block of compute: one computer made of physically independent parts for availability.
- Give it enough cores, GHz and memory. Typical ESXi in 2024: 1 TB of memory, so a 12-node cluster has 12 TB, enough room for DRS to place and balance many VMs.

## HA
- HA disabled: each application must protect itself from infrastructure failure.
- Admission control disabled: failover capacity for the VMs' reservations is no longer kept.
- Failover capacity (%) matches the design.
- VMs with overrides of the cluster default: each exception complicates operations.

## DRS
- DRS disabled: DRS covers performance and capacity, HA covers availability. Without DRS every host must keep its own buffer for peak demand.
- DRS in manual mode: recommendations wait for an administrator; DRS recalculates every minute, so a late approval acts on a condition that has changed. Details: [`vsphere/object-types/cluster/configuration/drs-migration-levels`](drs-migration-levels.md).
- Automation level matches the cluster's purpose.
- VMs with overrides of the cluster default.

## EVC mode
- EVC (Enhanced vMotion Compatibility) makes all the hosts of a cluster show the same CPU features to the VMs, so that vMotion works between CPU generations.
- The EVC mode of the cluster must not be behind the actual CPU: set the newest mode that all the hosts support. The oldest CPU generation in the cluster sets that limit, because the mode cannot hold a feature that one host lacks.
- An old EVC mode slows only software that uses a CPU feature that the mode hides. VMware measured AES encryption about three times faster with a mode that shows AES-NI, a small loss for video encoding in the oldest mode, and no loss for a database, Java and XML parsing (white paper, ESXi 5.1).
- EVC does not lower the CPU frequency and does not limit the number of cores: a VM still gets the higher speed of a newer host.
- Raising the EVC mode needs no power-off. A running VM keeps its old mode, and gets the new features only after it is powered off and on. A restart of the Guest OS is not enough.
- Lowering the EVC mode needs a power-off of the VMs that run with a newer mode.
- A VM can have an EVC mode of its own. That mode overrides the mode of the cluster, stays with the VM after a power cycle, and cannot be newer than the mode of the cluster.

## DPM
- Settings match expectation: [`vsphere/object-types/cluster/concepts/dpm`](../concepts/dpm.md).

## Cluster variants
- **Sub-cluster** (VM-host affinity): operational complexity; performance problems despite enough cluster capacity.
- **Small cluster**: higher HA overhead (3 nodes: 33%; 10 nodes: 10%). vSAN: fewer hosts, fewer failures-to-tolerate options. Many small clusters create resource silos.
- **Large cluster**: more redundancy per host. Three clusters of 6+1 use 21 hosts; one cluster of 18+2 uses 20 and tolerates two failures. From 32 nodes, harder to operate.
- **vSAN cluster**: a VM has a compute host and storage hosts, which can differ.
- **Multi-cluster**: clusters balanced as one; each keeps its own usable capacity and Cluster Consumption (%).
- **Stretched cluster**: more complex. It gives disaster avoidance, not disaster recovery; DR is still required.
- **Site Recovery cluster**: protected VMs from the other site must be counted in capacity.
- Cluster size cap from business continuity: [`sp5-framework/concepts/purpose-driven-architecture`](../../../../sp5-framework/concepts/purpose-driven-architecture.md).
- With DRS off or in manual mode, every host must keep its own room for a peak, and a late approval acts on a condition that has changed.
- A rule that ties many VMs to few hosts makes a sub-cluster that can starve its VMs while the cluster has capacity.
- A VM with an old EVC mode does not see the newer CPU features, and software that uses such a feature, for example encryption, is slower.

## Misconceptions
- "EVC slows the CPU" → EVC hides CPU features. The frequency does not change, and only software that uses a hidden feature is slower.
- "The EVC mode was raised, so the VMs use the new CPU features" → each running VM keeps the old mode until it is powered off and on.
- "HA is off but every host runs, so availability is fine" → availability today is fine; the missing HA is an exposure, a question of safety (present health, Is it safe?). Each application must now protect itself.
- "DRS manual mode is safer" → recommendations expire within minutes; without automation every host must keep its own peak buffer.
- "Three small clusters are safer than one large one" → 3 × (6+1) uses one more host than 18+2 and tolerates fewer failures per cluster.
- "A stretched cluster replaces DR" → it avoids disasters; recovery from one still requires DR.
- "VM-host rules keep the cluster balanced" → they create sub-clusters that can starve VMs while the cluster has capacity.

## Metadata
```yaml
id: vsphere/object-types/cluster/configuration/cluster-configuration-review
retriever_guide: what-to-set
scope: vsphere
technology:
- cpu
- memory
- system
pillar:
- availability
- performance
- capacity
product:
- vsphere
- vsan
object:
- ClusterComputeResource
internal_derive:
- sp5-framework/concepts/configuration-management
related:
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
- vsphere/object-types/cluster/concepts/drs-overview
- vsphere/object-types/cluster/concepts/dpm
- sp5-framework/capacity/supply
- sp5-framework/concepts/health-check
source:
  document: Knowledge base; VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), pp. 649-656; VMware EVC performance white paper (ESXi 5.1)
  path: 'Configuration Management > Review List > Cluster; vSphere Cluster Variation; project/sources/evc-fault-tolerance-disk-extension.md'
corrections: []
review_notes:
- "Section EVC mode: the measured effect is from ESXi 5.1 and an Intel Westmere host; no newer VMware test was found (https://vmware.com/docs/vmware-vsphere-evc-performance-white-paper)"
status: draft
```

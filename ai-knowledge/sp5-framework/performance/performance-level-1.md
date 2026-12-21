# Performance Level 1: object relationships

## Definition
- Level 1 of the performance pillar is a relationship diagram, not a flow. It is the map of the end to end performance troubleshooting: which object you look at, and which object you look at next.
- Arrow: from the object you look at to the object you look at next. The label says what you look for there.
- Cluster Performance (%) and ESXi Performance (%) are scored from the contention of their VMs. That is how they are read, not how they impact.
- Performance is contention: a consumer waiting for a resource. A pair has two arrows when each way asks a different question. Example: ESXi slow drills down to its VMs to find the villain VM; a slow VM drills up to its host to look for saturation.
- Drill down runs from the top of the stack to the bottom: Business Application, then Guest OS, then VM.
- Green boxes have a performance score. Grey dashed boxes are in the model and have no score yet. Red arrows are relationships the host knows and VCF Operations does not expose.
- Level 2 flows (one per object and technology) open from a box here; see the question map in [`sp5-framework/performance/performance-management`](README.md).

## Diagram
```mermaid
flowchart TD
  pillar["<b>Performance Management (pillar: performance), Level 1: object types</b><br/>Level 1 is a relationship diagram, not a flow. Arrow: from the object you look at to the object you look at next; the label says what you look for there.<br/>Cluster and ESXi Performance (%) are scored from the contention of their VMs. That is how they are read, not how they impact.<br/>Performance is contention: a consumer waiting for a resource. A pair has two arrows when each way asks a different question."]:::blue
  cluster["<b>Cluster</b><br/>ClusterComputeResource<br/>Places the load of its hosts and pools (DRS).<br/>src: vsphere/object-types/cluster/cluster-slow.md"]:::green
  dvs["<b>Distributed switch</b><br/>VmwareDistributedVirtualSwitch. No score, no charts.<br/>Two sides: port groups (VM), host NICs (ESXi).<br/>src: catalog/objects.yaml"]:::thin
  esxi["<b>ESXi host</b><br/>HostSystem. Provider: no contention of its own.<br/>A hot host or bad physical network hurts VMs.<br/>src: vsphere/architecture/provider-consumer.md"]:::green
  rp["<b>Resource pool</b><br/>ResourcePool. Spans the hosts of its VMs.<br/>Limits and shares starve VMs; room is left.<br/>src: vsphere/object-types/resource-pool/resource-pool-design.md"]:::green
  ds["<b>Datastore</b><br/>Datastore. No performance score yet (gap).<br/>Disk latency reaches the VM.<br/>src: vsphere/technology/storage/troubleshooting/vm-storage-performance-checks.md"]:::thin
  pg["<b>Port group</b><br/>DistributedVirtualPortgroup. No score yet (gap).<br/>Spans the hosts of its VMs. Rx drops: own flow.<br/>src: vsphere/technology/network/vnic-rx-drops.md<br/>catalog/objects.yaml (VM to port group: many-to-many)"]:::thin
  vm["<b>VM (virtual motherboard)</b><br/>VirtualMachine. VM Performance (%).<br/>Contention of vCPU, memory, disk and network.<br/>src: vsphere/object-types/vm/vm-performance.md"]:::green
  gos["<b>Guest OS</b><br/>Windows or Linux. Guest OS Performance (%).<br/>Slow inside the OS, or caused by the VM.<br/>src: guest-os/system/guest-os-performance.md"]:::green
  app["<b>Business Application</b><br/>Business application KPI.<br/>Tier: average of members. Business Application: worst tier.<br/>src: sp5-framework/performance/business-application-kpi.md"]:::green
  folder["<b>vSphere VM Folder</b><br/>Folder. No performance score of its own.<br/>Groups VMs: unit, department, application, tier.<br/>src: vcf-operations/dashboards/business-applications.md"]:::thin
  k8s["<b>Kubernetes</b><br/>Kubernetes cluster and its objects.<br/>No performance score yet."]:::thin
  apps["<b>Applications</b><br/>Applications on VMs and Kubernetes.<br/>No performance score yet."]:::thin
  causes["Cluster to ESXi host. Hosts get unequal load because of:<br/>DRS balance settings<br/>VM-host and VM-VM affinity rules<br/>Resource pools (shares, limits)<br/>EVC (CPU mode of the cluster)<br/>Hosts set up differently (BIOS, power policy, drivers, firmware)"]:::note
  cluster -->|"find the hot host"| esxi
  cluster -->|"pool tree, shares"| rp
  esxi -->|"pools on this host"| rp
  esxi -->|"Victims, Villains"| vm
  esxi -->|"latency"| ds
  dvs -->|"host NICs side"| esxi
  dvs -->|"Sibling + Rules"| pg
  esxi -->|"port groups on this host"| pg
  rp -->|"Victims, Villains"| vm
  ds -->|"Victims, Villains"| vm
  pg -->|"Victims, Villains"| vm
  vm -->|"Is OS slow?"| gos
  gos -->|"Siblings"| app
  gos -->|"which object is hit"| k8s
  esxi -->|"Sibling + Rules"| cluster
  rp -->|"Sibling + Rules"| cluster
  rp -->|"limit set: room on hosts?"| esxi
  vm -->|"Parent Saturation, Sibling + Rules"| esxi
  ds -->|"IOPS, throughput"| esxi
  pg -->|"Sibling + Rules"| dvs
  pg -->|"hosts of its VMs"| esxi
  vm -->|"limits, shares"| rp
  vm -->|"disk latency"| ds
  vm -->|"Sibling + Rules"| pg
  gos -->|"Is VM slow?"| vm
  app -->|"Is OS slow?"| gos
  folder -->|"Is OS slow?"| gos
  k8s -->|"Is OS slow?"| gos
  apps -->|"Is OS slow?"| gos
  rp -->|"sibling pools: shares, across hosts"| rp
  subgraph legend["Legend"]
    direction TB
    legend1["object with a performance score"]:::green
    legend2["object in the model, no score yet"]:::thin
    legend3["relationship the host knows, not exposed in VCF Operations: red arrow"]:::redkey
  end
  pillar ~~~ cluster
  causes ~~~ cluster
  legend1 ~~~ legend2
  legend2 ~~~ legend3
  classDef redkey fill:#fff,stroke:#c62828,stroke-width:2.5px,color:#c62828
  classDef green fill:#e4f2e0,stroke:#2e7d32,stroke-width:2px,color:#14331a
  classDef thin fill:#f1f1f1,stroke:#8a8a8a,stroke-width:2px,stroke-dasharray:7 5,color:#333333
  classDef blue fill:#e3edf9,stroke:#2a62b0,stroke-width:2px,color:#10264a
  classDef note fill:none,stroke:none,color:#222222
  linkStyle 2,7,16,20 stroke:#c62828,stroke-width:2.5px,color:#c62828
```

## Relationships
| From | To | What you look for there | Host knows it, VCF Operations does not show it |
|---|---|---|---|
| Cluster | ESXi host | find the hot host | no |
| Cluster | Resource pool | pool tree, shares | no |
| ESXi host | Resource pool | pools on this host | yes |
| ESXi host | VM (virtual motherboard) | Victims, Villains | no |
| ESXi host | Datastore | latency | no |
| Distributed switch | ESXi host | host NICs side | no |
| Distributed switch | Port group | Sibling + Rules | no |
| ESXi host | Port group | port groups on this host | yes |
| Resource pool | VM (virtual motherboard) | Victims, Villains | no |
| Datastore | VM (virtual motherboard) | Victims, Villains | no |
| Port group | VM (virtual motherboard) | Victims, Villains | no |
| VM (virtual motherboard) | Guest OS | Is OS slow? | no |
| Guest OS | Business Application | Siblings | no |
| Guest OS | Kubernetes | which object is hit | no |
| ESXi host | Cluster | Sibling + Rules | no |
| Resource pool | Cluster | Sibling + Rules | no |
| Resource pool | ESXi host | limit set: room on hosts? | yes |
| VM (virtual motherboard) | ESXi host | Parent Saturation, Sibling + Rules | no |
| Datastore | ESXi host | IOPS, throughput | no |
| Port group | Distributed switch | Sibling + Rules | no |
| Port group | ESXi host | hosts of its VMs | yes |
| VM (virtual motherboard) | Resource pool | limits, shares | no |
| VM (virtual motherboard) | Datastore | disk latency | no |
| VM (virtual motherboard) | Port group | Sibling + Rules | no |
| Guest OS | VM (virtual motherboard) | Is VM slow? | no |
| Business Application | Guest OS | Is OS slow? | no |
| vSphere VM Folder | Guest OS | Is OS slow? | no |
| Kubernetes | Guest OS | Is OS slow? | no |
| Applications | Guest OS | Is OS slow? | no |
| Resource pool | Resource pool (loop) | sibling pools: shares, across hosts | no |

- Cluster to ESXi host: hosts get unequal load because of DRS balance settings, VM-host and VM-VM affinity rules, resource pools (shares, limits), EVC (CPU mode of the cluster), and hosts set up differently (BIOS, power policy, drivers, firmware).

## Boxes
| Box | Object type | Score | Source |
|---|---|---|---|
| Cluster | ClusterComputeResource | Cluster Performance (%) | [`vsphere/object-types/cluster/cluster-slow`](../../vsphere/object-types/cluster/cluster-slow.md) |
| ESXi host | HostSystem | ESXi Performance (%); a provider with no contention of its own | [`vsphere/architecture/provider-consumer`](../../vsphere/architecture/provider-consumer.md) |
| Resource pool | ResourcePool | Yes | [`vsphere/object-types/resource-pool/resource-pool-design`](../../vsphere/object-types/resource-pool/resource-pool-design.md) |
| VM (virtual motherboard) | VirtualMachine | VM Performance (%) | [`vsphere/object-types/vm/vm-performance`](../../vsphere/object-types/vm/vm-performance.md) |
| Guest OS | Windows or Linux | Guest OS Performance (%) | [`guest-os/system/guest-os-performance`](../../guest-os/system/guest-os-performance.md) |
| Business Application | Business application | Tier: average of members; application: worst tier | [`sp5-framework/performance/business-application-kpi`](business-application-kpi.md) |
| Datastore | Datastore | No score yet (gap) | [`vsphere/technology/storage/troubleshooting/vm-storage-performance-checks`](../../vsphere/technology/storage/troubleshooting/vm-storage-performance-checks.md) |
| Port group | DistributedVirtualPortgroup | No score yet (gap); spans the hosts of its VMs | [`vsphere/technology/network/vnic-rx-drops`](../../vsphere/technology/network/vnic-rx-drops.md); `catalog/objects.yaml` (VM to port group: many-to-many) |
| Distributed switch | VmwareDistributedVirtualSwitch | No score, no charts; two sides: port groups (VM), host NICs (ESXi) | `catalog/objects.yaml` |
| vSphere VM Folder | Folder | No score of its own; groups VMs: unit, department, application, tier | [`vcf-operations/dashboards/business-applications`](../../vcf-operations/dashboards/business-applications.md) |
| Kubernetes | Kubernetes cluster and its objects | No score yet | none yet |
| Applications | Applications on VMs and Kubernetes | No score yet | none yet |

## Misconceptions
- "Read the diagram top to bottom as one flow" → it is a map of relationships; each arrow is one question you ask next, and a pair has two arrows because each way asks a different one.
- "A host or cluster has its own contention" → their Performance (%) is scored from the contention of their VMs.

## Metadata
```yaml
id: sp5-framework/performance/performance-level-1
retriever_guide: how-it-works
scope: sp5-framework
technology:
- cpu
- memory
- storage
- network
pillar:
- performance
product:
- vsphere
object:
- ClusterComputeResource
- HostSystem
- ResourcePool
- VirtualMachine
- Datastore
- DistributedVirtualPortgroup
- VmwareDistributedVirtualSwitch
- Folder
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/object-types/vm/vm-performance
- guest-os/system/guest-os-performance
- sp5-framework/performance/business-application-kpi
- vsphere/technology/storage/troubleshooting/vm-storage-performance-checks
- vsphere/technology/network/vnic-rx-drops
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: Performance Management > Level 1
corrections: []
review_notes: []
status: draft
```

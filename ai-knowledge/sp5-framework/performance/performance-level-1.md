# Performance Level 1: object relationships

## Definition
- Level 1 of the performance pillar is a relationship diagram, not a flow. It is the map of the end to end performance troubleshooting: which object you look at, and which object you look at next.
- Arrow: from the object you look at to the object you look at next. The label says what you look for there.
- Cluster Performance (%), ESXi Performance (%) and Resource Pool Performance (%) are scored from the contention of their VMs. That is how they are read, not how they impact. Resource Pool Performance (%) is the average of the VM Performance (%) of the VMs in the pool and in its child pools.
- An ESXi host and a cluster perform when none of their VMs faces contention ([`vsphere/architecture/provider-consumer`](../../vsphere/architecture/provider-consumer.md), section ESXi and cluster performing). The box says what; the arrow to the next object looks for why.
- Performance is contention: a consumer waiting for a resource. A pair has two arrows when each way asks a different question. Example: ESXi slow drills down to its VMs to find the villain VM; a slow VM drills up to its host to look for saturation.
- Drill down runs from the top of the stack to the bottom: Business Application, then Guest OS, then VM.
- Green boxes have a performance score. Grey dashed boxes are in the model and have no score yet. Red arrows are relationships the host knows and VCF Operations does not expose.
- An arrow from a child up to its parent says why the child goes up. The label lists only the reasons that apply, in this order:
  - Saturation: the parent struggles and slows its children; sibling children that demand more and get more cause it.
  - Rules: a setting or configuration of the parent.
  - Health: instability of the parent; for CPU, a drop in frequency.
- A parent has an engine, rules, or neither. A parent with an engine (ESXi host, Datastore) gives Saturation and Health, and may give Rules. A parent with rules and no engine of its own (Cluster, Resource pool, Port group, Distributed switch) gives Rules; Cluster and Resource pool also give Saturation, because they share out the demand of their children. A group parent (Business Application, vSphere VM Folder) gives no reason; its upward arrow looks up siblings.
- Guest OS and VM map one to one: the VM is not the parent of the Guest OS, so the arrow from Guest OS to VM reads Contention, Rules.
- Resource pool to ESXi host is child to parent: the pool's limit is a rule, and the hosts' room is their saturation. Port group to ESXi host spans the hosts of the port group's VMs and is not child to parent.
- Level 2 flows (one per object and technology) open from a box here; see the question map in [`sp5-framework/performance/performance-management`](README.md).

## Diagram
```mermaid
%%{init: {"themeCSS": ".edgeLabel, .edgeLabel p, .edgeLabel span, .labelBkg {background-color: transparent !important;} .edgeLabel rect {fill: transparent !important; opacity: 0 !important;}"}}%%
flowchart TD
  cluster["<b>Cluster</b>"]:::green
  dvs["<b>Distributed switch</b>"]:::thin
  esxi["<b>ESXi host</b>"]:::green
  rp["<b>Resource pool</b>"]:::green
  ds["<b>Datastore</b>"]:::thin
  dsc["<b>Datastore cluster</b>"]:::thin
  pg["<b>Port group</b>"]:::thin
  vm["<b>VM (virtual motherboard)</b>"]:::green
  gos["<b>Guest OS</b>"]:::green
  app["<b>Business Application</b>"]:::green
  folder["<b>vSphere VM Folder</b>"]:::thin
  k8s["<b>Kubernetes</b>"]:::thin
  apps["<b>Applications</b>"]:::thin
  cluster -->|"Find hot spots"| esxi
  cluster -->|"Victims, Villains"| rp
  esxi -->|"pools on this host"| rp
  esxi -->|"Victims, Villains"| vm
  esxi -->|"Find hot spots"| ds
  dvs -->|"Find hot spots"| esxi
  dvs -->|"Victims, Villains"| pg
  esxi -->|"Victims, Villains"| pg
  rp -->|"Victims, Villains"| vm
  ds -->|"Victims, Villains"| vm
  pg -->|"Victims, Villains"| vm
  vm -->|"Is OS slow?"| gos
  gos -->|"Siblings"| app
  esxi -->|"Saturation, Rules"| cluster
  rp -->|"Saturation, Rules"| cluster
  rp -->|"Saturation, Rules"| esxi
  vm -->|"Saturation, Rules, Health"| esxi
  ds -->|"Victims, Villains"| esxi
  pg -->|"Rules"| dvs
  pg -->|"hosts of its VMs"| esxi
  vm -->|"Saturation, Rules"| rp
  vm -->|"Saturation, Rules, Health"| ds
  vm -->|"Rules"| pg
  gos -->|"Contention, Rules"| vm
  app -->|"Is OS slow?"| gos
  folder -->|"Is OS slow?"| gos
  k8s -->|"Is OS slow?"| gos
  apps -->|"Is OS slow?"| gos
  dsc -->|"Find hot spots"| ds
  subgraph legend["Legend"]
    direction TB
    legend1["object with a score"]:::green
    legend2["object, no score yet"]:::thin
    legend3["red arrow: host only"]:::redkey
  end
  legend1 ~~~ legend2
  legend2 ~~~ legend3
  classDef redkey fill:#fff,stroke:#c62828,stroke-width:2.5px,color:#c62828
  classDef green fill:#e4f2e0,stroke:#2e7d32,stroke-width:2px,color:#14331a
  classDef thin fill:#f1f1f1,stroke:#8a8a8a,stroke-width:2px,stroke-dasharray:7 5,color:#333333
  classDef blue fill:#e3edf9,stroke:#2a62b0,stroke-width:2px,color:#10264a
  classDef note fill:none,stroke:none,color:#222222
  linkStyle 2,7,15,19 stroke:#c62828,stroke-width:2.5px,color:#c62828
  click cluster "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click esxi "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click rp "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click vm "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
  click ds "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click pg "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click dvs "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  click folder "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  click gos "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/sp5-framework/performance/performance-level-1.md#next-flow-of-each-box" "Windows is slow or Linux is slow" _blank
```

## Relationships
| ID | From | To | What you look for there | Host knows it, VCF Operations does not show it |
|---|---|---|---|---|
| `cluster-esxi` | Cluster | ESXi host | Find hot spots | no |
| `cluster-rp` | Cluster | Resource pool | Victims, Villains | no |
| `esxi-rp` | ESXi host | Resource pool | pools on this host | yes |
| `esxi-vm` | ESXi host | VM (virtual motherboard) | Victims, Villains | no |
| `esxi-ds` | ESXi host | Datastore | Find hot spots | no |
| `dvs-esxi` | Distributed switch | ESXi host | Find hot spots | no |
| `dvs-pg` | Distributed switch | Port group | Victims, Villains | no |
| `esxi-pg` | ESXi host | Port group | Victims, Villains | yes |
| `rp-vm` | Resource pool | VM (virtual motherboard) | Victims, Villains | no |
| `ds-vm` | Datastore | VM (virtual motherboard) | Victims, Villains | no |
| `pg-vm` | Port group | VM (virtual motherboard) | Victims, Villains | no |
| `vm-gos` | VM (virtual motherboard) | Guest OS | Is OS slow? | no |
| `gos-app` | Guest OS | Business Application | Siblings | no |
| `esxi-cluster` | ESXi host | Cluster | Saturation, Rules | no |
| `rp-cluster` | Resource pool | Cluster | Saturation, Rules | no |
| `rp-esxi` | Resource pool | ESXi host | Saturation, Rules | yes |
| `vm-esxi` | VM (virtual motherboard) | ESXi host | Saturation, Rules, Health | no |
| `ds-esxi` | Datastore | ESXi host | Victims, Villains | no |
| `pg-dvs` | Port group | Distributed switch | Rules | no |
| `pg-esxi` | Port group | ESXi host | hosts of its VMs | yes |
| `vm-rp` | VM (virtual motherboard) | Resource pool | Saturation, Rules | no |
| `vm-ds` | VM (virtual motherboard) | Datastore | Saturation, Rules, Health | no |
| `vm-pg` | VM (virtual motherboard) | Port group | Rules | no |
| `gos-vm` | Guest OS | VM (virtual motherboard) | Contention, Rules | no |
| `app-gos` | Business Application | Guest OS | Is OS slow? | no |
| `folder-gos` | vSphere VM Folder | Guest OS | Is OS slow? | no |
| `k8s-gos` | Kubernetes | Guest OS | Is OS slow? | no |
| `apps-gos` | Applications | Guest OS | Is OS slow? | no |
| `dsc-ds` | Datastore cluster | Datastore | Find hot spots | no |

- Cluster to ESXi host: hosts get unequal load because of DRS balance settings, VM-host and VM-VM affinity rules, resource pools (shares, limits), EVC (CPU mode of the cluster), and hosts set up differently (BIOS, power policy, drivers, firmware).

## Boxes
The chart boxes show only the object name. Everything else about an object is in this table.

| Box | Object type | Role |
|---|---|---|
| Cluster | ClusterComputeResource | Places the load of its hosts and pools (DRS) |
| ESXi host | HostSystem | Provider with no contention of its own; a hot host or bad physical network hurts VMs |
| Resource pool | ResourcePool | Spans the hosts of its VMs; limits and shares starve VMs while room is left |
| VM (virtual motherboard) | VirtualMachine | Contention of vCPU, memory, disk and network |
| Guest OS | Windows or Linux | Slow inside the OS, or caused by the VM |
| Business Application | Business application | Tier score is the average of its members, the VM Guest OS KPI for a VM; the application score is the worst of its Kubernetes namespaces and VM tiers |
| Datastore | Datastore | Parent with an engine: the file system is passive, the engine is the array behind a LUN, or vSAN on its ESXi hosts; disk latency reaches the VM |
| Datastore cluster | StoragePod | In the model, no line yet: vSAN is the priority for VMware Cloud Foundation |
| Port group | DistributedVirtualPortgroup | Spans the hosts of its VMs; Rx drops have their own flow |
| Distributed switch | VmwareDistributedVirtualSwitch | Two sides: port groups (VM) and host NICs (ESXi) |
| vSphere VM Folder | Folder | Groups VMs: unit, department, application, tier |
| Kubernetes | Kubernetes cluster and its objects | Kubernetes cluster and its objects |
| Applications | Applications on VMs and Kubernetes | Applications on VMs and Kubernetes |

| Box | Score | Source |
|---|---|---|
| Cluster | Cluster Performance (%) | [`vsphere/object-types/cluster/cluster-slow`](../../vsphere/object-types/cluster/cluster-slow.md) |
| ESXi host | ESXi Performance (%) | [`vsphere/architecture/provider-consumer`](../../vsphere/architecture/provider-consumer.md) |
| Resource pool | Resource Pool Performance (%) | [`vsphere/object-types/resource-pool/resource-pool-design`](../../vsphere/object-types/resource-pool/resource-pool-design.md) |
| VM (virtual motherboard) | VM Performance (%) | [`vsphere/object-types/vm/vm-performance`](../../vsphere/object-types/vm/vm-performance.md) |
| Guest OS | Guest OS Performance (%) | [`guest-os/system/guest-os-performance`](../../guest-os/system/guest-os-performance.md) |
| Business Application | Tier and application scores | [`sp5-framework/performance/business-application-kpi`](business-application-kpi.md) |
| Datastore | No score yet (gap) | [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../vsphere/technology/storage/troubleshooting/vm-storage-slow.md) |
| Datastore cluster | No score yet | none yet |
| Port group | No score yet (gap) | [`vsphere/technology/network/vm-network-slow`](../../vsphere/technology/network/vm-network-slow.md); `catalog/objects.yaml` (VM to port group: many-to-many) |
| Distributed switch | No score, no charts | `catalog/objects.yaml` |
| vSphere VM Folder | No score of its own | [`vcf-operations/dashboards/business-applications`](../../vcf-operations/dashboards/business-applications.md) |
| Kubernetes | No score yet | none yet |
| Applications | No score yet | none yet |

## Next flow of each box
- In the chart, a click on a box with one Level 2 flow opens that flow. A click on the Guest OS box opens this section, because a box holds one link and Guest OS has two flows. A box with no Level 2 flow stays plain.
- Cluster: [`vsphere/object-types/cluster/cluster-slow`](../../vsphere/object-types/cluster/cluster-slow.md).
- ESXi host: [`vsphere/object-types/esxi/esxi-slow`](../../vsphere/object-types/esxi/esxi-slow.md).
- Resource pool: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../vsphere/object-types/resource-pool/resource-pool-slow.md).
- VM (virtual motherboard): [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../vsphere/object-types/vm/troubleshooting/vm-slow.md).
- Guest OS: two flows, one for each operating system. [`guest-os/system/troubleshooting/ms-windows-slow`](../../guest-os/system/troubleshooting/ms-windows-slow.md) and [`guest-os/system/troubleshooting/linux-os-slow`](../../guest-os/system/troubleshooting/linux-os-slow.md).
- Datastore: [`vsphere/object-types/datastore/datastore-slow`](../../vsphere/object-types/datastore/datastore-slow.md).
- Port group: [`vsphere/object-types/distributed-port-group/port-group-slow`](../../vsphere/object-types/distributed-port-group/port-group-slow.md).
- Distributed switch: [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../../vsphere/object-types/distributed-switch/distributed-switch-slow.md).
- vSphere VM Folder: [`vsphere/object-types/vm-folder/vm-folder-slow`](../../vsphere/object-types/vm-folder/vm-folder-slow.md).
- Datastore cluster, Business Application, Kubernetes, Applications: no Level 2 flow yet.

## Misconceptions
- "Read the diagram top to bottom as one flow" → it is a map of relationships; each arrow is one question you ask next, and a pair has two arrows because each way asks a different one.
- "A host, cluster or resource pool has its own contention" → their Performance (%) is scored from the contention of their VMs.
- "The folder has no counter and no control, so there is nothing to troubleshoot" → the folder is a group: the counters of its VMs and what they share are the checks.
- "The VMs of the folder are slow, so the folder is the cause" → a folder holds no setting that changes performance; what the VMs share is the cause.

## Metadata
```yaml
id: sp5-framework/performance/performance-level-1
retriever_guide: how-it-works
up_front: 'The folder has no counter and no control, so there is nothing to troubleshoot'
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
nodes:
- {id: cluster, name: "Cluster", type: ClusterComputeResource}
- {id: dvs, name: "Distributed switch", type: VmwareDistributedVirtualSwitch}
- {id: esxi, name: "ESXi host", type: HostSystem}
- {id: rp, name: "Resource pool", type: ResourcePool}
- {id: ds, name: "Datastore", type: Datastore}
- {id: dsc, name: "Datastore cluster", type: StoragePod}
- {id: pg, name: "Port group", type: DistributedVirtualPortgroup}
- {id: vm, name: "VM (virtual motherboard)", type: VirtualMachine}
- {id: gos, name: "Guest OS", type: null}
- {id: app, name: "Business Application", type: null}
- {id: folder, name: "vSphere VM Folder", type: Folder}
- {id: k8s, name: "Kubernetes", type: null}
- {id: apps, name: "Applications", type: null}
relationships:
- {id: cluster-esxi, from: cluster, to: esxi, question: "Find hot spots", host_only: false}
- {id: cluster-rp, from: cluster, to: rp, question: "Victims, Villains", host_only: false}
- {id: esxi-rp, from: esxi, to: rp, question: "pools on this host", host_only: true}
- {id: esxi-vm, from: esxi, to: vm, question: "Victims, Villains", host_only: false}
- {id: esxi-ds, from: esxi, to: ds, question: "Find hot spots", host_only: false}
- {id: dvs-esxi, from: dvs, to: esxi, question: "Find hot spots", host_only: false}
- {id: dvs-pg, from: dvs, to: pg, question: "Victims, Villains", host_only: false}
- {id: esxi-pg, from: esxi, to: pg, question: "Victims, Villains", host_only: true}
- {id: rp-vm, from: rp, to: vm, question: "Victims, Villains", host_only: false}
- {id: ds-vm, from: ds, to: vm, question: "Victims, Villains", host_only: false}
- {id: pg-vm, from: pg, to: vm, question: "Victims, Villains", host_only: false}
- {id: vm-gos, from: vm, to: gos, question: "Is OS slow?", host_only: false}
- {id: gos-app, from: gos, to: app, question: "Siblings", host_only: false}
- {id: esxi-cluster, from: esxi, to: cluster, question: "Saturation, Rules", host_only: false}
- {id: rp-cluster, from: rp, to: cluster, question: "Saturation, Rules", host_only: false}
- {id: rp-esxi, from: rp, to: esxi, question: "Saturation, Rules", host_only: true}
- {id: vm-esxi, from: vm, to: esxi, question: "Saturation, Rules, Health", host_only: false}
- {id: ds-esxi, from: ds, to: esxi, question: "Victims, Villains", host_only: false}
- {id: pg-dvs, from: pg, to: dvs, question: "Rules", host_only: false}
- {id: pg-esxi, from: pg, to: esxi, question: "hosts of its VMs", host_only: true}
- {id: vm-rp, from: vm, to: rp, question: "Saturation, Rules", host_only: false}
- {id: vm-ds, from: vm, to: ds, question: "Saturation, Rules, Health", host_only: false}
- {id: vm-pg, from: vm, to: pg, question: "Rules", host_only: false}
- {id: gos-vm, from: gos, to: vm, question: "Contention, Rules", host_only: false}
- {id: app-gos, from: app, to: gos, question: "Is OS slow?", host_only: false}
- {id: folder-gos, from: folder, to: gos, question: "Is OS slow?", host_only: false}
- {id: k8s-gos, from: k8s, to: gos, question: "Is OS slow?", host_only: false}
- {id: apps-gos, from: apps, to: gos, question: "Is OS slow?", host_only: false}
- {id: dsc-ds, from: dsc, to: ds, question: "Find hot spots", host_only: false}
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/resource-pool/resource-pool-design
- vsphere/object-types/vm/vm-performance
- guest-os/system/guest-os-performance
- sp5-framework/performance/business-application-kpi
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/network/vm-network-slow
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: Performance Management > Level 1
corrections: []
review_notes: []
status: draft
```

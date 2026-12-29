# Repository map

Where each thing lives. For people; not indexed. How the parts work together: [ARCHITECTURE.md](ARCHITECTURE.md), section Repository.

## Root
| File | For |
|---|---|
| [README.md](README.md) | What Agent E2 is, in one page |
| [MISSION.md](MISSION.md) | Why a small local model can win; requirements; risks |
| [ARCHITECTURE.md](ARCHITECTURE.md) | The whole system: repository, parts, modes, query flow |
| [`images/`](images) | Diagrams of the root documents: `product-architecture.svg` (ARCHITECTURE.md, section Product), drawn by [`project/tools/product_diagram.py`](project/tools/product_diagram.py); `knowledge-structure.svg` (KNOWLEDGE-ENGINEERING.md, section 2), drawn by [`project/tools/knowledge_diagram.py`](project/tools/knowledge_diagram.py). Five more, drawn by [`project/tools/document_diagrams.py`](project/tools/document_diagrams.py): `knowledge-workflow`, `knowledge-paths`, `file-as-model-sees`, `source-to-reviewed` (KNOWLEDGE-ENGINEERING.md), `repository-groups` (ARCHITECTURE.md). Not indexed |
| [KNOWLEDGE-ENGINEERING.md](KNOWLEDGE-ENGINEERING.md) | The knowledge design: where knowledge lives, forms, Level 400 and misconceptions. Rules: [`project/knowledge-rules/`](project/knowledge-rules) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to add or change a file |
| [CLAUDE.md](CLAUDE.md) | How Claude works in this repository |
| [SECURITY.md](SECURITY.md) | Security policy |

## Product: deployed to the site
| Folder | Holds |
|---|---|
| `ai-knowledge/` | What Agent E2 reads. The only indexed folder. Placement rules: [project/knowledge-rules/placement.md](project/knowledge-rules/placement.md) |
| [`human-knowledge/`](human-knowledge/README.md) | The author's own text, shown on isvara.io. Never indexed |
| [`ai-knowledge/catalog/`](ai-knowledge/catalog) | Exact data in YAML, read by code: vCenter counters, esxtop fields, object model, thresholds (performance KPI, capacity models and decisions, alerts), user terms |
| [`ai-knowledge/sp5-framework/`](ai-knowledge/sp5-framework) | The method: how to operate VCF, the SP5 Framework (source: Private Cloud Management by Iwan Rahabok). `concepts/`: across pillars (overview, health check, class of service, modelling). `observability/`: how to read telemetry. `outputs/`: alerts, dashboards, reports, NOC live screen. `performance/`, `capacity/`: one pillar each |
| [`ai-knowledge/vsphere/architecture/`](ai-knowledge/vsphere/architecture) | vSphere design every metric follows from: provider and consumer, VM vs Guest OS realms, overhead, resource controls |
| [`ai-knowledge/vsphere/technology/`](ai-knowledge/vsphere/technology) | One technology at a time (`cpu`, `memory`, `storage`, `network`, `gpu`): how it works, metrics per object, what to set, troubleshooting and decision trees within that technology |
| [`ai-knowledge/vsphere/object-types/`](ai-knowledge/vsphere/object-types) | One folder per object type (`vm`, `esxi`, `cluster`, `resource-pool`, `datastore`, `datastore-cluster`, `distributed-switch`, `distributed-port-group`): what combines technologies, KPIs, models, the object's alerts (`<object>-alerts`), its health check (`<object>-health-check`), troubleshooting and decision trees on that object |
| [`ai-knowledge/vsphere/tools/`](ai-knowledge/vsphere/tools) | How esxtop and the vSphere Client show the counters |
| [`ai-knowledge/vcf-operations/`](ai-knowledge/vcf-operations) | The product VCF Operations: its role, `features/`, `dashboards/` and the report suite as built in it, and how an alert definition works (`alert-definitions`). How to design them is method (`sp5-framework/outputs/`); metrics it computes about vSphere objects live with those objects |
| [`ai-knowledge/guest-os/`](ai-knowledge/guest-os) | Windows and Linux: a separate realm from the VM; the hypervisor neither sees nor controls it. The Guest OS alerts: `guest-os-alerts` |
| [`ai-knowledge/glossary.md`](ai-knowledge/glossary.md) | The agent's vocabulary |
| `harness/` | The agent (six stages: case, reading plan, compute, ask, answer, check) and its tools: retrieval, catalog, calculator, verifier, web; the planning calculator is built but not yet called by the agent; the flow executor is parked (R-E2-096). [README](harness/README.md), [AGENT.md](harness/AGENT.md) |

## Flows
A flow is an expert's order of checks. Three kinds, named by `retriever_guide` (health-check, troubleshooting, decision-tree); the agent finds them by that metadata, wherever the file sits: the reading plan puts the best flow of the question's kind first (tier 1, [harness/AGENT.md](harness/AGENT.md), section 4.2), and the model follows its numbered steps. Code taking the branches is parked (R-E2-096). Lint ([`project/tools/rules_check.py`](project/tools/rules_check.py)) fails when a flow file is missing from the tables below, and the map of hand-offs at the end is generated. What each kind is: [Health check](ai-knowledge/sp5-framework/concepts/health-check.md); the word: [glossary](ai-knowledge/glossary.md), entry Flow. Placement: a flow sits at its entry point, the object and layer where the symptom or question is stated, and hands off to another flow at an object or realm boundary ([placement.md](project/knowledge-rules/placement.md), Flows). Lint checks that these tables list every flow and that the map of hand-offs below is current.

### Health checks: is this object healthy?
Started by a schedule or a request, never by a problem. Always on one object type, never on a technology or a pillar; every pillar in order: availability, performance, security, capacity. The performance check of an object is a flow of its own, the performance health check, because it holds many checks: it rules out a problem, then prevents the next one. The parent includes its children, except across a realm (the Guest OS is not part of the VM or host check). A failed step opens a troubleshooting flow.

| Object | File |
|---|---|
| VM | [`vsphere/object-types/vm/vm-health-check`](ai-knowledge/vsphere/object-types/vm/vm-health-check.md) |
| VM, performance only | [`vsphere/object-types/vm/vm-performance-health-check`](ai-knowledge/vsphere/object-types/vm/vm-performance-health-check.md) |
| ESXi host | [`vsphere/object-types/esxi/esxi-health-check`](ai-knowledge/vsphere/object-types/esxi/esxi-health-check.md) |
| ESXi host, performance only | [`vsphere/object-types/esxi/esxi-performance-health-check`](ai-knowledge/vsphere/object-types/esxi/esxi-performance-health-check.md) |
| vSphere cluster | [`vsphere/object-types/cluster/cluster-health-check`](ai-knowledge/vsphere/object-types/cluster/cluster-health-check.md) |
| vSphere cluster, performance only | [`vsphere/object-types/cluster/cluster-performance-health-check`](ai-knowledge/vsphere/object-types/cluster/cluster-performance-health-check.md) |
| Resource pool, performance only | [`vsphere/object-types/resource-pool/resource-pool-performance-health-check`](ai-knowledge/vsphere/object-types/resource-pool/resource-pool-performance-health-check.md) |
| Datastore, performance only | [`vsphere/object-types/datastore/datastore-performance-health-check`](ai-knowledge/vsphere/object-types/datastore/datastore-performance-health-check.md) |
| Distributed port group, performance only | [`vsphere/object-types/distributed-port-group/port-group-performance-health-check`](ai-knowledge/vsphere/object-types/distributed-port-group/port-group-performance-health-check.md) |
| Distributed switch, performance only | [`vsphere/object-types/distributed-switch/distributed-switch-performance-health-check`](ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-performance-health-check.md) |
| VM folder, performance only | [`vsphere/object-types/vm-folder/vm-folder-performance-health-check`](ai-knowledge/vsphere/object-types/vm-folder/vm-folder-performance-health-check.md) |
| Windows, performance only | [`guest-os/system/ms-windows-performance-health-check`](ai-knowledge/guest-os/system/ms-windows-performance-health-check.md) |
| Linux, performance only | [`guest-os/system/linux-os-performance-health-check`](ai-knowledge/guest-os/system/linux-os-performance-health-check.md) |

### Troubleshooting: why is it down or slow?
Started by a known problem: a complaint, an alert, or a failed health check step. Start a performance complaint at the VM slow flow.

| Symptom | File |
|---|---|
| Users say the VM is slow | [`vsphere/object-types/vm/troubleshooting/vm-slow`](ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md) |
| Windows is slow (step 2.1 of VM slow) | [`guest-os/system/troubleshooting/ms-windows-slow`](ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md) |
| Linux is slow (step 2.1 of VM slow) | [`guest-os/system/troubleshooting/linux-os-slow`](ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md) |
| VM CPU slow | [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md) |
| ESXi CPU slow | [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md) |
| Resource pool CPU slow | [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md) |
| Cluster CPU slow | [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md) |
| Guest OS CPU queue is high | [`guest-os/cpu/guest-os-cpu-queue-high`](ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md) |
| VM Memory slow | [`vsphere/technology/memory/vm-memory-slow`](ai-knowledge/vsphere/technology/memory/vm-memory-slow.md) |
| ESXi Memory slow | [`vsphere/technology/memory/esxi-memory-slow`](ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md) |
| Resource pool Memory slow | [`vsphere/technology/memory/resource-pool-memory-slow`](ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md) |
| Cluster Memory slow | [`vsphere/technology/memory/cluster-memory-slow`](ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md) |
| Guest OS memory is under pressure | [`guest-os/memory/guest-os-memory-pressure`](ai-knowledge/guest-os/memory/guest-os-memory-pressure.md) |
| VM Storage slow | [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md) |
| ESXi Storage slow | [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md) |
| Cluster Storage slow | [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md) |
| VM Network slow | [`vsphere/technology/network/vm-network-slow`](ai-knowledge/vsphere/technology/network/vm-network-slow.md) |
| ESXi Network slow | [`vsphere/technology/network/esxi-network-slow`](ai-knowledge/vsphere/technology/network/esxi-network-slow.md) |
| Cluster Network slow | [`vsphere/technology/network/cluster-network-slow`](ai-knowledge/vsphere/technology/network/cluster-network-slow.md) |
| Cluster is slow | [`vsphere/object-types/cluster/cluster-slow`](ai-knowledge/vsphere/object-types/cluster/cluster-slow.md) |
| ESXi host is slow | [`vsphere/object-types/esxi/esxi-slow`](ai-knowledge/vsphere/object-types/esxi/esxi-slow.md) |
| Resource pool is slow | [`vsphere/object-types/resource-pool/resource-pool-slow`](ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md) |
| Datastore is slow | [`vsphere/object-types/datastore/datastore-slow`](ai-knowledge/vsphere/object-types/datastore/datastore-slow.md) |
| Port group is slow | [`vsphere/object-types/distributed-port-group/port-group-slow`](ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md) |
| Distributed switch is slow | [`vsphere/object-types/distributed-switch/distributed-switch-slow`](ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md) |
| VM folder is slow | [`vsphere/object-types/vm-folder/vm-folder-slow`](ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md) |
| VM starved of resources in a DRS cluster | [`vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster`](ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md) |

### Decision trees: can it, should it, how much?
Started by one operational question; ends in a choice to act, with its reason. Not a health check, even when a health check step reads its result.

| Question | File |
|---|---|
| Can this cluster take more VMs? | [`vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms`](ai-knowledge/vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms.md) |
| Does this ESXi host have CPU headroom? | [`vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom`](ai-knowledge/vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom.md) |
| Does this VM need more vCPUs? | [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md) |
| Should this large, idle VM be downsized? | [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md) |
| Is memory overcommit affecting this VM? | [`vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm`](ai-knowledge/vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm.md) |
| Can this cluster take a host out? | [`vsphere/object-types/cluster/decision-tree/can-cluster-take-a-host-out`](ai-knowledge/vsphere/object-types/cluster/decision-tree/can-cluster-take-a-host-out.md) |
| Is memory tiering slowing this host? | [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md) |
| Will this datastore run out of space? | [`vsphere/technology/storage/datastore-space-headroom`](ai-knowledge/vsphere/technology/storage/datastore-space-headroom.md) |

### Map of hand-offs
Generated by [`project/tools/flow_map_diagram.py`](project/tools/flow_map_diagram.py) from the steps of each flow; do not edit by hand. A box is a flow file; click it to open the file. An arrow is a step that opens or hands off to another flow ([placement.md](project/knowledge-rules/placement.md), Flows).

```mermaid
flowchart LR
  subgraph health_check["Health checks"]
    F2["linux-os-performance-health-check"]
    F3["ms-windows-performance-health-check"]
    F6["cluster-health-check"]
    F7["cluster-performance-health-check"]
    F11["datastore-performance-health-check"]
    F13["port-group-performance-health-check"]
    F15["distributed-switch-performance-health-check"]
    F17["esxi-health-check"]
    F18["esxi-performance-health-check"]
    F20["resource-pool-performance-health-check"]
    F22["vm-folder-performance-health-check"]
    F26["vm-health-check"]
    F27["vm-performance-health-check"]
  end
  subgraph troubleshooting["Troubleshooting"]
    F0["guest-os-cpu-queue-high"]
    F1["guest-os-memory-pressure"]
    F4["linux-os-slow"]
    F5["ms-windows-slow"]
    F8["cluster-slow"]
    F12["datastore-slow"]
    F14["port-group-slow"]
    F16["distributed-switch-slow"]
    F19["esxi-slow"]
    F21["resource-pool-slow"]
    F23["vm-folder-slow"]
    F24["vm-insufficient-resources-in-drs-cluster"]
    F25["vm-slow"]
    F31["cluster-cpu-slow"]
    F32["esxi-cpu-slow"]
    F33["resource-pool-cpu-slow"]
    F34["vm-cpu-slow"]
    F35["cluster-memory-slow"]
    F38["esxi-memory-slow"]
    F39["resource-pool-memory-slow"]
    F40["vm-memory-slow"]
    F41["cluster-network-slow"]
    F42["esxi-network-slow"]
    F43["vm-network-slow"]
    F45["cluster-storage-slow"]
    F46["esxi-storage-slow"]
    F47["vm-storage-slow"]
  end
  subgraph decision_tree["Decision trees"]
    F9["can-cluster-take-a-host-out"]
    F10["can-cluster-take-more-vms"]
    F28["host-cpu-capacity-headroom"]
    F29["oversized-vm-downsizing"]
    F30["vm-needs-more-vcpus"]
    F36["is-memory-tiering-slowing-host"]
    F37["is-overcommit-affecting-vm"]
    F44["datastore-space-headroom"]
  end
  F0 --> F23
  F0 --> F30
  F0 --> F34
  F1 --> F23
  F1 --> F40
  F2 --> F4
  F3 --> F5
  F4 --> F0
  F4 --> F1
  F4 --> F23
  F4 --> F25
  F5 --> F0
  F5 --> F1
  F5 --> F23
  F5 --> F25
  F6 --> F7
  F6 --> F10
  F6 --> F24
  F6 --> F29
  F7 --> F8
  F8 --> F19
  F8 --> F21
  F8 --> F31
  F8 --> F35
  F8 --> F41
  F8 --> F45
  F11 --> F12
  F12 --> F19
  F12 --> F46
  F12 --> F47
  F13 --> F14
  F14 --> F16
  F14 --> F19
  F14 --> F25
  F14 --> F43
  F15 --> F16
  F16 --> F14
  F16 --> F19
  F17 --> F6
  F17 --> F18
  F17 --> F28
  F18 --> F19
  F19 --> F12
  F19 --> F14
  F19 --> F21
  F19 --> F25
  F19 --> F32
  F19 --> F38
  F19 --> F40
  F19 --> F42
  F19 --> F46
  F20 --> F21
  F21 --> F8
  F21 --> F19
  F21 --> F25
  F21 --> F33
  F21 --> F39
  F21 --> F40
  F22 --> F23
  F23 --> F4
  F23 --> F5
  F24 --> F19
  F24 --> F21
  F24 --> F34
  F24 --> F40
  F25 --> F4
  F25 --> F5
  F25 --> F34
  F25 --> F40
  F25 --> F43
  F25 --> F47
  F26 --> F27
  F27 --> F25
  F28 --> F32
  F30 --> F34
  F31 --> F32
  F31 --> F33
  F31 --> F45
  F32 --> F31
  F32 --> F33
  F32 --> F34
  F33 --> F31
  F33 --> F32
  F33 --> F34
  F34 --> F4
  F34 --> F5
  F34 --> F30
  F34 --> F32
  F34 --> F33
  F34 --> F47
  F35 --> F36
  F35 --> F38
  F35 --> F39
  F38 --> F35
  F38 --> F36
  F38 --> F39
  F38 --> F40
  F38 --> F46
  F39 --> F35
  F39 --> F38
  F39 --> F40
  F40 --> F1
  F40 --> F36
  F40 --> F38
  F40 --> F39
  F40 --> F47
  F41 --> F42
  F42 --> F41
  F43 --> F14
  F43 --> F42
  F45 --> F41
  F45 --> F46
  F46 --> F42
  F46 --> F45
  F47 --> F12
  F47 --> F25
  F47 --> F46
  click F0 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md" "Guest OS CPU queue is high" _blank
  click F1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/memory/guest-os-memory-pressure.md" "Guest OS memory is under pressure" _blank
  click F2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/linux-os-performance-health-check.md" "Linux: performance health check" _blank
  click F3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/ms-windows-performance-health-check.md" "Windows: performance health check" _blank
  click F4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
  click F5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click F6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-health-check.md" "vSphere cluster: health check" _blank
  click F7 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-performance-health-check.md" "Cluster: performance health check" _blank
  click F8 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-slow.md" "Cluster is slow" _blank
  click F9 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/decision-tree/can-cluster-take-a-host-out.md" "Can this cluster take a host out?" _blank
  click F10 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/decision-tree/can-cluster-take-more-vms.md" "Can this cluster take more VMs?" _blank
  click F11 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-performance-health-check.md" "Datastore: performance health check" _blank
  click F12 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click F13 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-performance-health-check.md" "Port group: performance health check" _blank
  click F14 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click F15 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-performance-health-check.md" "Distributed switch: performance health check" _blank
  click F16 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  click F17 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-health-check.md" "ESXi: health check" _blank
  click F18 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-performance-health-check.md" "ESXi host: performance health check" _blank
  click F19 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click F20 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-performance-health-check.md" "Resource pool: performance health check" _blank
  click F21 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  click F22 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-performance-health-check.md" "VM folder: performance health check" _blank
  click F23 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md" "VM folder is slow" _blank
  click F24 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md" "VM starved of resources in a DRS cluster" _blank
  click F25 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
  click F26 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-health-check.md" "VM: health check" _blank
  click F27 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-performance-health-check.md" "VM: performance health check" _blank
  click F28 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom.md" "Does this ESXi host have CPU headroom?" _blank
  click F29 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md" "Downsizing a large, idle VM" _blank
  click F30 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md" "Does this VM need more vCPUs?" _blank
  click F31 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
  click F32 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click F33 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  click F34 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click F35 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
  click F36 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  click F37 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm.md" "Is memory overcommit affecting this VM?" _blank
  click F38 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click F39 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click F40 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click F41 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
  click F42 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click F43 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click F44 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/datastore-space-headroom.md" "Will this datastore run out of space?" _blank
  click F45 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md" "Cluster Storage slow" _blank
  click F46 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click F47 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
```

## Proof: not deployed
| Folder | Holds |
|---|---|
| [`benchmark/questions/`](benchmark/questions) | Questions with answer keys. Never indexed. Template: [`benchmark/_templates/question.md`](benchmark/_templates/question.md) |
| [`benchmark/runner/`](benchmark/runner) | Runner (one file per job, named by it: `run_executor.py`, `round_executor.py`, `round_alive_check.py`), retrieval check (`retrieval_check.py`), topic check (`topic_check.py`, `topic_check_pairs.yaml`), screen answer check (`screen_answer_check.py`, `screen_answer_check.yaml`, `screen_answer_check_pages.json`), flow steps check (`flow_steps_check.py`), config |
| [`benchmark/results/`](benchmark/results) | One folder per run (`<date>-<model>`), [`README.md`](benchmark/results/README.md) (the analysis of all runs) and the retrieval check outputs (`retrieval-<date>/`) |
| [`benchmark/RUN.md`](benchmark/RUN.md) | How to run a benchmark round: prompt, approvals, time, cost |
| `benchmark/*.md` | [design](benchmark/design.md), [models](benchmark/models.md), [live test](benchmark/live-test.md), [retrieval check](benchmark/retrieval-check.md), [free-text rubric](benchmark/free-text-rubric.md) (for the grader of the answer set, R-E2-005) |

## Project: not deployed
| Folder | Holds |
|---|---|
| [`project/README.md`](project/README.md) | What the project folder holds |
| [`project/plan.md`](project/plan.md) | Milestones, open work. Read first |
| [`project/requirements/`](project/requirements) | This repository's requirements for release 1.0, each with its test scenarios; the workspace's ROADMAP.md names the milestone of each |
| [`project/consultations.md`](project/consultations.md) | The consultations Agent E2 is to lead after 1.0: capacity planning first, then 14 more, one entry each, for the author to edit |
| [`project/author-questions.md`](project/author-questions.md), [`project/author-questions-resolved.md`](project/author-questions-resolved.md) | Open questions for the author (Release 1.0, Future release); answered ones, kept as history |
| [`project/design-thresholds.md`](project/design-thresholds.md) | Threshold catalog design: use cases, files, fields. Proposal |
| [`project/demo-site/`](project/demo-site) | Demo scenarios: one folder each, with its steps, gate and recorded results. Built by `demo_page_builder.py` |
| [`project/question-bank-audit-2026-11-15.md`](project/question-bank-audit-2026-11-15.md) | Audit of every benchmark key against the knowledge base, for the author |
| [`project/review-memory-flows/`](project/review-memory-flows) | Review of the memory flows: findings and proposed change for each step |
| [`project/review-cpu-flows/`](project/review-cpu-flows) | Review of the CPU flows: findings and proposed change for each step |
| [`project/sibling-check-plan.md`](project/sibling-check-plan.md) | Plan of the check "Am I alone?": flow, place, parent flow |
| [`project/question-pairing-2026-11-14.md`](project/question-pairing-2026-11-14.md) | Theory and practical question pairs: audit and plan |
| [`project/practical-questions-as-exports-2026-11-15.md`](project/practical-questions-as-exports-2026-11-15.md) | Practical questions answered from exports in place of screenshots |
| [`project/terms.md`](project/terms.md) | Repository terms (words to avoid when writing knowledge: [`project/knowledge-rules/vocabulary.md`](project/knowledge-rules/vocabulary.md)) |
| [`project/sources/`](project/sources) | Source documents: book chapters, vendor PDFs, technical notes. The author adds them; Claude may edit them |
| [`project/knowledge-rules/`](project/knowledge-rules) | Rules for knowledge files, one module each: placement, flows, metadata, thresholds, writing, terminology, vocabulary (words to avoid) |
| [`project/templates/`](project/templates) | Templates for knowledge files: concept, metric, configuration, alerts (one object type), screen, and the flow kinds (health check, performance health check, troubleshooting, decision tree) |
| [`project/tools/`](project/tools) | `rules_check.py` and `rules_check_values.yaml` (checks and allowed values), `link_rewriter.py` and `moved_ids.yaml` (old file ids → current ids), `markdown_tidy.py`, `kpi_csv_sync.py`, `author_replies.py`, `question_renumber.py`, `question_coverage.py` (what the question set covers: counts per tag value), `product_diagram.py` (the Product diagram of ARCHITECTURE.md), `knowledge_diagram.py` (the knowledge diagram of KNOWLEDGE-ENGINEERING.md), `document_diagrams.py` and `diagram_kit.py` (the other diagrams of the root documents and their shared helpers), `diagram_text.py` (the text of each SVG diagram, generated under its image; lint checks it), `model_view.py` (what the model gets from a knowledge file, for review), `flow_map_diagram.py` (the map of hand-offs between flows, section Flows), `flow_files.py` (the performance flow files by conversion batch, with their state and size) |

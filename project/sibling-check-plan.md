# Plan: "Am I alone?" in troubleshooting flows

For the author, who reviews it before any flow changes, and for the builder. Not indexed. The rule is R-E2-103 in [flow-structure.md](requirements/flow-structure.md); the form of the step is in the template [troubleshooting.md](templates/troubleshooting.md). No flow has changed yet.

## Summary

- The check: when a counter is high on one object, read the same counter on its siblings. If they have it too, open the flow of the parent they share.
- Of the 27 troubleshooting flows, 17 need the step, 3 ask it through the flows they open, and 7 need none.
- Two flows check one counter only: VM CPU slow (Other Wait) and ESXi Storage slow (device latency).
- Some flows ask late, in the cause phase. The step moves up and the late one goes.
- One gap in a parent's flow: ESXi CPU slow does not read Other Wait. It gains that reading in the first batch.

## Example: VM CPU slow

Step 1.2 reads Ready, Co-stop, Overlap and Other Wait. The new step follows it, and step 3.2 goes.

```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S12["1.2 Contention"] -->|a counter is not green| S121["1.2.1 Am I alone?"]
  S121 -->|VMs of the same host affected| TE(["Next object: ESXi CPU slow"])
  S121 -->|VMs of the same pool affected| TP(["Next object: Resource pool CPU slow"])
  S121 -->|alone: Ready, Co-stop or Overlap| P2["Phase 2. Cause"]
  S121 -->|alone: Other Wait| P3["Phase 3. Other Wait"]
  class TE,TP detail
```

Proposed text of the step:

> 1.2.1 Am I alone? (VirtualMachine).
> - Do this step only when a counter of Contention is not green.
> - Read each counter that is not green on the other busy VMs of the same ESXi host, and on the other busy VMs of the same resource pool, over the same period.
> - If VMs of the host are affected, in more than one pool, open ESXi CPU slow.
> - If VMs of the pool are affected, on more than one host, open Resource pool CPU slow.
> - If the affected VMs share both the host and the pool, read the VMs of the other pools on the host. If those are affected too, open ESXi CPU slow. If not, open Resource pool CPU slow.
> - If that flow opened this one, use its result and do not open it again.
> - If this VM is alone, no other VM is busy, this VM is clearly worse than the others, or the parent's flow found no cause: Ready, Co-stop or Overlap leads to phase 2, and Other Wait leads to phase 3.

Three points for the builder:
- An idle VM can show a high Other Wait on some ESXi builds. Step 3.1.1 (ESXi build) finds it. The step says to do 3.1 and 3.1.1 before it opens the host's flow for Other Wait.
- A pool acts on Ready and Co-stop through its limit and shares. No knowledge file says that a pool causes Overlap or Other Wait. For these two, affected VMs of one pool on many hosts lead to phase 2 or phase 3, where the snapshot and backup checks are.
- A wide VM with green counters still goes from step 1.2 to the NUMA check of phase 2. That arrow stays.

What each result suggests:

| High counter | VMs of the host too | VMs of the pool too | Only this VM |
|---|---|---|---|
| Ready | Too few free threads, on the host or one NUMA node | Limit; shares on a busy host | Its own limit, shares or affinity |
| Co-stop | A vCPU waits for a thread | Limit | Its size; its snapshot |
| Overlap | Kernel IO work, also for other VMs | None | Its own IO |
| Other Wait | ESXi build; a driver | None known | Its snapshot; a vMotion |

- The host and pool columns follow entry 3.2 of the [CPU review](review-cpu-flows/vm-cpu-slow.md), which pull request 800 updates.
- Sourced: Overlap from kernel IO work ([overlap.md](../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/overlap.md)), and Co-stop from the Ready of a sibling vCPU ([co-stop.md](../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/co-stop.md)).
- The other cells are judgement. The one with the least evidence is Other Wait.
- The builder looks for a source for each judgement cell. The step uses only what a source or the author confirms.

## Flows that need the step

The step number is the place on `main` today. The builder takes the next free number if a flow has changed since.

### Batch 1: CPU

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md) | 1.2.1; replaces 3.2 | VMs of the host; VMs of the pool | [ESXi CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md); [Resource pool CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md) |
| ESXi CPU slow | Last step of phase 1 | Hosts of the cluster | [Cluster CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md) |
| Resource pool CPU slow | 1.1, renamed | Pools on the same hosts | ESXi CPU slow |

- ESXi CPU slow compares only utilization with the other hosts today, in step 2.1. The new step compares the counters of phase 1: Ready, Co-stop and host speed. The part of 2.1 on placement stays.
- ESXi CPU slow gains the reading of Other Wait of its VMs, with the ESXi build and driver versions that step 3.2 of VM CPU slow names today.
- Resource pool CPU slow already asks the question in step 1.1. It gets the common name and the line against a loop.
- After step 3.2 goes, step 3.3 (Snapshots) becomes 3.2. [test_other_wait.py](tools/test_other_wait.py) and the files that cite the step follow.

### Batch 2: memory

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM Memory slow](../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md) | 1.4, new | VMs of the host; VMs of the pool | [ESXi Memory slow](../ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md); [Resource pool Memory slow](../ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md) |
| ESXi Memory slow | 1.1.2, new | Hosts of the cluster | [Cluster Memory slow](../ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md) |
| Resource pool Memory slow | 1.1, renamed | Pools on the same hosts | ESXi Memory slow |

- VM Memory slow has three steps that read counters (latency, balloon, NVMe wait), so the check is the last step of the phase and names all three.
- The part of step 2.5 of ESXi Memory slow on several hosts moves up. The part on placement stays.

### Batch 3: storage

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM Storage slow](../ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md) | 1.1.1; replaces 2.7 | VMs of the datastore; VMs of the host | [Datastore slow](../ai-knowledge/vsphere/object-types/datastore/datastore-slow.md); [ESXi Storage slow](../ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md) |
| ESXi Storage slow | 1.1.3, new | Hosts of the cluster | [Cluster Storage slow](../ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md) |
| Datastore slow | 2.12, new | Datastores of the same host | ESXi Storage slow |

- Step 2.7 of VM Storage slow opens the host's flow also when the VMs share a datastore. The new step separates the two.
- ESXi Storage slow compares device latency only, in step 1.1.2. The new step adds kernel latency, and the line in 1.1.2 goes.
- Several datastores of one array can be slow on several hosts. The Level 1 chart draws no line from a datastore to a cluster, so the step names Cluster Storage slow in words, with no arrow.

### Batch 4: network

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM Network slow](../ai-knowledge/vsphere/technology/network/vm-network-slow.md) | 1.1.2, new | VMs of the host; VMs of the port group | [ESXi Network slow](../ai-knowledge/vsphere/technology/network/esxi-network-slow.md); [Port group slow](../ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md) |
| ESXi Network slow | 1.1.1, new | Hosts of the cluster | [Cluster Network slow](../ai-knowledge/vsphere/technology/network/cluster-network-slow.md) |
| Port group slow | 2.8, new | Port groups of the switch | [Distributed switch slow](../ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md) |

- The comparison with other hosts in ESXi Network slow stands inside step 3.2 (Balance of the team) today. It moves up.
- The line of step 3.1 of Port group slow on several port groups moves up.

### Batch 5: Guest OS

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [Windows slow](../ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md) | 1.1.1, new | Servers of the application or VM folder | [VM folder slow](../ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md) |
| [Linux slow](../ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md) | 1.1.1, new | Servers of the application or VM folder | VM folder slow |
| [Guest OS CPU queue high](../ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md) | After step 1 | Servers of the application or VM folder | VM folder slow |
| [Guest OS memory pressure](../ai-knowledge/guest-os/memory/guest-os-memory-pressure.md) | After step 1 | Servers of the application or VM folder | VM folder slow |

- Windows slow and Linux slow measure the slowness in phase 1, so the step stands there.
- [business-applications.md](../ai-knowledge/vcf-operations/dashboards/business-applications.md) says how to find the sibling servers of an application. An application has no flow of its own yet, so the VM folder flow takes the case.
- The last two flows ask only when they start on their own, such as from an alert. When the flow of Windows, Linux or VM Memory opened them, the question has been asked.

### Batch 6: VM starved in a DRS cluster

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM starved in a DRS cluster](../ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md) | First step after the cluster state | VMs of the host; VMs of the cluster | [Cluster slow](../ai-knowledge/vsphere/object-types/cluster/cluster-slow.md) |

- Steps 2, 3 and 5 each hold a part of the question today. One step takes all three.
- This flow is in the older numbered form. The batch converts it to the dotted form first.

## Flows that ask through the flows they open

| Flow | Who asks |
|---|---|
| [VM slow](../ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md) | VM CPU, Memory, Storage and Network slow |
| [ESXi host slow](../ai-knowledge/vsphere/object-types/esxi/esxi-slow.md) | ESXi CPU, Memory, Storage and Network slow |
| [Resource pool slow](../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md) | Resource pool CPU and Memory slow |

- The line of step 3.1 of Resource pool slow on the other pools of the same hosts goes when batches 1 and 2 are merged.

## Flows with no step

| Flow | Reason |
|---|---|
| Cluster slow | No parent in the Level 1 chart |
| Cluster CPU, Memory, Storage and Network slow | No parent in the Level 1 chart |
| Distributed switch slow | No parent in the Level 1 chart |
| VM folder slow | A group; its first question is what the members share |

- No Kubernetes flow exists. The first flow of a pod or a node gets the step when it is written.
- Health checks and decision trees start with no problem, so they have no step.

## Order of work

1. The author reviews this plan. No flow changes before that.
2. [Pull request 799](https://github.com/e1-rahabok/agent-e2/pull/799) (CPU flows) and [pull request 800](https://github.com/e1-rahabok/agent-e2/pull/800) (CPU review) merge first, because batch 1 changes the same files.
3. Batch 1 also builds the check in `rules_check.py`, with a pending list of the flows of batches 2 to 6.
4. Each batch is one pull request with its own QA. When a batch hands off to a parent's flow, that flow reads the same counter in the same batch.

Each batch:
- Run the retrieval check before and after. The floor is in R-E2-103.
- Search the knowledge files, the tests and the benchmark questions for each step number that changes.
- After the merge, run `tools/check_flow_references.py` of [private-cloud-manager](https://github.com/e1-rahabok/private-cloud-manager), and correct the steps that its cases name.
- Render each changed chart and read it. If a chart is no longer readable in one view, report it to the architect.

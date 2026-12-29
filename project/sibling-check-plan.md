# Plan: "Am I alone?" in troubleshooting flows

For the author and for the builder. Not indexed. The rule is the last requirement of [flow-structure.md](requirements/flow-structure.md), "The flow of a child object asks once whether the object is alone". The form of the step is in the template [troubleshooting.md](templates/troubleshooting.md). All six batches are built; their tables below say what they changed.

## Summary

- The check: when a counter is high on one object, read the same counter on its siblings. If they have it too, open the flow of the parent they share.
- Of the 27 troubleshooting flows, 17 need the step, 3 ask it through the flows they open, and 7 need none.
- Two flows check one counter only: VM CPU slow (Other Wait) and ESXi Storage slow (device latency).
- Some flows ask late, inside another step. The step takes over and the late line goes.
- Four parent flows do not read a counter that a child would send them. They gain the reading in the same batch.

## Example: VM CPU slow

Step 1.2 reads Ready, Co-stop, Overlap and Other Wait. The new step follows it, and step 3.2 goes.

```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S12["1.2 Contention"] -->|a counter is not green| S121["1.2.1 Am I alone?"]
  S121 -->|other VMs of the host affected| TE(["Next object: ESXi CPU slow"])
  S121 -->|only VMs of the pool affected: Ready or Co-stop| TP(["Next object: Resource pool CPU slow"])
  S121 -->|own cause: Ready, Co-stop or Overlap| P2["Phase 2. Cause"]
  S121 -->|own cause: Other Wait| P3["Phase 3. Other Wait"]
  class TE,TP detail
```

"Own cause" on an arrow means one of four results: this VM is alone, no other VM is busy, this VM is clearly worse than the others, or the parent's flow found no cause.

Proposed text of the step:

> 1.2.1 Am I alone? (VirtualMachine).
> - Do this step only when a counter of Contention is not green.
> - Read each counter that is not green on the other VMs of the same ESXi host, over the same period. If this VM is in a resource pool, read it on the other VMs of the pool too, on every host. Leave out a VM only when the counter is green and its Run is low: it is idle.
> - A VM with a low Run and a high Other Wait is idle or blocked. Leave it out only when its host runs an affected build of step 4.1.1 (ESXi build).
> - If VMs of the host are affected, and at least one is outside the pool of this VM, open ESXi CPU slow. If this VM is in no pool, any affected VM of the host counts.
> - If only VMs of the pool are affected, and the counter is Ready or Co-stop, open Resource pool CPU slow.
> - If only VMs of the pool are affected, and the counter is Overlap or Other Wait, look for the cause in this VM. A pool has no known part in these two.
> - If the parent's flow opened this one, use its result and do not open it again.
> - Look for the cause in this VM when it is alone, when no other VM is busy, when it is clearly worse than the others, or when the parent's flow found no cause. Ready, Co-stop or Overlap leads to phase 2. Other Wait leads to phase 3.

Two points for the builder:
- An idle VM can show a high Other Wait on some ESXi builds. The line on the affected build keeps it out of the comparison, and a blocked VM stays in. When this VM itself is the idle one, step 4.1.1 (ESXi build) still finds it.
- A wide VM, or a VM with remote memory, still goes from step 1.2 to the NUMA check of phase 2 when its counters are green. That arrow stays.
- Step 1.1 (Consumption) gives no counter to the check. Run is the demand of this VM, remote memory is its own placement, and a loss of speed already opens ESXi CPU slow.

What each result suggests:

| High counter | VMs of the host too | VMs of the pool too | Only this VM |
|---|---|---|---|
| Ready | Too few free threads, on the host or one NUMA node | Limit; shares on a busy host | Its own limit, shares or affinity |
| Co-stop | A vCPU waits for a thread | Limit | Its size; its snapshot |
| Overlap | Kernel IO work, also for other VMs | None | Its own IO |
| Other Wait | ESXi build; a driver | None known | Its snapshot; a vMotion |

- The host and pool columns follow entry 3.2 of the [CPU review](review-cpu-flows/vm-cpu-slow.md).
- Sourced: Overlap from kernel IO work ([overlap.md](../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/overlap.md)), and Co-stop from the Ready of a sibling vCPU ([co-stop.md](../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/co-stop.md)).
- The other cells are judgement. The one with the least evidence is Other Wait.
- The builder looks for a source for each judgement cell. The step uses only what a source or the author confirms.

## Place of the step

The place rule changed after the six batches were built: the check is the only step of a phase of its own between Problem and Cause in every Level 3 flow, and in the two Guest OS flows that start from a counter. The reasons and the rollout are in [sibling-check-place-proposal.md](sibling-check-place-proposal.md); the rule is R-E2-103. The tables below give the place on `main` when each batch was built. The list `sibling_follow_up` in `rules_check_values.yaml` names the flows that still hold the check as a follow-up. The four CPU flows have moved (VM CPU slow 2.1, ESXi CPU slow 2.1, Resource pool CPU slow 2.1, Guest OS CPU queue high 2.1); their rows in the tables below show the place when the batch was first built. The four storage and network flows have moved too (ESXi Storage slow 2.1, VM Storage slow 2.1, ESXi Network slow 2.1, VM Network slow 2.1). The group test and the six readings are written once, in [`am-i-alone`](../ai-knowledge/sp5-framework/performance/am-i-alone.md); each batch cuts the step of its flows to what differs in their object, links that file and removes their ids from the list `sibling_text_pending` (Question 5 of the proposal).

- The counters of the check are waits, latencies, drops, errors, the balloon and the speed of a host. Consumption is not one of them.
- A Level 2 flow keeps the check as step 3.1 or 2.1, the first step of the cause phase.
- Windows slow and Linux slow keep a follow-up of the step that measures the complaint.
- The step number in the tables is the place on `main` when the batch was built. The builder takes the next free number if a flow has changed since.

## Flows that need the step

### Batch 1: CPU

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md) | 1.2.1; replaces 3.2 | VMs of the host; VMs of the pool | [ESXi CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md); [Resource pool CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md) |
| ESXi CPU slow | 2.1, in a new phase 2 | Hosts of the cluster | [Cluster CPU slow](../ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md) |
| Resource pool CPU slow | 1.1.1, split from 1.1 | Pools of the same hosts; pools of the cluster | ESXi CPU slow; Cluster CPU slow |

- ESXi CPU slow compares only utilization with the other hosts today, in Thread and Core Utilization. The new step compares what phase 1 reads: Ready, Co-stop and host speed. The line on placement stays where it is.
- The new phase 2 of ESXi CPU slow runs when many VMs wait or the host speed is low. Its own cause leads to Load for a wait, and to Self configuration for a low speed. Load, Self configuration and Children configuration become phases 3, 4 and 5.
- When one VM or a few wait, step 1.1 still opens VM CPU slow, before the check.
- Overlap and Other Wait on several hosts point to the ESXi build or a driver. ESXi CPU slow compares these with the other hosts itself, so it does not open the cluster's flow for them.
- Step 1.1 of Resource pool CPU slow reads the counters and compares the pools in one step. The comparison becomes the follow-up.
- After step 3.2 of VM CPU slow goes, Snapshots becomes step 4.2 (phase 4, Other Wait). Step 3.1 keeps its text, and only a cited step number changes. Step 4.1.1 checks the build at any Run (R-E2-080).
- [test_other_wait.py](tools/test_other_wait.py) gets new assertions for the path from 1.2 through the check to phases 2 and 3. Each fault that it catches today still fails.

### Batch 2: memory

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM Memory slow](../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md) | 2.1, in a new phase 2 | VMs of the host; VMs of the pool | [ESXi Memory slow](../ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md); [Resource pool Memory slow](../ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md) |
| ESXi Memory slow | 1.1.2, new | Hosts of the cluster | [Cluster Memory slow](../ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md) |
| Resource pool Memory slow | 1.1.1, split from 1.1 | Pools of the same hosts; pools of the cluster | ESXi Memory slow; Cluster Memory slow |

- Two steps lead VM Memory slow to its cause phase today: Latency, and Balloon after the guest flow finds paging. The condition of the new phase 2 names both, and the cause becomes phase 3.
- NVMe wait alone keeps its hand-off to the decision tree on memory tiering, which is about the host.
- The part of step 2.5 of ESXi Memory slow on several hosts moves to the new step. The part on placement stays.
- Resource pool Memory slow keeps the reading of ESXi Memory State, which tells a full host from a limit on a parent pool.

### Batch 3: storage

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM Storage slow](../ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md) | 1.1.1; replaces 2.7 | VMs of the datastore; VMs of the host | [Datastore slow](../ai-knowledge/vsphere/object-types/datastore/datastore-slow.md); [ESXi Storage slow](../ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md) |
| ESXi Storage slow | 1.1.3, new | Hosts of the cluster | [Cluster Storage slow](../ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md) |
| Datastore slow | 3.1, new | Datastores of the same host | ESXi Storage slow |

- Step 2.7 of VM Storage slow opens the host's flow also when the VMs share a datastore. The new step separates the two.
- When only the disk latency inside the Guest OS is high, VM Storage slow goes straight to its cause phase, as today. No parent reads that queue.
- ESXi Storage slow compares device latency only, in step 1.1.2. The new step adds kernel latency, and the line in 1.1.2 goes.
- The Level 1 chart gives a datastore one parent, the datastore cluster, and that has no flow. The check still makes sense: several slow datastores on one host point to the host. The step follows the line that the chart draws from the datastore to the host.
- Several datastores of one array can be slow on several hosts. The chart draws no line from a datastore to a cluster, so the step names Cluster Storage slow in words, with no arrow.

### Batch 4: network

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM Network slow](../ai-knowledge/vsphere/technology/network/vm-network-slow.md) | 1.1.2, new | VMs of the host; VMs of the port group | [ESXi Network slow](../ai-knowledge/vsphere/technology/network/esxi-network-slow.md); [Port group slow](../ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md) |
| ESXi Network slow | 1.1.1, new | Hosts of the cluster | [Cluster Network slow](../ai-knowledge/vsphere/technology/network/cluster-network-slow.md) |
| Port group slow | 3.1, new | Port groups of the switch | [Distributed switch slow](../ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md) |

- Receive drops of a VM have no limit in the threshold catalog. The step uses the test that VM Network slow has today: droppedRx above 0.
- The comparison with other hosts in ESXi Network slow stands inside step 3.2 (Balance of the team) today. It moves to the new step.
- The line on several port groups in step 3.1 (Technology flows) of Port group slow moves to the new step.
- Built: steps 3.1 to 3.7 of Port group slow became 3.2 to 3.8. In VM Network slow, the check is 1.1.2 and the transmit cause stays 1.1.1, so a transmit drop is read on the host before the siblings are. ESXi Network slow reads the drops of the VMs of its host in step 1.1, and Cluster Network slow reads their receive drops.

### Batch 5: Guest OS

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [Windows slow](../ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md) | 1.1.1, new | Servers of the application or VM folder | [VM folder slow](../ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md) |
| [Linux slow](../ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md) | 1.1.1, new | Servers of the application or VM folder | VM folder slow |
| [Guest OS CPU queue high](../ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md) | 1.1.1, new | Servers of the application or VM folder | VM folder slow |
| [Guest OS memory pressure](../ai-knowledge/guest-os/memory/guest-os-memory-pressure.md) | 1.1.1, after the conversion to phases | Servers of the application or VM folder | VM folder slow |

- Windows slow and Linux slow start from a complaint, and step 1.1 measures it. The check asks which other servers have the complaint in the same period, and reads Guest OS Performance (%) of each.
- [business-applications.md](../ai-knowledge/vcf-operations/dashboards/business-applications.md) says how to find the sibling servers of an application. An application has no flow of its own yet, so the VM folder flow takes the case.
- The last two flows ask only when they start on their own, such as from an alert. When the flow of Windows, Linux or VM Memory opened them, the question has been asked.
- Guest OS CPU queue high: the queue of step 1.1 is the counter of the check. Step 1.2 reads how busy each vCPU is, which is consumption, and it still chooses the steps of phase 2. Phase 2 waits for the check only when the queue is high.
- Guest OS memory pressure was in the older numbered form. The batch converted it to three phases: Problem, Below the guest, Inside the guest. The old step 1 is 1.1, the old step 2 is 2.1, and the old steps 3 and 4 are 3.1 and 3.2.
- In the four flows the check reads the rows of Guest OS Performance (%) on the servers of the application, or of the VM folder. VM folder slow reads the same rows and the guest page-in, and does not open a Guest OS flow again when one opened it.

### Batch 6: VM starved in a DRS cluster

| Flow | Place | Siblings to read | Flow to open |
|---|---|---|---|
| [VM starved in a DRS cluster](../ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md) | First step after the cluster state | VMs of the host; VMs of the pool | [ESXi host slow](../ai-knowledge/vsphere/object-types/esxi/esxi-slow.md); [Resource pool slow](../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md) |

- The sentences on "this VM only" (step 2) and "one host only" (step 5) go to the new step.
- Step 3 keeps "all the hosts". It compares the demand of the cluster with its capacity, and the chart draws no line from a VM to a cluster.
- The batch converted this flow from the older numbered form first: phase 1 holds the cluster state, phase 2 the cause with the check as step 2.1, and phase 3 the VM itself.

## Counters that a parent's flow gains

| Parent's flow | Counter it gains | Sent by | Batch |
|---|---|---|---|
| ESXi CPU slow | Overlap and Other Wait of its VMs | VM CPU slow | 1 |
| Cluster Storage slow | Kernel latency of each host | ESXi Storage slow | 3 |
| ESXi Network slow | Transmit and receive drops of its VMs | VM Network slow | 4 |
| VM folder slow | Guest OS Performance (%) and page-in of members | The Guest OS flows | 5 |
| Resource pool Memory slow | Swap-in rate of its VMs | VM starved in a DRS cluster | 6 |

- For Other Wait, ESXi CPU slow takes the facts of step 4.1.1 of VM CPU slow: the ESXi build and the driver versions, against the other hosts.
- ESXi Network slow stops today when the physical adapters are clean. With drops on several VMs it goes on.
- VM Memory slow enters its phase 2 on a swap-in from the DRS flow too, and skips its own check then.
- Guest OS Performance (%) holds the run queue. It does not hold page-in, so the VM folder flow reads page-in apart.

## Flows that ask through the flows they open

| Flow | Who asks |
|---|---|
| [VM slow](../ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md) | VM CPU, Memory, Storage and Network slow |
| ESXi host slow | ESXi CPU, Memory, Storage and Network slow |
| Resource pool slow | Resource pool CPU and Memory slow |


## Flows with no step

| Flow | Reason |
|---|---|
| [Cluster slow](../ai-knowledge/vsphere/object-types/cluster/cluster-slow.md) | No parent |
| Cluster CPU, Memory, Storage and Network slow | No parent |
| Distributed switch slow | No parent |
| VM folder slow | A group; its first question is what the members share |

- No Kubernetes flow exists. The first flow of a pod or a node gets the step when it is written.
- Health checks and decision trees start with no problem, so they have no step.

## Order of work

1. The batches run in the order of their numbers, one after another, because each one shortens the same pending list.
2. Batch 1 also builds the check in `rules_check.py`, with a pending list of the flows of batches 2 to 6, and the new kind of step in the `steps` data.
3. Each batch is one pull request with its own QA. When a batch hands off to a parent's flow, that flow reads the same counter in the same batch.

Each batch:
- Run the retrieval check before and after. The floor is in the requirement.
- Search the knowledge files, the tests and the benchmark questions for each step number that changes.
- After the merge, run `tools/check_flow_references.py` of [private-cloud-manager](https://github.com/e1-rahabok/private-cloud-manager), and correct the steps that its cases name.
- Render each changed chart and read it. If a chart is no longer readable in one view, report it to the architect.

## Open item: a chain of three flows

- Each reuse clause names only the flow that opened this one. A chain of three flows is not covered: Cluster Storage slow opens Datastore is slow, which opens ESXi Storage slow, which opens Cluster Storage slow again. The same holds for the other technologies, as QA found in the storage batch.
- To decide before the network batch: one rule for all flows ("a flow that a flow of its own case already opened is not opened again, whatever the chain"), or a check in `rules_check.py` on the hand-offs.

# Review of the CPU flows

One file for each flow, written with the [flow review method](../knowledge-rules/flow-review.md). The review changes no flow. The builder applies the proposed changes in a later pull request, and a separate reviewer checks each changed step. It has the same form as the [review of the memory flows](../review-memory-flows/README.md).

The step numbers in these files are those of the flows when they were reviewed. The Level 2 flows have since moved to the sections of R-E2-105, so a step of a parent flow has a new number: read the step by its name.

## Review files
- VM CPU slow: [vm-cpu-slow.md](vm-cpu-slow.md).
- ESXi CPU slow: [esxi-cpu-slow.md](esxi-cpu-slow.md).
- Cluster CPU slow: [cluster-cpu-slow.md](cluster-cpu-slow.md).
- Resource pool CPU slow: [resource-pool-cpu-slow.md](resource-pool-cpu-slow.md).
- VM folder is slow, CPU part: [vm-folder-slow.md](vm-folder-slow.md).
- Guest OS CPU queue is high: [guest-os-cpu-queue-high.md](guest-os-cpu-queue-high.md).
- Decision tree on more vCPUs: [vm-needs-more-vcpus.md](vm-needs-more-vcpus.md).
- Decision tree on host CPU headroom: [host-cpu-capacity-headroom.md](host-cpu-capacity-headroom.md).
- Decision tree on downsizing: [oversized-vm-downsizing.md](oversized-vm-downsizing.md).
- CPU steps of the VM, ESXi, cluster, resource pool, Windows and Linux flows: [parent-flows.md](parent-flows.md).

## Steps by verdict

| Flow | Change | Add, move or remove | Keep |
|---|---|---|---|
| VM CPU slow | 10 | 1 moved | 0 |
| ESXi CPU slow | 11 | 0 | 1 |
| Cluster CPU slow | 7 | 0 | 0 |
| Resource pool CPU slow | 4 | 0 | 0 |
| VM folder is slow | 2 | 0 | 7 |
| Guest OS CPU queue | 4 | 2 moved | 0 |
| Tree on more vCPUs | 3 | 0 | 0 |
| Tree on host headroom | 5 | 0 | 0 |
| Tree on downsizing | 5 | 0 | 0 |

- The steps of the parent flows are listed in [parent-flows.md](parent-flows.md), section Summary.
- Nearly every step changes because the shared faults below touch most of them. Many changes are one condition, one counter or one action.

## Reading a review file
- Each step has the same fields: verdict, cause chain, counter, flat counter, wait or cause, findings, proposed change, hand-off and action. A field that has nothing to say is left out.
- Verdict: keep, change, move, add or remove.
- "Sourced" means that a vendor document or a knowledge file states the fact. "Judgement" means that the reviewer derived it from the mechanism.
- "Search summary" marks a Broadcom article whose page did not load for the reviewer. Only the summary of a search was read. Confidence is medium at most.
- Confidence is high, medium or low.

## Faults found in more than one flow
1. A slow vCPU is read as a waiting vCPU. A low clock, a busy sibling thread and remote memory are losses of speed inside the Run state. Ready, Co-stop and Overlap stay flat. The VM, host and cluster flows mix the two.
2. The flows use three limits for a busy host: 75% Thread Utilization, 40% Thread with 80% Core Utilization, and a target of 80 to 90%. One host gets different answers.
3. An average of the host hides one full NUMA node. No flow reads the nodes.
4. A setting or a size is named as the cause because it exists: a limit, an affinity list, a monster VM. The proof is the counter beside it.
5. The direct counter of a limit, Max Limited, is missing in the VM, host and cluster flows. A limit is inside Ready, so it makes a host or a cluster look short of CPU.
6. Steps end without a next step: host speed and vSAN in the cluster flow, the range between busy and free in the VM flow, and most steps of two decision trees.
7. Flows open each other in a circle: VM and host, VM and pool, VM and Guest OS.
8. The host CPU flow sets High Performance after a low clock. The ESXi and cluster flows set Balanced with an OS controlled BIOS.
9. Two flows list [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md) in `internal_derive`, and sections on log lines or known bugs in `source.path`. No step uses them.

## Common reading of the VM CPU signals
Use one table in the VM flow, and link it from the other flows. Read the 20-second peak of the slow period.

| Signal | Kind | Causes to check | Next |
|---|---|---|---|
| Ready, with Max Limited above 0 | Wait | Limit of the VM or a pool | VM step 2.1 |
| Ready, with Max Limited at 0 | Wait | Busy host or node, shares, affinity | VM steps 2.2 to 2.4 |
| Co-stop | Wait | Ready of a sibling, limit, size, snapshot | VM steps 2.1 to 2.3 |
| Overlap | Wait | IO work of the VMkernel | VM step 2.2 |
| Other Wait | Wait, or accounting | ESXi build, driver, snapshot | VM phase 3 |
| Latency high, the others green | Loss of speed | Clock, busy sibling thread | VM step 1.1 |
| N%L below 100%, the others green | Loss of speed | Remote memory | VM step 1.1, then 2.3 |
| All of these clear, guest still slow | Not in the VM | Guest OS | Windows or Linux flow |

- Sourced: the parts of each counter, [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2153 and [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2154, and [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/latency.md).
- Judgement, high: the split of causes, from the mechanism of each state.

## Common reading of a busy host
Use one table in every flow that asks if the host is busy. It uses only rows that the catalog already has. Read it for the host and for each NUMA node.

| Core Utilization | Thread Utilization | State | Effect on a VM |
|---|---|---|---|
| Up to 80% | Below 75% | Free cores | Ready here has another cause |
| Above 80% | Below 75% | Few free cores, free threads | Runs slower. Ready here has another cause |
| Any | 75% or more | Few free threads | Ready expected, the host is the cause |

- Judgement, high: Ready depends on free threads, and speed depends on free cores.
- Judgement, medium: the values. 80% is the Core symptom row in [thresholds-alerts.yaml](../../ai-knowledge/catalog/thresholds-alerts.yaml), and 75% is `flow-host-cpu-busy` in [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml). No vendor document gives a limit.
- The question on the field value is Q-E2-278 in [author-questions.md](../author-questions.md). The builder can start with the values above.

## Return rule between flows
- The [flow standard](../knowledge-rules/flow-standard.md) lets Level 3 flows open each other, and each one ends with a line that returns to the flow that opened it. That line does not stop a circle.
- Proposed text for the four CPU flows and the Guest OS CPU flow: "If the flow named here opened this flow, do not open it again. Return to it with the result of this step."
- Judgement, high.

## Vendor documents used
- [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), page numbers of the copy in [`project/sources/`](../sources), the PDF built 2026-11-02.
- [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), revision 20260624.
- [vSphere Web Services API 9.1, CPU counters](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/cpu_counters.html).
- [Microsoft Learn, system-level bottlenecks](https://learn.microsoft.com/en-us/biztalk/technical-guides/system-level-bottlenecks), for the processor queue.
- Broadcom knowledge base articles, by search summary: [304570](https://knowledge.broadcom.com/external/article/304570), [314059](https://knowledge.broadcom.com/external/article/314059), [317621](https://knowledge.broadcom.com/external/article/317621), [338438](https://knowledge.broadcom.com/external/article/338438), [385894](https://knowledge.broadcom.com/external/article/385894), [389921](https://knowledge.broadcom.com/external/article/389921), [431738](https://knowledge.broadcom.com/external/article/431738), [434870](https://knowledge.broadcom.com/external/article/434870), [439993](https://knowledge.broadcom.com/external/article/439993).

## Vendor statements that disagree
- Power policy. [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 31 says that Balanced has little or no cost and can be faster than High Performance. Article [434870](https://knowledge.broadcom.com/external/article/434870) advises High Performance. Performance Best Practices wins, because it explains the mechanism and is current. High Performance does not lift a power cap in the hardware (judgement, high).
- Pools and VMs at one level. [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 77 allows it with Scalable Shares on. The knowledge base calls it a design error in both cases, with a reason: the weight of the pool moves with every VM. The knowledge base wins.
- Unit of VM size. [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 29 counts the cores of a NUMA node. The knowledge base counts threads. The knowledge base wins for a wait, because a vCPU needs one thread. For speed, the core count is the better guide.
- Placement of VMs that talk to each other. Article [314059](https://knowledge.broadcom.com/external/article/314059) calls it expected and useful. Article [439993](https://knowledge.broadcom.com/external/article/439993) says that it is off by default from vSphere 9.1. The newer behavior wins for 9.1 hosts.
- Reading of the DRS threshold. [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1950 says that a higher threshold makes load imbalance more likely. [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 78 gives level 5 the most migrations. Performance Best Practices wins. The other text uses an older direction of the scale (judgement, medium).

## Statistics level
- At level 1, the default, vCenter keeps the history of Ready only. Co-stop, Max Limited, Latency, Run, Demand and Core Utilization are level 2, and Overlap is level 3. Source: the API reference above.
- Proposed change: one line in the Symptom section of the four Level 3 flows that says where to read a past slow period: VCF Operations, or a higher level that was set before.
- Not checked: whether VCF Operations keeps Max Limited. The builder reads the metric list first. If it does not, the flow uses the real-time chart of vCenter and esxtop.

## Corrections in other knowledge files
- [`vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity.md), section Interpretation: "the application cannot consume even one vCPU" → multiply the average by the vCPU count. Judgement, high.
- [`vsphere/technology/cpu/concepts/numa`](../../ai-knowledge/vsphere/technology/cpu/concepts/numa.md), action affinity: add that the option is off by default from vSphere 9.1. Search summary, medium.
- [`vsphere/architecture/resource-controls`](../../ai-knowledge/vsphere/architecture/resource-controls.md), section Shares: a pool at its limit divides by shares with free capacity on the host. The [memory review](../review-memory-flows/README.md) has this correction for memory. It holds for CPU too. Judgement, medium.
- [`vsphere/technology/cpu/configuration/host-power-management`](../../ai-knowledge/vsphere/technology/cpu/configuration/host-power-management.md): add the power cap of the management controller. Search summary, medium.
- [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/co-stop.md), section Causes: add [304570](https://knowledge.broadcom.com/external/article/304570) for snapshots, and a limit as a cause. Medium.

## Misconceptions to add
A flow has no Misconceptions section, so each one goes into the concept, metric or configuration file that owns the fact.
- [`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/ready.md): "Many VMs have Ready, so the host is short of CPU" → a limit is inside Ready. Read Max Limited first.
- [`vsphere/technology/cpu/metrics/host/utilization`](../../ai-knowledge/vsphere/technology/cpu/metrics/host/utilization.md): "The host is at 50%, so no VM can wait for a thread" → one NUMA node can be full while another is empty.
- [`vsphere/technology/cpu/configuration/numa-settings`](../../ai-knowledge/vsphere/technology/cpu/configuration/numa-settings.md): "`numa.vcpu.maxPerMachineNode` keeps a VM on one node" → it caps the vCPUs on a node, so it spreads the VM.
- [`vsphere/technology/cpu/configuration/side-channel-scheduling`](../../ai-knowledge/vsphere/technology/cpu/configuration/side-channel-scheduling.md): "The scheduler makes two threads share a core" → it keeps threads of different VMs apart, so threads stay empty.
- [`guest-os/cpu/metrics/run-queue`](../../ai-knowledge/guest-os/cpu/metrics/run-queue.md): "Locks fill the run queue" → a thread that waits for a lock is blocked and leaves the queue. A spin lock burns CPU time.

## Order of work for the builder
1. Start from `main` with the memory build in it. This review is checked against that state. The memory build changed steps 1.2 and 2.3 of the VM CPU flow and several parent steps.
2. The knowledge file corrections and the misconceptions, because the flows link to them.
3. VM CPU slow with the two common tables, then the Guest OS flow, because they hand off to each other.
4. ESXi, cluster and resource pool, then the three decision trees with their catalog rows.
5. The CPU lines of the parent flows and the VM folder flow.
- [`project/tools/test_other_wait.py`](../tools/test_other_wait.py) checks the text of steps 1.2 and 3.1 to 3.3. No change may weaken it. A change to when the build is checked needs R-E2-080 and R-E2-090 changed first, by the architect.
- Run the retrieval check before and after. It stands at 255 of 291 questions complete, the floor of R-E2-090 ([plan.md](../plan.md), section Memory troubleshooting flows), so there is no room for a loss. A longer VM CPU slow has dropped out of the reading of question 0059 before. Keep the added text short, and report question 0059. The questions that read these flows are in [screen_answer_check.yaml](../../benchmark/runner/screen_answer_check.yaml).

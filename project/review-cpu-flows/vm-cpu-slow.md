# Review of VM CPU slow

Flow: [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 10 of 11 steps: 1.1, 1.2, 2.1, 2.2, 2.2.1, 2.3, 2.4, 3.1, 3.1.1 and 3.3. Moved: 3.2, in a later change. Until then the steps keep their order, which R-E2-063 in [flow-structure.md](../requirements/flow-structure.md) asks for.
- Main fault: step 1.2 says that it does not matter which of Ready, Co-stop and Overlap is not green. The three have different causes. No step of phase 2 looks for the cause of Overlap.
- Second fault: a slower vCPU is not a waiting vCPU. A low frequency, a busy sibling thread and remote memory leave Ready, Co-stop and Overlap at 0. The flow opens on CPU Latency, which counts two of these, and has no path for them when step 1.2 is green.

## Phase 1: Problem

### 1.1 Consumption
- Verdict: change.
- Cause chain: the vCPU runs, and each second of run time does less work. The clock is lower (hardware, on the request of ESXi or the BIOS), or the sibling thread of the core is busy (hardware).
- Counter: VM CPU Run, percent of time, against VM CPU Usage, percent of the nominal speed. Both belong to the VMkernel.
- Flat counter: Usage near or above Run clears the speed for that period.
- Wait or cause: neither is a wait. The vCPU is in the Run state, so it is a loss of speed.
- Finding (judgement, high): Overlap also lowers Usage against Run. The step names only Hyper-Threading and frequency. Evidence for the mechanism: [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/overlap.md), section Effect on other metrics.
- Finding (sourced, high): "issue with CPU frequency caused by power saving" overstates. The default policy typically has little or no effect, and it can raise performance through faster Turbo. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 31. A clock that is low while the VM does little costs the user nothing (judgement, high).
- Finding (sourced, high): with Latency Sensitivity High, Run reads 100% and Usage stays near 0% on an idle VM. Both branches of the step then fire, and both are wrong. Evidence: [`vsphere/technology/cpu/configuration/latency-sensitivity`](../../ai-knowledge/vsphere/technology/cpu/configuration/latency-sensitivity.md), section Effect on metrics.
- Finding (sourced, high): At a Run above 95%, "the VM needs more vCPU" contradicts the decision tree that it opens. The tree also needs no contention and a high run queue in the guest. Evidence: [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md).
- Finding (judgement, high): Run is the average of the vCPUs. One full vCPU in a VM of eight reads as 12.5%.
- Proposed change, as step text:
  - Read Latency Sensitivity first. If it is High or High with Hyperthreading, leave out the comparison of Usage and Run. Run shows the pinned vCPUs.
  - If Usage is below Run by more than Overlap and Hyper-Threading explain, and the VM was busy, the vCPUs run slowly. Open ESXi CPU slow at step 1.2, Host speed.
  - If Run is above 95%, the vCPUs are full. Finish step 1.2, then open the decision tree, which decides if more vCPUs help.
  - If Run is low and the guest reports one full vCPU, read Usage Disparity. The work is not parallel, and more vCPUs do not help.
- Finding (judgement, high): remote memory is a loss of speed inside Run, and this step does not read it. It is read in step 2.3 only, which a VM that is not wide and has no wait never reaches.
- Proposed reading, moved here from step 2.3: "Read N%L and NRMEM in esxtop while the VM is slow. N%L below 100% or NRMEM above 0 shows remote memory: the vCPUs run slower with no wait. Go on to step 1.2, which has the route." esxtop keeps no history, so a reading after the slow period shows the placement of that moment only.
- Hand-off: right in both cases, after the change of the condition.

### 1.2 Contention
- Verdict: change.
- Cause chain: Ready: the vCPU can run, and the VMkernel gives it no thread. Co-stop: the VMkernel stops a vCPU that is ahead of a sibling. Overlap: the VMkernel uses the thread of a running vCPU for its own work. Other Wait: the vCPU is blocked on an event.
- Counter: the 20-second peak of each, percent, owned by the VMkernel.
- Flat counter: all four flat means that no vCPU waited for a thread or an event. It does not clear a loss of speed, which step 1.1 reads: a slow clock or remote memory.
- Wait or cause: all four are waits, in the VM realm. The guest sees none of them.
- Finding (judgement, high): "it does not matter which one" sends an Overlap to steps on limit, host, shares, size and affinity. None of them explains kernel work.
- Finding (judgement, high): "there is no issue at the VM level. End this flow" comes too early. Step 1.1 can have a finding, and remote memory leaves all four green. The memory build has added a route for a wide VM: with all green, it goes to step 2.3 only.
- Finding (judgement, high): a VM that is not wide still ends the flow when all are green. It can read remote memory too, after a move between nodes or under a node affinity.
- Finding (sourced, high): the Symptom starts this flow on CPU Latency. It rises with a busy sibling thread, by up to 37.5%, and with a low frequency, with no wait. Evidence: [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/latency.md). Article [385894](https://knowledge.broadcom.com/external/article/385894) names the same case (search summary, medium).
- Finding (sourced, high): Ready needs Run beside it. Ready of 2% on a Run of 10% delays a fifth of the work. Evidence: [`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/ready.md), section Read against Run. The step compares only with the row.
- Proposed change: keep the arrow to phase 2. Replace "it does not matter which one" by the table in [README.md](README.md), section Common reading of the VM CPU signals, so that each signal names its steps.
- Proposed route for remote memory. Step 1.1 reads it for every VM. The arrow from 1.2 to phase 2 carries it beside the wide VM, which stays. No new arrow or step is needed:
  - Text for the VM that is clear: "If Ready, Co-stop and Overlap are green and Other Wait is not above its row, there is no issue at the VM level when Consumption found no loss of speed and no remote memory. End this flow, except for a wide VM (see its bullet)." The two lines that open the Windows or the Linux flow stay after it.
  - New bullet before the one on the wide VM, which stays as it is: "If Consumption found remote memory and Ready, Co-stop and Overlap are green, → phase 2, step VM size and NUMA only."
  - Chart: the label on the arrow from 1.2 to phase 2 becomes "Ready, Co-stop or Overlap not green, wide VM or remote memory".
  - Condition of phase 2: "For a wide VM or a VM with remote memory, with all three green, do only VM size and NUMA."
  - R-E2-079 holds: a Guest OS flow opens only when all four waits are clear.
  - The wide VM keeps its route also with local memory. N%L shows where ESXi keeps the memory. It does not show whether the guest places its threads and memory by the right layout (judgement, high). The layout can be wrong after CPU Hot Add or a vMotion: [`vsphere/technology/cpu/concepts/virtual-numa`](../../ai-knowledge/vsphere/technology/cpu/concepts/virtual-numa.md).
  - Tried on a copy of the flow, with the reading in step 1.1: the rules check and the tests of the flow pass.
- Hand-off: change. The Windows and Linux flows can open the Guest OS CPU flow, which opens this flow. If one of them opened this flow, return to it with the result and do not open it again.

## Phase 2: Cause

### 2.1 Limit
- Verdict: change.
- Cause chain: the VM has used its MHz for the period. The VMkernel holds its vCPUs back although threads are free.
- Counter: Max Limited, milliseconds, or %MLMTD in esxtop. It is a part of Ready and belongs to the VMkernel.
- Flat counter: Max Limited at 0 clears every limit, on the VM and on its parent pools.
- Wait or cause: a cause. Ready is the wait.
- Finding (sourced, high): the step infers the limit from a flat Usage. The direct counter exists and is not named here. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2154, %MLMTD; [vSphere Web Services API 9.1](https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/cpu_counters.html), `cpu.maxlimited`.
- Finding (judgement, high): Usage is a 5-minute average and Ready is a 20-second peak. A short burst can hit the limit while the average stays far below it. The step then leaves the limit as "only a possible cause", and the reader cannot decide.
- Finding (sourced, high): a limit can also raise Co-stop. The step names only Ready. Evidence: [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/latency.md), section Latency components.
- Finding (judgement, high): the hint "VM CPU Latency is near 0% and VM CPU Ready is high" is right and indirect. Max Limited replaces it.
- Finding (judgement, medium): the limit is for the whole VM. A limit that was right for two vCPUs is too low after a resize to eight.
- Proposed change: read Max Limited first. Above 0 in the slow period → a limit holds the VM. The CPU Limit of the VM and of each parent pool shows which one. Use the flat Usage only when Max Limited was not kept.
- Hand-off: right. Open the pool flow only when the VM is in a pool.
- Action check: raising a limit works on a running VM, at once (judgement, high). It takes CPU from the other VMs of the host only when the host is busy. A limit that a contract sets is accepted, or the owner buys more.

### 2.2 Host Thread Utilization
- Verdict: change.
- Cause chain: more vCPUs want to run than the host has free threads.
- Counter: ESXi CPU Thread Utilization, percent, owned by the VMkernel.
- Flat counter: below the free row, the host as a whole is not short. One NUMA node can still be.
- Wait or cause: a cause.
- Finding (judgement, high): the value is an average of all threads. One full NUMA node beside an empty one reads as 50%, and the VMs of the full node wait. Evidence for uneven nodes: [`vsphere/technology/cpu/concepts/numa`](../../ai-knowledge/vsphere/technology/cpu/concepts/numa.md), action affinity; [314059](https://knowledge.broadcom.com/external/article/314059) (search summary, medium).
- Finding (judgement, high): "between the two rows" names a possible cause and gives no next step. Most busy hosts are in this range.
- Finding (judgement, high): "the host is free" opens the pool flow in every case, also for a VM that is in no pool. The limit of the VM, the size and the affinity remain.
- Finding (sourced, high): this flow calls a host busy from 75% Thread Utilization. The host flow uses more than 40% with Core Utilization above 80%. Evidence: [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml) and [thresholds-alerts.yaml](../../ai-knowledge/catalog/thresholds-alerts.yaml). One host can be out of CPU in one flow and somewhat busy in the other.
- Proposed change: use the table in [README.md](README.md), section Common reading of a busy host. Below the busy row, read the utilization of each NUMA node, ESXi CPU slow step 2.1.2. If all nodes have free threads, the cause is in steps 2.1, 2.3 and 2.4.
- Hand-off: change. Step 1.1 of ESXi CPU slow sends one waiting VM back to this flow. If this flow opened the host flow, enter it at phase 2 and return with the result.
- Kernel work, for Overlap. Verdict: add it to this step, because it is also a lack of free threads on the host.
  - Cause chain: packets or disk commands arrive for any VM. The VMkernel finds no free thread and interrupts a running vCPU.
  - Counter: VM CPU Overlap, percent, owned by the VMkernel. At 0 it clears this part.
  - Finding (sourced, high): the IO can belong to another VM or to the host. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2154, %OVRLP; [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/overlap.md), section Mechanism.
  - Proposed step text: "If Overlap is not green, read the network packet rate and the IOPS of the host and of its VMs, and find the VM with the highest VM CPU System. Open the flow → ESXi CPU slow, step 2.1.1."
  - Action check: move the VM with the heavy IO, or this VM, to a host with free threads. A vMotion works at once and holds until DRS moves a VM again.

### 2.2.1 Share
- Verdict: change.
- Cause chain: the threads are short. The VMkernel divides them by shares after the reservations are served.
- Counter: the shares of the VM and of its siblings, a number. No counter shows the effect alone.
- Flat counter: with free threads, shares do nothing.
- Wait or cause: a cause.
- Finding (sourced, medium): the step compares the VM with all other VMs of the host. The vendor text describes shares among siblings of one parent. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1825. The knowledge base has two levels, siblings in the cluster and VMs on the host: [`vsphere/architecture/resource-controls`](../../ai-knowledge/vsphere/architecture/resource-controls.md), section Two scheduler levels. For VMs in different pools, the raw numbers do not compare.
- Finding (judgement, high): reservations of other VMs are missing. Shares divide only what the used reservations leave.
- Finding (judgement, high): the step has no action.
- Proposed change: compare shares for each vCPU, and only among siblings. For VMs in different pools, use the hand-off to the pool flow that the step has. Read the reservations of the other VMs.
- Action check: raise the shares, or set a reservation for an important VM. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2121. Both work on a running VM and take CPU from the others. The total Ready of the host stays the same. The lasting fix is a host with free threads.

### 2.3 VM size and NUMA
- Verdict: change. The NUMA check of the memory flow is already part of this step, with the exception for `numa.allowHotadd`.
- Cause chain, width: a wide VM needs more threads at about the same time. One vCPU waits, and its siblings are stopped.
- Cause chain, distance: a vCPU reads memory of another node. The instruction takes longer in the hardware, and the vCPU stays in Run.
- Counter: width: Co-stop, percent. Distance: N%L, percent, and NRMEM, MB, in esxtop.
- Flat counter: Co-stop at 0 clears the width. N%L at 100 clears the distance.
- Wait or cause: width is a cause of a wait. Distance is a loss of speed, and Ready, Co-stop and VM Memory Latency stay flat.
- Finding (judgement, high): the step mixes the two. A reader who sees a green Co-stop can drop remote memory.
- Finding (sourced, high): "it matters only when the VM is larger than one L3 domain" is wrong for memory. A small VM reads remote memory when its memory exceeds the node, after a move between nodes, or under a node affinity. Evidence: [`vsphere/technology/cpu/concepts/numa`](../../ai-knowledge/vsphere/technology/cpu/concepts/numa.md), sections VM categories and Scheduler mechanics.
- Finding (judgement, high): "above one of the three, the VM is wide or reads remote memory" is wrong for the L3 domain. A VM above one L3 domain and inside one node is not wide and reads local memory. It only shares less cache.
- Finding (sourced, high): the unit differs from the vendor text. The flow counts threads, and [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 29 counts cores of the node. The knowledge base wins for the wait, because a vCPU needs a thread. The vendor count matters for speed, because two busy threads share one core.
- Finding (search summary, medium): the fix for uneven nodes, `Numa.LocalityWeightActionAffinity` at 0, is the default from vSphere 9.1. Evidence: [439993](https://knowledge.broadcom.com/external/article/439993). Say that it applies to older hosts.
- Finding (search summary, medium): article [304570](https://knowledge.broadcom.com/external/article/304570) ties snapshot work to a high Co-stop. A VM that reaches phase 2 by Co-stop never reads its snapshots today, because phase 3 opens only for Other Wait.
- Proposed change: split the reading into two checks, width and distance.
  - Width: do it when Ready, Co-stop or Overlap is not green and the VM is larger than one L3 domain.
  - Distance: step 1.1 reads N%L and NRMEM for a VM of any size. This step finds the cause when they show remote memory: a VM larger than the node, the layout that the guest sees, NMIG and the placement settings. For a wide VM, read the layout that the guest sees also when N%L is at 100%.
  - Snapshot: "If Co-stop is not green and the size does not explain it, do step 3.4 of the flow VM Storage slow." This keeps the rule of R-E2-090 that a snapshot is read in the storage flow.
- Hand-off: right. The downsizing tree comes before a smaller size.
- Action check: fewer vCPUs need a power-off (judgement, high). A smaller size can fill the run queue of the guest, so read the queue before and after. A new layout applies at the next power cycle.

### 2.4 CPU affinity
- Verdict: change.
- Cause chain: the VM may run only on the listed threads. When they are busy, it waits beside free threads.
- Counter: Ready of the VM, beside the utilization of the listed processors, percent.
- Flat counter: an empty list clears the step. Listed processors with idle time clear it too.
- Wait or cause: a cause.
- Finding (judgement, high): "it has a list and VM CPU Ready is not green, the affinity is the cause" is no proof. On a host where every thread is busy, the VM would wait without a list.
- Finding (sourced, high): a list as long as the vCPU count leaves no thread for the other work of the VM. The vendor asks for at least one more. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1830.
- Finding (judgement, medium): `numa.nodeAffinity` has the same effect for a whole node and belongs in this step. Step 2.3 lists it as a placement setting only.
- Proposed change: the affinity is the cause when the listed processors, or the listed node, are busy while others have idle time.
- Action check: remove the list. "Make the list longer" keeps the VM out of NUMA management. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1941. After a vMotion, the list can point to other processors. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1831.

## Phase 3: Other Wait

### 3.1 Run, Idle and Other Wait
- Verdict: change.
- Cause chain: a blocked vCPU and an idle vCPU both leave the Run state. The VMkernel books the time as Idle or as Other Wait.
- Counter: Run, Idle and Other Wait, percent of time, as 5-minute averages.
- Flat counter: a low Run alone does not separate an idle VM from a blocked VM.
- Wait or cause: it sorts a real wait from an accounting fault.
- Finding (sourced, high): the states of a vCPU always add up to 100%, and Other Wait is the part of Wait that is neither Idle nor Swap Wait. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2154; [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/other-wait.md), section Formula. So the sum of Idle and Other Wait is 100% minus Run, Ready, Co-stop and Swap Wait. Its test says only that Run is low.
- Finding (judgement, high): the step compares a peak with averages. The row of step 1.2 is a 20-second peak, and this step reads 5 minutes. A short block can be real and disappear in the average.
- Finding (judgement, medium): "the wait is real" at a Run that is not low fails on an affected build. A VM that runs half of the time halts in the other half, and the same fault applies to that half.
- Proposed change: read Run alone for "low". Send both results to step 3.1.1. A low Run on an affected build stays the only case that reads as clear.
- Requirement: R-E2-080 and R-E2-090 in [flow-structure.md](../requirements/flow-structure.md) asked for the build check only at a low Run. The architect has changed them: the build is checked at any Run, with an outcome for an affected build and a Run that is not low. The builder applies the proposed change.

### 3.1.1 ESXi build
- Verdict: change.
- Cause chain: on some builds, the VMkernel books a part of the halted time as Other Wait. No vCPU is blocked in that part.
- Counter: Other Wait, percent, beside the build.
- Flat counter: a build outside the affected range means that Other Wait is real.
- Wait or cause: neither, for the wrongly booked part.
- Finding (search summary, medium): article [338438](https://knowledge.broadcom.com/external/article/338438) lists 7.0.2 and 7.0.3 as affected and 8.0 Update 3j as fixed. It names no ESX 9 build. The step reads the range as every build between them, which is a fair reading.
- Finding (judgement, medium): on an affected build with a Run that is not low, the value is a mix of a real wait and wrongly booked idle time. The step has no outcome for it.
- Proposed change: add that outcome. Read the size of the wait as unknown, do steps 3.2 and 3.3, and act on what they find by themselves: a snapshot, a vMotion in the period or a shared device.
- Hand-off: right.

### 3.2 Other VMs
- Verdict: move.
- Cause chain: something that several VMs share, the host or the resource pool, makes all of them wait. The mechanism differs for each counter:
  - Ready. Host: too few free threads, on the host or on one NUMA node. Pool: its limit, or its shares on a busy host.
  - Co-stop. Host: one vCPU waits for a thread, and its siblings are held back. Pool: its limit holds one vCPU, with the same effect.
  - Overlap. Host: the VMkernel does IO work on a thread that runs a vCPU. The IO can belong to another VM. Pool: none.
  - Other Wait. Host: the ESXi build or a driver. Pool: none known.
- Counter: the counter that is high on this VM, read on the other VMs of the same ESXi host and the same resource pool, percent.
- Flat counter: only this VM high points to what is special about this VM. It does not clear the host or the pool: shares or a reservation can protect the other VMs, and an idle VM has nothing to wait for.
- Wait or cause: it sorts the causes.
- Finding (judgement, high): the check holds for Ready, Co-stop, Overlap and Other Wait. The flow has it under Other Wait only, so a VM with high Ready never reaches it.
- Finding (sourced, high): the datastore does not belong in this step. Other Wait shows no correlation with disk latency or outstanding IO. Evidence: [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/other-wait.md), section Observations, and [pull request 787](https://github.com/e1-rahabok/agent-e2/pull/787), which removed it.
- Evidence for the mechanisms: sourced for Overlap ([`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/overlap.md), section Mechanism) and for Co-stop from the Ready of a sibling vCPU ([`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/co-stop.md), section Causes). Judgement, high, for Ready and for a pool limit. Judgement, medium, for Other Wait.
- Proposed change: one check of the other VMs for the four counters, after step 1.2 and before phases 2 and 3. R-E2-063 in [flow-structure.md](../requirements/flow-structure.md) keeps the steps and their order, so the requirement changes first. The build of this review leaves the text of step 3.2 as it is.

### 3.3 Snapshots
- Verdict: change.
- Cause chain: a snapshot adds disk reads and metadata work. The vCPU that issued the IO is blocked.
- Counter: Other Wait, beside the presence and the age of a snapshot.
- Flat counter: no snapshot clears the step.
- Wait or cause: a cause.
- Finding (judgement, high): "the only one that can be removed at once" is wrong. Removing a snapshot merges its data, which adds disk load and stuns the VM at the end. On a busy VM it can take hours.
- Proposed change: keep the hand-off to the storage flow. The condition of the phase, Other Wait above its row, stays. The snapshot check for Co-stop is in step 2.3. Before the removal, check that no backup is using the snapshot, and remove it in a quiet hour.
- Hand-off: right.

## Metadata
- Remove [`vsphere/technology/cpu/metrics/comparisons/host-contention-metrics`](../../ai-knowledge/vsphere/technology/cpu/metrics/comparisons/host-contention-metrics.md) and [`vsphere/technology/cpu/metrics/comparisons/vm-contention-metrics`](../../ai-knowledge/vsphere/technology/cpu/metrics/comparisons/vm-contention-metrics.md) from `internal_derive`, unless a changed step links them.
- Add the files that steps link and `internal_derive` lacks: `run`, `net-run`, `consumption-metrics`, `hyper-threading`, and the flows that this flow opens.
- The two review notes stay open. The note on Co-stop gets [304570](https://knowledge.broadcom.com/external/article/304570) as the current source for snapshots.

# Review of the decision tree on more vCPUs

Decision tree: [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: steps 1, 2 and 3, and the verdicts. Kept: the misconception and the three readings themselves.
- Main fault: step 1 ends with "Keep: the vCPUs are not full" before step 2 reads the wait. A VM with Run at 60% and Ready at 30% gets that verdict, and nobody looks at the 30%.
- The order stays, because R-E2-091 in [flow-structure.md](../requirements/flow-structure.md) sets it: Run, then contention, then the guest.

## Steps

### 1 Run against Usage
- Verdict: change.
- Cause chain: threads of the guest fill every vCPU for the whole time.
- Counter: VM CPU Run, percent, owned by the VMkernel.
- Flat counter: a low Run with no wait means idle vCPUs, so more of them do not help.
- Wait or cause: neither. It shows use.
- Finding (judgement, high): Run is low when the vCPUs wait, because a stopped vCPU does not run. A low Run clears the size only after the wait is clear.
- Finding (judgement, high): Run is the average of the vCPUs. One full vCPU stays hidden. The verdict "keep" is still right, and the reason is that the work is not parallel.
- Finding (sourced, high): with Latency Sensitivity High, Run reads 100% on an idle VM. Evidence: [`vsphere/technology/cpu/configuration/latency-sensitivity`](../../ai-knowledge/vsphere/technology/cpu/configuration/latency-sensitivity.md), section Effect on metrics.
- Proposed change: a low Run still means that more vCPUs do not help. Go on to step 2 before the verdict, to see if the VM waits. Read Latency Sensitivity first, and use the busy time in the guest when it is High. Add Usage Disparity for one full vCPU.

### 2 Contention
- Verdict: change.
- Cause chain: ESXi stops the vCPUs, and more vCPUs make it harder to serve the VM.
- Counter: the 20-second peak of Ready, Co-stop, Overlap and Other Wait, percent.
- Flat counter: all green means that the VM gets the time that it asks for.
- Wait or cause: a wait.
- Finding (judgement, medium): Other Wait is no evidence on an affected ESXi build. Use step 3.1.1 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md).
- Hand-off: right.

### 3 Guest OS
- Verdict: change.
- Cause chain: ready threads wait for a vCPU inside the guest.
- Counter: run queue, threads per vCPU.
- Flat counter: a low queue means that no thread waits, so more vCPUs do not help.
- Wait or cause: a wait, in the Guest OS realm.
- Finding (judgement, medium): a high queue on one full vCPU is not a reason to add. The threads must be able to use the new vCPU.
- Proposed change: add only when the queue is high and every vCPU is busy.

## Verdicts
- Finding (judgement, high): "Add" names no size limit. The new size must fit one NUMA node of the smallest host of the cluster, in vCPUs and in memory, or the VM becomes wide.
- Finding (sourced, high): "Add" names no cost. CPU Hot Add must be on before, and by default it gives the guest one NUMA node. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1940. Without it, the VM needs a power-off.
- Proposed change: add both to the verdict "Add". Add the verdict "Keep, the VM waits: fix the wait first".

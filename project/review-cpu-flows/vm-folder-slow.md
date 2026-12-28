# Review of VM folder is slow, CPU part

Flow: [`vsphere/object-types/vm-folder/vm-folder-slow`](../../ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md). Fields, shared tables and vendor documents: [README.md](README.md). Only the CPU part is in scope.

## Summary
- The flow has no CPU step, and it needs none. A folder holds no CPU setting and no counter.
- Changed: 2.1.1 and 3.1.1. Kept as they are for CPU: 1.1, 2.1, 3.1, 3.2, 4.1, 4.2 and 4.3.
- The [memory review of this flow](../review-memory-flows/vm-folder-slow.md) covers the same two steps, and the memory build has changed them. The builder adds to that text.

## Steps with a change

### 2.1.1 Sub-metric of each member that is not green
- Verdict: change.
- Cause chain: the CPU sub-metrics are Ready, Co-stop, Overlap and Run. The first three are waits. Run shows use.
- Counter: the four sub-metrics, percent, of each VM.
- Flat counter: the four green on every VM clear the wait for CPU. They do not clear a slow clock.
- Wait or cause: three waits and one reading of use.
- Finding (judgement, high): several VMs with a red Run share a load, such as the same surge of users. Several VMs with a red Ready share a host, a pool or a limit. The step treats both alike.
- Proposed change: shared sub-metric Run → step 3.1.1. Shared sub-metric Ready, Co-stop or Overlap → step 3.1.

### 3.1.1 Shared factor inside the VMs
- Verdict: change.
- Cause chain: VMs from one template carry the same VM settings on every host.
- Counter: the CPU limit, Latency Sensitivity, Scheduling Affinity and the vCPU count of each slow VM.
- Flat counter: default settings clear the factor.
- Wait or cause: a cause, in the VM realm.
- Finding (judgement, medium): the bullet on VM settings from one template now names a memory limit and a CPU limit. Scheduling Affinity from a template is worse: every copy is tied to the same processors.
- Proposed change: extend that bullet with Scheduling Affinity and Latency Sensitivity.

## Steps kept for CPU
- 2.1: a folder where every score is green has no VM that waits. "The wait is inside the Guest OS" is the probable reading. A slow host stays possible, and step 3.1 finds the shared host.
- 3.1: a shared host or pool leads to the flow of that object, which reads its CPU.
- 1.1, 3.2, 4.1, 4.2 and 4.3 make no statement on CPU.

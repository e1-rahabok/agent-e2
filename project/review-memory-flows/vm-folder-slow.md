# Review of VM folder is slow, memory part

Flow: [`vsphere/object-types/vm-folder/vm-folder-slow`](../../ai-knowledge/vsphere/object-types/vm-folder/vm-folder-slow.md). Fields, shared tables and vendor documents: [README.md](README.md). Only the memory part is in scope.

## Summary
- The flow has no memory step, and it needs none. A folder holds no memory setting and no counter.
- Changed: 2.1.1 and 3.1.1. Kept as they are for memory: 1.1, 2.1, 3.1, 3.2, 4.1, 4.2 and 4.3.

## Steps with a change

### 2.1.1 Sub-metric of each member that is not green
- Verdict: change.
- Cause chain: VM Performance (%) contains Memory Wait, Memory Ballooned and Memory Zip Swap. The first is a wait. The other two show memory that was taken.
- Counter: the three sub-metrics, percent, of each VM.
- Flat counter: the three green on every VM clear memory below the guest.
- Wait or cause: Memory Wait is a wait. The other two are causes or traces of the past.
- Finding (judgement, high): the step treats every sub-metric that is not green as a wait. Several VMs with a yellow balloon and no guest page-in have no memory problem.
- Proposed change: if the shared sub-metric is Memory Ballooned or Memory Zip Swap, open [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md) for one of the VMs. It reads the guest counters and finds the cause. Apply the result to the others.

### 3.1.1 Shared factor inside the VMs
- Verdict: change.
- Cause chain: VMs that were deployed from one template carry the same VM settings. A memory limit in the template caps every one of them, on any host.
- Counter: the memory limit of each slow VM, beside its configured memory.
- Flat counter: no limit clears the factor.
- Wait or cause: a cause, in the VM realm.
- Finding (judgement, medium): the list has only factors of the guest and the application. A setting of the VM itself is missing, and step 3.1 does not find it either, because it is no shared object.
- Proposed change: add to the list: the same VM settings from one template, such as a memory limit or a CPU limit.

## Steps kept for memory
- 3.1: a shared host or resource pool leads to the flow of that object, which reads its memory. The hand-offs match.
- 1.1, 2.1, 3.2, 4.1, 4.2 and 4.3 make no statement on memory.

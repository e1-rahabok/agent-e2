# Review of the memory steps of parent flows

Fields, shared tables and vendor documents: [README.md](README.md). Only the memory steps are in scope.

## Summary
- Changed: the memory step of the four parents, resource pool steps 3.3 to 3.5, and ESXi steps 1.1, 3.2 and 4.2, which take over the DIMM checks. Kept: resource pool step 3.6, the order of the steps, and the return points of the four memory flows, which match the parent steps.

## VM is slow
Flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md).

### 3.2 Memory slow
- Verdict: change.
- Cause chain: three waits exist: a swapped or compressed page, a page on NVMe, and a guest page that the balloon took.
- Counter: Memory Wait, and guest page-in under a balloon.
- Flat counter: all three flat clear memory below the guest.
- Finding (judgement, high): the step says that the flow reads VM Memory Latency and VM Memory Consumed. Consumed is no sign of a wait, and the balloon and NVMe wait are not named.
- Proposed change: "It reads the memory wait of the VM, NVMe wait included, and the balloon. It also finds the cause." The guest paging that a balloon causes is read in the Guest OS memory flow.
- Hand-off: right, and it runs in every case.
- Check for a loop: step 2.1 opens the Guest OS flows, which open the Guest OS memory flow, which can open VM Memory slow. Step 3.2 opens VM Memory slow too. The flow standard keeps the two branches apart. The proposed return rule in [guest-os-memory-pressure.md](guest-os-memory-pressure.md) keeps this: no arrow from step 2.1 to a check of the VM is added.

## ESXi host is slow
Flow: [`vsphere/object-types/esxi/esxi-slow`](../../ai-knowledge/vsphere/object-types/esxi/esxi-slow.md).

### 2.3 Memory slow
- Verdict: change.
- Finding (judgement, high): the text names Latency, the state and the reclaimed memory. NVMe wait and guests that page under a balloon are missing.
- Proposed change: name the memory wait of the VMs, NVMe wait included, and add guest paging.

### 3.1 Children of the host
- Verdict: change the condition of the memory hand-off.
- Finding (judgement, high): "its memory latency is high" leaves out a VM that waits on NVMe or pages under a balloon.
- Proposed change: "its memory wait is not green, or its guest pages under a balloon". The same words in the resource pool flow, step 3.1.

### 1.1, 3.2 and 4.2 DIMM checks
- Verdict: change. They take over steps 2.5 and 2.6 of [ESXi Memory slow](esxi-memory-slow.md).
- Finding (judgement, high): these steps run in every case, so a failing DIMM is found without reclamation on the host.
- Proposed change: 1.1 reads the hardware health of the memory. 3.2 compares DIMM population and the BIOS memory settings with the peers. 4.2 searches vmkernel.log for memory errors and `ApeiPageRetire`.

## Cluster is slow
Flow: [`vsphere/object-types/cluster/cluster-slow`](../../ai-knowledge/vsphere/object-types/cluster/cluster-slow.md).

### 2.3 Memory slow
- Verdict: change, with the same words as the ESXi step.
- Finding (judgement, high): the same two signals are missing.
- Hand-off: right.

## Resource pool is slow
Flow: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md).

### 2.2 Memory slow
- Verdict: change, with the same words as the ESXi step. The mention of the limit and the shares stays.

### 3.3 Memory limit
- Verdict: change.
- Cause chain: as in step 3.1 of [Resource pool Memory slow](resource-pool-memory-slow.md).
- Counter: total Consumed of the pool against the limit.
- Finding (judgement, high): the condition here (only this pool is reclaimed, and the host has free memory) is better than the one in the memory flow. The memory flow takes it over.
- Finding (judgement, medium): the parent and the memory flow both do the check, so a change must be made two times.
- Proposed change: keep the conclusion here in one line and link the memory flow for the reading.

### 3.4 Shares and 3.5 Reservations
- Verdict: change the memory part.
- Finding (judgement, medium): the same duplicate as in 3.3.
- Proposed change: link steps 2.2 and 2.5 of the memory flow for memory. Keep the CPU text as it is, because CPU is out of scope.

### 3.6 Expandable reservation
- Verdict: keep, and add two facts. The [requirement on the resource pool flow](../requirements/flow-structure.md) asks for this step.
- Cause chain: an expandable child pool borrows reservation from its parent. One child can take all the spare reservation of the parent, and its siblings then get none. The effect is a refused power-on or a refused increase of a reservation.
- Finding (sourced, high): the setting slows no running VM. When no reservation is left, a VM cannot power on. Evidence: [`vsphere/technology/memory/resource-pool-memory-slow`](../../ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md), step 2.6; [`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../ai-knowledge/vsphere/object-types/cluster/concepts/admission-control-and-cluster-state.md).
- Proposed change: when step 2.6 leaves the memory flow, this step holds the reading for CPU and memory. Move two facts of step 2.6 here: Expandable is the default, and the setting slows no running VM.

## VM folder is slow
- See [vm-folder-slow.md](vm-folder-slow.md).

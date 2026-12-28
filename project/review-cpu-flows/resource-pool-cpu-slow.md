# Review of Resource pool CPU slow

Flow: [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 1.1, 2.1, 2.2, 2.3. Kept as it is: none. One bullet of 2.3, on the reservation type, is removed.
- Main fault: "if the pool or a parent pool has a limit, the limit is the cause". A limit far above the use of the pool does nothing. Max Limited, which the step names later, is the proof.
- The flow does not say which case each step needs. A limit acts at all times. Shares and reservations act only when threads are short, or when a parent pool is at its limit.

## Phase 1: Problem

### 1.1 Where the wait sits
- Verdict: change.
- Cause chain: the pool caps or divides CPU. The VMkernel of each host enforces the result on the VMs.
- Counter: VM CPU Ready and Co-stop of the VMs in the pool, against the VMs of other pools on the same hosts, percent.
- Flat counter: VMs of the pool with green Ready and Co-stop clear the pool.
- Wait or cause: it reads the wait and sorts the causes.
- Finding (judgement, high): the step reads Core Utilization to see if a host is full. At 100% Core Utilization, up to half of the threads can be free. Thread Utilization answers the question.
- Finding (judgement, high): one waiting VM in the pool has no next step.
- Finding (judgement, medium): a limit need not be a round number. The flat line is the sign.
- Proposed change: read Thread Utilization, with the table in [README.md](README.md), section Common reading of a busy host. Read Max Limited of the VMs here, because it separates a limit from every other cause in one reading.
- Hand-off: one VM → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md). Other pools wait too → the host flow, as today.

## Phase 2: Cause

### 2.1 Limit on the pool or a parent
- Verdict: change.
- Cause chain: the VMs of the pool together have used the MHz of the limit. The VMkernel holds their vCPUs back, with free threads on the host.
- Counter: Max Limited, milliseconds, or %MLMTD, percent.
- Flat counter: Max Limited at 0 on the waiting VMs clears every limit.
- Wait or cause: a cause.
- Finding (judgement, high): the presence of a limit is read as the cause, for the reason in the summary.
- Finding (sourced, high): the parent flow has the better condition: only this pool waits, the hosts have spare CPU and the Usage of the pool is flat. Evidence: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md), step 3.2.
- Finding (judgement, high): no action is given.
- Proposed change: the limit is the cause when Max Limited is above 0 on the waiting VMs. Without that counter, use the condition of the parent flow. Max Limited does not say whose limit it is, so read the VM's own limit first, then each pool up to the cluster.
- Action check: raise or remove the limit. It works at once on a running pool (judgement, high). The pool then takes more CPU from the cluster, so read the free threads of the hosts first.

### 2.2 Shares against sibling pools
- Verdict: change.
- Cause chain: threads are short. The parent divides CPU between its children by shares.
- Counter: shares of each sibling, divided by the vCPUs of its running VMs.
- Flat counter: free threads on the hosts and no parent at its limit mean that shares have no effect.
- Wait or cause: a cause.
- Finding (judgement, medium): "if the hosts are not busy, the shares are not the cause" has one exception. A parent pool at its limit divides by shares with free threads on the hosts. The memory review has the same exception.
- "A level with both is a mistake" stays. The vendor allows pools and VMs at one level with Scalable Shares on ([Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 77). The knowledge base still calls it a design error, because the weight of the pool then moves with every VM: [`vsphere/object-types/resource-pool/resource-pool-design`](../../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-design.md), section Siblings and Scalable Shares. The knowledge base wins.
- Finding (judgement, medium): the shares of two pools compare only after a division by the vCPUs of their VMs.
- Proposed change: add the exception and the division. Add an outcome: the shares are the cause when threads are short and each vCPU of this pool gets less than a vCPU of the sibling.
- Hand-off: right.
- Action check: turn on Scalable Shares, or raise the shares of the pool. Both act at once and take CPU from the siblings. When all hosts are short, shares only choose who waits.

### 2.3 Reservations of siblings and parents
- Verdict: change, and remove the last bullet.
- Cause chain: a sibling uses the CPU that it reserved. Less is left for the shares of this pool.
- Counter: the reservation of each sibling, MHz, beside its Usage, MHz.
- Flat counter: a sibling with a large reservation and a low Usage takes nothing. CPU that is reserved and idle goes to others.
- Wait or cause: a cause, only when threads are short.
- Finding (sourced, high): "a large reservation leaves less CPU for the shares of this pool" is true only for the part in use. Evidence: [`vsphere/architecture/resource-controls`](../../ai-knowledge/vsphere/architecture/resource-controls.md), section Reservation: CPU vs memory.
- Finding (sourced, high): the type fixed or expandable is read during admission control, when a VM powers on. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1889, Expandable Reservation.
- Finding (judgement, high): so the type slows no running VM. The memory review removes the same check from its technology flow. The parent flow has a step for this setting, so this flow does not need it.
- Proposed change: compare the Usage of the siblings with their reservations. Remove the bullet on expandable reservations.
- Action check: lower a reservation that is larger than the need of its pool. It works at once and removes the guarantee of the sibling.

## Metadata
- Remove [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md) from `internal_derive`, and "Known bug search terms" from `source.path`. A Level 3 flow has no log step and no bug step.
- Add the flows that this flow opens to `internal_derive`.

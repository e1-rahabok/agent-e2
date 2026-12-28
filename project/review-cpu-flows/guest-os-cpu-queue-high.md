# Review of Guest OS CPU queue is high

Flow: [`guest-os/cpu/guest-os-cpu-queue-high`](../../ai-knowledge/guest-os/cpu/guest-os-cpu-queue-high.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: steps 1, 2, 3 and 4. Moved: steps 5 and 6, to the Windows and Linux flows. Kept as it is: none.
- Main fault: step 3 gives locks as a cause of the queue. A thread that waits for a lock is blocked, and a blocked thread is not in the queue.
- The queue is a real wait, in the Guest OS realm. The flow is right to start from it.

## Steps

### 1 Queue per vCPU
- Verdict: change.
- Cause chain: a thread is ready, and every vCPU that it may use runs another thread. It waits in the queue of the guest.
- Counter: run queue, threads per vCPU, owned by the Guest OS. ESXi cannot see it.
- Flat counter: a low queue means that threads do not wait for a vCPU. It does not mean that each thread runs fast.
- Wait or cause: a wait.
- Finding (judgement, high): "stop: CPU is not the cause" overstates. One thread on a slow clock, or a vCPU on a shared core, is slow with a queue of 0.
- Finding (judgement, medium): the queue is a count at one moment every 20 seconds. Many threads that wake together give a high sample with idle vCPUs.
- Proposed change: green → the queue is not the cause. If one thread or one vCPU is full, go on with step 2. Otherwise return to the flow that opened this one.

### 2 Per vCPU time
- Verdict: change.
- Cause chain: it sorts the work: all vCPUs full, or some.
- Counter: busy time of each vCPU, percent, in the guest.
- Flat counter: every vCPU with idle time beside a queue means bursts or a restriction on where threads may run.
- Wait or cause: it sorts the causes.
- Finding (sourced, high): the third case, a queue with idle vCPUs, is missing. Microsoft explains it: requests arrive at random, and the processor is not the bottleneck. Evidence: [Microsoft Learn](https://learn.microsoft.com/en-us/biztalk/technical-guides/system-level-bottlenecks).
- Finding (sourced, high): a vCPU that ESXi has stopped looks busy in the guest. Evidence: [`vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu`](../../ai-knowledge/vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu.md), section Frozen time. So "busy" can be wrong in every branch, and today only the branch "every vCPU busy" reads the VM.
- Proposed change: three branches. All busy → step 4. Some busy → step 3, and step 4 for the wait of those vCPUs. None busy → bursts: report the thread design of the application, and do not add vCPUs.

### 3 In-guest cause
- Verdict: change.
- Cause chain: the threads may run only on some vCPUs, or a driver holds a vCPU, so ready threads stand behind it.
- Counter: kernel, interrupt and DPC time of each vCPU, percent; context switches per second.
- Flat counter: low kernel and interrupt time on the full vCPU puts the cause in the application.
- Wait or cause: a cause, in the Guest OS realm.
- Finding (sourced, high): locks do not fill the queue, for the reason in the summary. Evidence: [`guest-os/cpu/metrics/run-queue`](../../ai-knowledge/guest-os/cpu/metrics/run-queue.md), section Meaning: threads in the processor queue. A spin lock is different: it burns CPU time and looks like work (judgement, high).
- Finding (judgement, medium): the restriction on where threads run is missing: the processor affinity of a process, or interrupts that all go to one vCPU.
- Proposed change: list what fits a queue on some vCPUs: a process with processor affinity, interrupts on one vCPU, a driver, a spin lock. Give blocking locks as the reason for slow work with a low queue.
- Hand-off: Linux interrupts → step 2.6 of [`guest-os/system/troubleshooting/linux-os-slow`](../../ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md).
- Action check: spreading interrupts or removing the affinity works at once in the guest. It is lost at a restart when it was set by hand.

### 4 Wait below the guest
- Verdict: change.
- Cause chain: ESXi stops a vCPU. The guest clock counts the gap as busy time, and threads queue behind it.
- Counter: VM CPU Ready and Co-stop, percent, owned by the VMkernel. Steal Time in Linux when the steal clock is on.
- Flat counter: Ready, Co-stop and Overlap at 0 clear the VM.
- Wait or cause: a wait in the VM realm that makes the guest wait worse.
- Finding (sourced, high): Steal Time leaves out Overlap, so a Steal Time of 0 does not clear the VM. Evidence: [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/latency.md), section Contrast with Linux Steal Time.
- Finding (judgement, high): for a VM with no wait, "needs more vCPUs" skips the clock and the NUMA fit. The decision tree holds the full check: [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md).
- Finding (judgement, high): VM CPU slow, step 1.2, opens the Windows or Linux flow when all is green. Those open this flow again.
- Proposed change: open the VM flow at step 1.2. If it is green, open the decision tree. Add the return rule of [README.md](README.md), section Return rule between flows.

### 5 Guest OS logs and 6 Vendor articles
- Verdict: move to the Windows and Linux flows, as steps before the verdict.
- Finding (sourced, high): a Level 3 flow has no log step and no bug step. Evidence: [flow standard](../knowledge-rules/flow-standard.md). The Windows and Linux flows have neither step today, so a plain removal would lose the check.

## Format
- The flow is in the older numbered form. The builder converts it to the phase form of the [flow standard](../knowledge-rules/flow-standard.md) in the same change: phase 1 has the queue and the time of each vCPU, phase 2 has the cause in the guest and the wait below it.

## Metadata
- Add [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md) to `internal_derive`.

# Review of the decision tree on memory overcommit

Decision tree: [`vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: a, b, c and d, with a new section Verdicts. Kept: the principle that the point of harm depends on the workload.
- Main fault: "no ballooning" ends the tree with "Not affected". A VM whose driver is missing is swapped with a balloon of 0, and the tree clears it. The tree's own second misconception says so.
- The four steps follow [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 34. That text says "suggests" where the tree gives a verdict.

## Steps

### a Ballooning
- Verdict: change.
- Cause chain: the host is short, sets a balloon target, and the guest gives pages.
- Counter: VM Memory Ballooned, KB.
- Flat counter: 0 means no balloon now. It does not exclude compression and swap.
- Wait or cause: a cause.
- Finding (sourced, high): the arrow "no ballooning → Not affected" contradicts the note in the vendor text that the indicator needs a working driver. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 34, step a.
- Proposed change: remove the exit. Do steps a, c and d in every case.

### b Consumed against Active
- Verdict: remove as a step.
- Cause chain: none. Consumed above Active is the normal state of a VM, because idle pages stay in Consumed.
- Counter: Consumed and Active, KB.
- Flat counter: no conclusion is given for Consumed near Active.
- Wait or cause: neither.
- Finding (judgement, high): the reading is almost always true, so it tells an affected VM from a healthy one in few cases.
- Finding (sourced, high): the vendor text keeps the step and says "suggests". Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 34, step b.
- Finding (judgement, medium): the conclusion of the vendor text fails for a VM that swaps in, where Consumed can still be above Active.
- Proposed change: replace it with ESXi Memory State, which tells overcommit from a limit. The table is in [README.md](README.md), section Common reading of the host state.

### c Host swap and compression
- Verdict: change.
- Cause chain: ESXi took pages. If the guest touches one, the vCPU waits.
- Counter: swap-in rate and decompression rate, KBps, and VM Memory Latency, percent.
- Flat counter: rates at 0 with an amount above 0 mean pressure in the past and no wait now.
- Wait or cause: the amounts are a trace, and the rates and Latency are the wait.
- Finding (sourced, high): the question asks about now, and the step reads amounts. Evidence: [`vsphere/technology/memory/concepts/swap-and-compression`](../../ai-knowledge/vsphere/technology/memory/concepts/swap-and-compression.md), section Swap out vs swap in.
- Proposed change: read the two rates and Latency. Use the amounts only for "at risk".

### d Guest OS swap
- Verdict: change.
- Cause chain: as in step 4 of the [Guest OS memory flow](guest-os-memory-pressure.md).
- Counter: guest page-in and cache re-reads, pages per second.
- Flat counter: a balloon with flat page-in does not affect the VM.
- Wait or cause: a wait, in the Guest OS realm.
- Finding (judgement, high): this is the only signal that a balloon hurts, and the tree reads it last and names no counter.
- Proposed change: read it together with step a. Name the counters.

## Verdicts to add
- Yes, by host swap or compression: Latency is not green, the rates are above 0, and the host state is Soft or worse. Open [`vsphere/technology/memory/esxi-memory-slow`](../../ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md).
- Yes, through the guest: the balloon grew, guest page-in rose with it, and the host state is Soft or worse. Open the same flow.
- The VM is affected by a limit: the same signals with the host state High or Clear and a target above 0. Overcommit is not the cause. Open [`vsphere/technology/memory/vm-memory-slow`](../../ai-knowledge/vsphere/technology/memory/vm-memory-slow.md).
- The VM still pays for past overcommit: the state is High or Clear, the targets are 0, and the rates are above 0. Open the same flow.
- At risk: memory is ballooned, compressed or swapped, with no wait and no guest page-in.
- No: nothing is reclaimed, and Latency is green.
- A host with memory tiering: add NVMe wait, or send the question to [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](../../ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md).

## Metadata
- `internal_derive` is empty. Add the flows and concepts that the verdicts link.

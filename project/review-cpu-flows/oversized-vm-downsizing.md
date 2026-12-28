# Review of the decision tree on downsizing

Decision tree: [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: steps 1 to 5 and the verdicts. Kept: the misconception on the owner.
- Main fault: "all vCPUs balanced and low → the application cannot use even one vCPU" is wrong arithmetic. A VM with 32 vCPUs at 12% each uses the time of about 3.8 vCPUs.

## Steps

### 1 Utilization over a long window
- Verdict: change.
- Cause chain: the guest has more vCPUs than ready threads, so vCPUs idle.
- Counter: VM CPU Run, percent, and the vCPU count. Together they give the vCPUs in use.
- Flat counter: a high Run in the busy hours means that the VM needs its size.
- Wait or cause: neither.
- Finding (sourced, high): Usage and Demand move with the clock and Hyper-Threading, so they do not fit the sizing of a guest. Evidence: [`guest-os/system/guest-os-sizing`](../../ai-knowledge/guest-os/system/guest-os-sizing.md), section CPU: exclude.
- Finding (judgement, medium): an average over 90 days hides the monthly peak. Use the busy hours of a full business cycle.
- Proposed change: read the peak of configured vCPUs minus Idle, as in the sizing formula of that file.

### 2 Run queue and context switch, 3 Contention
- Verdict: change.
- Cause chain: a queue in the guest or a wait of the VM hides demand.
- Counter: run queue, threads per vCPU; Ready, Co-stop, Other Wait and Swap Wait, percent.
- Flat counter: both low mean that the use in step 1 is the whole demand.
- Wait or cause: both are waits.
- Finding (judgement, high): no outcome. A high queue ends the case for a smaller VM. A high Ready or Co-stop with a low use makes it stronger, because a smaller VM is easier to serve.
- Proposed change: write these two outcomes into the steps.

### 4 Usage Disparity
- Verdict: change.
- Cause chain: threads that cannot run in parallel fill a few vCPUs.
- Counter: the highest vCPU and the gap to the lowest, percent.
- Flat counter: a small gap means that the load is spread. It does not mean that it is small.
- Wait or cause: neither.
- Finding (judgement, high): the arithmetic of the summary. The same sentence stands in [`vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity.md), section Interpretation.
- Proposed change: the vCPUs in use are the average multiplied by the vCPU count. "Cannot use even one vCPU" holds only when that product is below 1.

### 5 Usage against Run
- Verdict: change.
- Finding (judgement, medium): the reading is right and comes too late. It decides which counter step 1 may trust.
- Proposed change: move it into step 1.

## Verdicts
- Finding (judgement, high): "some vCPUs saturated → real demand on few vCPUs" stops before the answer. If 2 of 16 vCPUs are full, the VM can still give back most of the other 14.
- Finding (judgement, high): no cost is named. Fewer vCPUs need a power-off. Software with a fixed thread count or a license for each vCPU needs a change too.
- Proposed change: Downsize: low use, low queue, to the vCPUs in use plus headroom, in steps. Downsize with care: a few full vCPUs, down to the count of busy threads plus headroom. Keep: high use in the busy hours, or a high queue.
- The check after the change, which step 2 has, stays.

## Metadata
- Replace `usage` in `internal_derive` by the counters that the changed steps link. Add [`guest-os/system/guest-os-sizing`](../../ai-knowledge/guest-os/system/guest-os-sizing.md).

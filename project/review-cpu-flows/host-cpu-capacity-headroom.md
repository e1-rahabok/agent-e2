# Review of the tree on host CPU headroom

Decision tree: [`vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: steps 1 to 5 and the verdicts. Kept: the misconception on Usage above 100%.
- Main fault: the tree has no branches. Every step leads to the next, and the verdict uses only steps 2 and 3. A host whose VMs wait gets "new VMs can go on" when its cores have idle time.

## Steps

### 1 Contention
- Verdict: change.
- Cause chain: VMs of the host already wait, so one more vCPU adds to it.
- Counter: worst and 90th percentile of VM CPU Ready and Co-stop, percent.
- Flat counter: green means that the host serves its present VMs.
- Wait or cause: a wait of the VMs.
- Finding (judgement, high): the step has no outcome, for the reason in the summary.
- Proposed change: 90th percentile not green → no headroom until [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md) has found the cause. Only one VM not green → open its flow, and go on.

### 2 Core Utilization and 3 Thread Utilization
- Verdict: change.
- Cause chain: free cores give a new vCPU full speed. Free threads give it a shared core.
- Counter: both, percent of time, in the busy hours.
- Flat counter: low values on both mean room.
- Wait or cause: neither. They show use.
- Finding (judgement, high): "Core Utilization below 100%" as an average of 5 minutes is true for nearly every host, also at 99%. As a test for headroom it lets almost everything pass.
- Finding (sourced, high): the tree keeps a host at 80 to 90% Thread Utilization. The VM flow calls the host busy from 75%. Evidence: [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml), `flow-host-cpu-busy`. A host kept at its target is always the root cause in the other flow.
- Proposed change: use the table in [README.md](README.md), section Common reading of a busy host, for the state now. Keep the 80 to 90% target until the author answers Q-E2-278 in [author-questions.md](../author-questions.md).
- The row `host-cpu-cores-free` in [thresholds-capacity.yaml](../../ai-knowledge/catalog/thresholds-capacity.yaml) quotes the verdict. Change both together.

### 4 Usage in MHz
- Verdict: change.
- Finding (judgement, medium): the step names a counter and no reading. Usage depends on the clock and shows no free thread.
- Proposed change: use it for the size of the demand in MHz when a VM comes from a host with another clock. Leave it out in the other cases.

### 5 Peak Core Usage and Imbalance
- Verdict: change.
- Finding (judgement, high): no outcome. One full NUMA node beside free nodes means that a new VM fits only on the free node.
- Proposed change: read the free threads of each NUMA node, and compare the largest free node with the size of the new VM.

## Verdicts
- Finding (judgement, high): the verdict leaves out what the new VM needs: its vCPU count, its reservation and the reserve for a host failure.
- Finding (sourced, high): a VM with a reservation powers on only if enough CPU is unreserved. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1826.
- Proposed change: Yes: no waiting VMs, free threads on one node for the size of the VM, and room for its reservation. Yes, at lower speed: free threads and no free cores. No: waiting VMs, or no node with enough free threads.
- For a cluster with DRS, the question belongs to the cluster, because DRS places the VM.

## Metadata
- `internal_derive` lists two files that no step links. The counters that the steps link stand in `related`. Swap them.

# Review of Cluster CPU slow

Flow: [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 1.1, 1.2, 1.3, 2.1, 2.2, 2.3, 2.4. Kept as it is: none.
- Main fault: three steps end with a reading and no next flow: 1.2, 1.3 and 2.4.
- Second fault: step 2.2 reads a reserve for a host failure as a shortage. The reserve is a risk. The VMs run on all hosts today, so it explains no wait today.

## Phase 1: Problem

### 1.1 VM Ready and Co-stop
- Verdict: change.
- Cause chain: VMs wait on their hosts. The cluster only decides where a VM runs.
- Counter: worst and 90th percentile of VM CPU Ready and Co-stop, percent.
- Flat counter: all green means that no VM of the cluster waits for a thread.
- Wait or cause: a wait of the VMs.
- Finding (sourced, high): the time that a limit holds back is inside Ready, so pools with limits raise this row on an idle cluster. Evidence: [`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/contention.md), section Limitation.
- Finding (judgement, high): the flow does not ask where the waiting VMs run. All on one host is a host case. All in one pool is a pool case.
- Proposed change: before phase 2, group the waiting VMs by host and by pool. One host → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md). One pool, or Max Limited above 0 → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md). Spread over hosts and pools → phase 2.
- Hand-off: the flow of the one waiting VM is named without an arrow in the text and is missing in the chart. Add both.

### 1.2 Host speed
- Verdict: change.
- Cause chain: as in step 1.2 of [ESXi CPU slow](esxi-cpu-slow.md).
- Counter: %A/MPERF of busy processors, percent.
- Flat counter: 100 or more on every host clears the step.
- Wait or cause: neither. It is a loss of speed.
- Finding (judgement, high): the step says what a low speed does and gives no next step.
- Proposed change: one slow host → ESXi CPU slow, phase 3, for that host. All hosts slow → compare the BIOS profile and the power cap of the hosts, which often come from one server profile.

### 1.3 vSAN CPU Ready
- Verdict: change.
- Cause chain: a vSAN world waits for a thread. The IO of every VM that it serves takes longer.
- Counter: CPU Ready of the vSAN worlds, percent, owned by the VMkernel.
- Flat counter: near 0 clears the step.
- Wait or cause: a wait of the VMkernel. For a VM it is a cause of disk latency.
- Finding (sourced, high): the VM sees this as storage latency. Evidence: [`vsphere/architecture/overhead`](../../ai-knowledge/vsphere/architecture/overhead.md), section CPU metrics. VM CPU Ready does not move, so the step cannot explain the symptom of this flow.
- Finding (judgement, high): the step has no limit, no conclusion and no next flow.
- Proposed change: if it is clearly above its usual level, open [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../../ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md) with this result, and relieve the busy host by phase 2. No source gives a limit, so compare with the other hosts and with a normal period.

## Phase 2: Cause

### 2.1 Hot hosts
- Verdict: change.
- Cause chain: some hosts are short of threads while others have them.
- Counter: the count of high and low hosts, and Thread Utilization of each host, percent.
- Flat counter: no high host means that no host is short as a whole.
- Wait or cause: a cause.
- Finding (judgement, medium): a high host needs Thread Utilization above 80%, and the VM flow calls a host busy from 75%. A host at 77% is the cause in one flow and invisible here. The metric keeps its definition. The step must also read the hosts of the waiting VMs directly.
- Finding (judgement, high): the step ends without a next step for the hot host.
- Proposed change: name the hosts of the waiting VMs. Hot host and cool hosts → step 2.3, which finds why DRS does not move VMs. Hot hosts only → step 2.2. No hot host → ESXi CPU slow, phases 3 and 4, for the hosts of the waiting VMs.
- Action check: a vMotion by hand helps at once. It does not last when DRS has a reason to move the VM back.

### 2.2 Cluster-wide Thread Utilization against usable capacity
- Verdict: change.
- Cause chain: the demand of all VMs is more than the threads of all hosts.
- Counter: Cluster-wide ESXi CPU Thread Utilization, percent.
- Flat counter: free threads in the total mean that placement or a setting is the cause.
- Wait or cause: a cause, only when the threads of the running hosts are in use.
- Finding (judgement, high): usable capacity leaves out the reserve for a host failure and the buffer. A cluster above it is at risk when a host fails. The VMs of today still use every running host.
- Proposed change: two readings. Against the threads of the running hosts: full → the cluster is short now. Against the usable capacity: full → report a capacity risk, and go on with the search for the cause.
- Action check: adding a host takes days. Until then, reduce oversized VMs, move VMs to another cluster, or raise the shares of the important VMs.

### 2.3 DRS
- Verdict: change.
- Cause chain: DRS sees a better host and does not move the VM, or is not allowed to.
- Counter: VM DRS Score and Cluster DRS Score, percent.
- Flat counter: a score above 80% means that DRS sees no loss of performance. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 79.
- Wait or cause: a cause, together with a hot host.
- Finding (sourced, high): the step reads the score and gives no value. Below 80% points to a possible loss. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 79.
- Finding (sourced, high): recommendations that wait for a person are missing. They can also stop DRS from making new ones. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 76. VMs with an automation level of their own are missing too. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 77.
- Finding (judgement, high): "powered-on idle VMs" do not block a migration. They only take memory and a little CPU.
- Finding (judgement, medium): the score is an average weighted over VMs and also covers memory and network, so a high score does not clear one waiting VM. Read the lowest VM scores.
- Proposed change: add the two readings and the value. Remove the idle VMs.
- Action check: apply the waiting recommendations, which works at once. Then remove the rule or the override that is not needed. Level 4 or 5 of the threshold gives more vMotions, for bursty loads. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 78.

### 2.4 Monster VMs
- Verdict: change.
- Cause chain: a wide VM needs many threads at about the same time, and only few hosts can take it.
- Counter: Co-stop and Ready of the large VM, percent. The ratio to the host is a size.
- Flat counter: Co-stop and Ready green on the large VMs clears them, whatever the ratio.
- Wait or cause: the ratio is a risk. It is a cause only with the wait beside it.
- Finding (judgement, high): the phase intro concludes "monster VMs, or a limit on a resource pool" when no host is high. Affinity, Latency Sensitivity, a full NUMA node and the Side-Channel-Aware Scheduler fit the same reading.
- Finding (judgement, high): the step has no hand-off for a monster VM that waits. The phase intro names a size change only after DRS, which is right.
- Proposed change: read the wait of each large VM. Not green → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md), step 2.3. Large and little used → [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../../ai-knowledge/vsphere/technology/cpu/decision-tree/oversized-vm-downsizing.md).
- Action check: a smaller VM needs a power-off and the consent of its owner.

## Metadata
- Remove [`vsphere/architecture/log-files`](../../ai-knowledge/vsphere/architecture/log-files.md) from `internal_derive`, and "Log lines" from `source.path`. A Level 3 flow has no log step.
- Add the files that steps link and `internal_derive` lacks: `overhead`, `provider-consumer`, `run-vs-used`, `esxtop/cpu` and the flows that this flow opens.

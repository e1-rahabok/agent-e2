# Review of ESXi CPU slow

Flow: [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md). Fields, shared tables and vendor documents: [README.md](README.md).

## Summary
- Changed: 1.1, 1.2, 2.1, 2.1.1, 2.1.2, 3.1, 3.2, 3.3, 3.4, 4.1, 4.2. Kept: 4.3.
- Main fault: the flow mixes a VM that waits with a VM that runs slowly. Phase 3 opens for waiting VMs and starts with power settings, which raise no Ready by themselves.
- Two steps state the mechanism the wrong way round: 3.4 on the Side-Channel-Aware Scheduler and 4.2 on `numa.vcpu.maxPerMachineNode`.
- Missing: a limit on many VMs as a cause, a full NUMA node beside an empty one, CPU affinity of the VMs, and an action for a host that is short of threads.

## Phase 1: Problem

### 1.1 VM Ready and Co-Stop
- Verdict: change.
- Cause chain: the VMs of the host want threads and do not get them. The VMkernel records it on each VM.
- Counter: worst and 90th percentile of VM CPU Ready and Co-stop, percent.
- Flat counter: all green means that no VM waits for a thread on this host.
- Wait or cause: a wait of the VMs. The host is the provider and does not wait.
- Finding (sourced, high): Ready contains the time that a limit holds back. A pool with a limit can raise the 90th percentile on a host with idle cores. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2154, %MLMTD; [`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](../../ai-knowledge/vsphere/technology/cpu/metrics/virtual-motherboard/contention.md), section Limitation. The flow never looks for a limit.
- Finding (judgement, medium): "The cause is that VM or those VMs" overstates. One VM can also wait because its NUMA node is full. Say that the search starts at that VM.
- Finding (judgement, high): one waiting VM opens VM CPU slow, whose step 2.2 opens this flow again.
- Proposed change: add a bullet. If the waiting VMs share a pool, or their Max Limited is above 0, open [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](../../ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md) before phase 2. Add the return rule of [README.md](README.md), section Return rule between flows.

### 1.2 Host speed
- Verdict: change.
- Cause chain: the processor runs below its base clock, because of the policy, the BIOS, heat or a power cap.
- Counter: %A/MPERF in esxtop, percent of the base clock, owned by the hardware.
- Flat counter: 100 or more on the busy processors clears the speed.
- Wait or cause: neither. It is a loss of speed for every VM on the host.
- Finding (sourced, high): the ratio times the base clock is the current clock. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 2156. An idle processor clocks down by design, so a low value on it means nothing (judgement, high).
- Finding (search summary, medium): article [385894](https://knowledge.broadcom.com/external/article/385894) asks for 100 or more.
- Proposed change: read the ratio only on processors that are busy. "Far below" becomes "clearly below 100 while the processor is busy".
- Hand-off: phase 3, steps 3.1 and 3.2 only. Hyper-Threading does not change the clock.

## Phase 2: Load

### 2.1 Thread and Core Utilization
- Verdict: change.
- Cause chain: a vCPU needs one free thread. When all are in use, it waits.
- Counter: Thread Utilization and Core Utilization, percent of time.
- Flat counter: free threads in every NUMA node mean that load is not the cause.
- Wait or cause: a cause.
- Finding (judgement, high): the symptom rows are met at 41% Thread Utilization. More than half of the threads are then free, and "the host is out of CPU" is wrong. The state at that point is that nearly every core is in use, so the next vCPU shares a core and runs slower.
- Finding (sourced, high): VM CPU slow uses 75% for the same question. Evidence: [thresholds-performance.yaml](../../ai-knowledge/catalog/thresholds-performance.yaml), `flow-host-cpu-busy`.
- Finding (judgement, high): the outcomes leave gaps. A host with Core Utilization at 85% and Thread Utilization at 38% is neither "busy" nor clearly free by the rows that the step names.
- Finding (judgement, medium): the hand-off to the cluster flow is right. The step gives no action for a host outside a DRS cluster.
- Proposed change: use the table in [README.md](README.md), section Common reading of a busy host. Add the action below.
- Hand-off: right for the cluster flow.
- Action check: move VMs to a host with free threads. A vMotion works at once. It lasts only if DRS agrees, so read why DRS did not do it. When every host is short, add capacity or reduce oversized VMs.

### 2.1.1 Hypervisor CPU
- Verdict: change.
- Cause chain: kernel work takes threads before the VMs, because it has priority.
- Counter: Usage of the groups system, vim and iofilters, MHz.
- Flat counter: a small share against the group user clears the step.
- Wait or cause: a cause.
- Finding (judgement, high): the step opens only when utilization is high. The Overlap of a VM leads here too, and it can come from a burst of packets on a host with a moderate average.
- Finding (judgement, medium): "or move VMs" does not say which VMs. Moving a VM with little IO does not lower the kernel work.
- Proposed change: open the step also for Overlap. Action now: move the VM with the most packets or IOPS. Action later: size with the static values.

### 2.1.2 Imbalance and hot core
- Verdict: change, and add the NUMA node.
- Cause chain: threads are free, and the VMkernel cannot use them for this VM. The VM is tied to a node or a list, or its node is full.
- Counter: Core Utilization of each NUMA node, percent, then the ratio of running threads to running cores.
- Flat counter: nodes with similar load clear this step.
- Wait or cause: a cause, when a node is full. The ratio alone shows a loss of speed.
- Finding (judgement, high): the condition "ESXi CPU Core Utilization is below two times ESXi CPU Thread Utilization" is also true on a host with no idle core. Example: Core at 100% and Thread at 60%. Today the entry condition of the step keeps most of these hosts out. With the common table they come in, so add "and Core Utilization is below 100%".
- Finding (sourced, high): "the cause is in the settings of the host or of its VMs" contradicts the concept file, which names the workload and NUMA placement. Evidence: [`vsphere/technology/cpu/concepts/hyper-threading`](../../ai-knowledge/vsphere/technology/cpu/concepts/hyper-threading.md), section Imbalance signal.
- Finding (search summary, medium): the VMkernel can put VMs that talk to each other on one node and leave another node nearly empty. Evidence: [314059](https://knowledge.broadcom.com/external/article/314059). The option behind it is off by default from vSphere 9.1. Evidence: [439993](https://knowledge.broadcom.com/external/article/439993).
- Finding (judgement, medium): a 5-minute average hides cores that take turns. Use esxtop in the slow period.
- Proposed change, as step text: read the utilization of the processors of each NUMA node. If one node is full and another has idle cores, find the VMs of the full node (NHN in esxtop) and read steps 4.1 to 4.3 for them. On ESXi 7.x and 8.x, also read `Numa.LocalityWeightActionAffinity`.
- Action check: the option at 0 is a host setting. The placement is redone after a vMotion or a power cycle of the VMs. The cost is less cache locality.

## Phase 3: Self configuration

### 3.1 ESXi power policy
- Verdict: change.
- Cause chain: the policy asks for a lower clock. The processor sets it. Each vCPU does less work in a second.
- Counter: %A/MPERF on busy processors.
- Flat counter: 100 or more clears the step, whatever the policy says.
- Wait or cause: a cause of low speed. It raises Ready only through longer run time on a host that is already busy.
- Finding (judgement, high): phase 3 opens for VMs that wait on a host that is not busy. A low clock cannot explain that wait.
- Finding (sourced, high): for Low Power and Custom, "set it to High Performance" differs from two other flows. [`vsphere/object-types/cluster/cluster-slow`](../../ai-knowledge/vsphere/object-types/cluster/cluster-slow.md), step 3.2, and [`vsphere/object-types/esxi/esxi-slow`](../../ai-knowledge/vsphere/object-types/esxi/esxi-slow.md), step 2.2, set Balanced and an OS controlled BIOS. The vendor agrees with them: Balanced is the default, and High Performance can be slower when many cores are idle. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 31. Balanced wins.
- Finding (sourced, high): the first bullet reads Usage below Core Utilization as a clock that dropped, which is right. The knowledge file adds that power saving clocks cores down at low load. Evidence: [`vsphere/technology/cpu/metrics/host/usage`](../../ai-knowledge/vsphere/technology/cpu/metrics/host/usage.md), sections Formula and Misconceptions.
- Finding (judgement, high): so that bullet alone is no reason for High Performance. It is a second way to read step 1.2 when esxtop was not running.
- Proposed change: move the first bullet to step 1.2 as a reading. Do steps 3.1 and 3.2 only when step 1.2 found a low speed. Action: Balanced, and OS controlled in the BIOS. High Performance only for a latency-sensitive workload.
- Action check: the policy changes on a running host, with no restart. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1832. It needs more power.

### 3.2 BIOS power profile and C-state settings
- Verdict: change.
- Cause chain: the firmware holds the clock down, and ESXi cannot change it.
- Counter: %A/MPERF, and the Technology line in Power Management of the host.
- Flat counter: 100 or more on busy processors clears the step.
- Wait or cause: a cause of low speed.
- Finding (search summary, medium): a power cap is missing. After a lost power supply, the management controller can force the lowest clock. Evidence: [434870](https://knowledge.broadcom.com/external/article/434870) and [431738](https://knowledge.broadcom.com/external/article/431738). No setting in ESXi shows it.
- Finding (sourced, high): when neither ACPI P-states nor ACPI CPPC is on the Technology line, the BIOS controls the clock. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 32. This is a quicker check than the BIOS screen.
- Proposed change: read the Technology line first, then the event log and the power cap in the management controller, then the BIOS profile.
- Action check: a BIOS change needs maintenance mode and a restart (judgement, high). A failed power supply is a hardware repair.

### 3.3 Hyper-Threading
- Verdict: change.
- Cause chain: off: the host has half the threads, so vCPUs wait earlier. On: two busy threads share a core, and each runs slower.
- Counter: off: Ready. On: CPU Latency, percent.
- Flat counter: on, with Core Utilization below its limit: most vCPUs have a core for themselves.
- Wait or cause: off is a cause of a wait. On is a loss of speed.
- Finding (judgement, high): the step has no outcome for Hyper-Threading off, which is the case that explains Ready.
- Finding (sourced, high): the vendor recommends it on. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 28.
- Proposed change: if it is off and the processor supports it, it is a cause of Ready. If it is on, it explains CPU Latency and no Ready.
- Action check: turn it on in the BIOS and in `VMkernel.Boot.hyperthreading`, then restart the host. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1830. Ask the security team first if it was turned off for a side-channel risk.

### 3.4 Side-Channel-Aware Scheduler
- Verdict: change. The condition is the wrong way round.
- Cause chain: version 1 uses one thread of each core. Version 2 never runs two VMs on one core at the same time. In both, threads stay empty while vCPUs wait.
- Counter: Ready, beside Core Utilization near its limit and Thread Utilization near half.
- Flat counter: the option at FALSE clears the step.
- Wait or cause: a cause of a wait.
- Finding (sourced, high): the step blames the scheduler when "the host has idle cores while two threads share one core". The scheduler does the opposite: it keeps threads from sharing. Evidence: [`vsphere/technology/cpu/configuration/side-channel-scheduling`](../../ai-knowledge/vsphere/technology/cpu/configuration/side-channel-scheduling.md), section Side-Channel-Aware Scheduler versions.
- Finding (search summary, medium): with version 1 the host shows one logical processor for each core. Evidence: [317621](https://knowledge.broadcom.com/external/article/317621). A VM with more vCPUs than cores may then not power on. Evidence: [389921](https://knowledge.broadcom.com/external/article/389921), and the planning part of [317621](https://knowledge.broadcom.com/external/article/317621).
- Proposed change: if it is on, VMs wait, cores are nearly all in use and Thread Utilization stays near half, the scheduler is a cause.
- Action check: version 2 costs less than version 1 in nearly all cases. Each change needs a restart and is a decision of the security team. Newer processors have the fix in hardware.

## Phase 4: Children configuration

### 4.1 VM Latency Sensitivity
- Verdict: change.
- Cause chain: each vCPU of the VM owns a core. The other VMs and the VMkernel share the rest.
- Counter: the vCPU count of the VMs with High, against the cores of the host.
- Flat counter: no VM with High clears the step.
- Wait or cause: a cause, for the other VMs.
- Finding (sourced, high): a VM with High can reduce the performance of the other VMs of the host. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 52.
- Finding (judgement, high): the step concludes "a cause of imbalance". The effect on the other VMs is a wait, so name Ready.
- Finding (judgement, medium): the step opens only when utilization is not high. The pinned vCPUs read Run at 100%, so the host can look busy with little work done. Do the step in both cases.
- Finding (sourced, high): High with Hyperthreading takes one thread for each vCPU, which is half as many cores. Evidence: [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 52.
- Proposed change: subtract the cores of these VMs from the host. Read the load of the other VMs against the cores that are left.
- Hand-off: right.
- Action check: set the VM to Normal if its owner agrees, or move it. The change of the setting needs a power cycle (judgement, medium).

### 4.2 VM NUMA settings
- Verdict: change.
- Cause chain: a node affinity ties a VM to a node. When the node is full, the VM waits beside idle cores.
- Counter: Ready of the VM, beside the load of its node.
- Flat counter: no setting clears the step.
- Wait or cause: a cause.
- Finding (sourced, high): the step says that both settings pin a VM to its node. `numa.vcpu.maxPerMachineNode` does the opposite. It caps the vCPUs on one node, so it spreads the VM. Evidence: [`vsphere/technology/cpu/configuration/numa-settings`](../../ai-knowledge/vsphere/technology/cpu/configuration/numa-settings.md), section Controls; [Performance Best Practices for vSphere 9.1](https://www.vmware.com/docs/vsphere-esxi-vcenter-server-9-1-performance-best-practices), p. 30.
- Finding (sourced, high): CPU affinity is missing. It ties a VM in the same way and takes it out of NUMA management. The vendor gives the example of ten pinned VMs on one node and two on another. Evidence: [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1941.
- Proposed change: read `numa.nodeAffinity` and Scheduling Affinity for a full node. Read `numa.vcpu.maxPerMachineNode` as a cause of remote memory, which is a loss of speed.
- Action check: remove the setting. It is a VM setting and applies at the next power cycle (judgement, medium).

### 4.3 Large VMs
- Verdict: keep.
- Cause chain: a wide VM needs many threads at about the same time.
- Counter: Co-stop, percent.
- Flat counter: Ready and Co-stop green on the large VMs clears the step.
- Wait or cause: a cause, first of the VM's own wait.
- Finding (judgement, medium): the size limit, one L3 domain, and the hand-off to the size check are right.

## Metadata
- Add the files that steps link and `internal_derive` lacks: `run-vs-used`, `host/usage` and `esxtop/cpu`.
- The review note on the order of 3.4, 4.1 and 4.2 can be closed with this review.

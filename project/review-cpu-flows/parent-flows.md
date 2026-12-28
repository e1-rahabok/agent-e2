# Review of the CPU steps of parent flows

Fields, shared tables and vendor documents: [README.md](README.md). Only the CPU steps are in scope.

## Summary
- Changed: VM step 3.1; ESXi step 2.2; cluster steps 2.2 and 3.3; resource pool steps 2.1, 3.2, 3.4 and 3.5; Windows and Linux steps 2.1, and a log step for both.
- Kept: VM steps 3.7 and 3.8; ESXi steps 3.1, 3.2 and 4.2; cluster steps 3.1, 3.2 and 3.4 to 3.6; resource pool steps 3.1 and 3.6 to 3.8; Windows step 2.1.1; Linux steps 2.1.1, 2.6 and 3.1.
- The return points of the four CPU flows match the parent steps.

## VM is slow
Flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md).

### 3.1 CPU slow
- Verdict: change.
- Finding (judgement, high): the text lists Ready, Co-stop, Overlap, Other Wait, Run and Usage as one group. The loss of speed is not named, and the reader expects only waits.
- Proposed change: "It reads the waits of the vCPUs, their speed and remote memory, and finds the cause."
- Hand-off: right, and it runs in every case.

### 3.7 Fault Tolerance and 3.8 Virtualization-based security
- Verdict: keep.
- 3.7: the sign, a slow Primary VM on a host with idle CPU time, fits the mechanism. The Primary VM waits for the Secondary VM.
- 3.8: the cost is extra run time inside the VM, and the step proves it by a test.

## ESXi host is slow
Flow: [`vsphere/object-types/esxi/esxi-slow`](../../ai-knowledge/vsphere/object-types/esxi/esxi-slow.md).

### 2.2 CPU slow
- Verdict: change.
- Finding (judgement, medium): the text names Core Utilization only. The CPU flow decides on Thread Utilization and Core Utilization.
- Proposed change: name both, and add the load of each NUMA node. The action, Balanced with an OS controlled BIOS, is right and stays.

### 3.1, 3.2 and 4.2
- Verdict: keep. 3.1 hands over to the pool, which finds a limit. 3.2 compares the power policy and the BIOS profile with the peers. 4.2 finds a clock source that the VMkernel gave up.

## Cluster is slow
Flow: [`vsphere/object-types/cluster/cluster-slow`](../../ai-knowledge/vsphere/object-types/cluster/cluster-slow.md).

### 2.2 CPU slow
- Verdict: change the line on vSAN.
- Finding (judgement, medium): "only the ESXi advanced settings can change it" overstates. The vSAN worlds wait because the threads of the host are in use, so less load on the host helps too.
- Proposed change: say that it shows as storage latency, and that the first action is less load on the busy host.

### 3.2 ESXi power policy
- Verdict: keep. It has the right action, Balanced with an OS controlled BIOS. The host CPU flow takes it over: step 3.1 of [esxi-cpu-slow.md](esxi-cpu-slow.md).

### 3.3 BIOS power profile and C-state settings
- Verdict: change.
- Finding (search summary, medium): "no vendor article confirms this yet" is out of date. Articles [434870](https://knowledge.broadcom.com/external/article/434870) and [431738](https://knowledge.broadcom.com/external/article/431738) describe a forced low clock after a lost power supply. The second one ties the low clock to the power supply, and the first one lists the supply as a thing to check.
- Proposed change: remove that sentence and add both articles. Close the review note after someone with a sign-in has read it.

### 3.1, 3.4, 3.5 and 3.6
- Verdict: keep. 3.1 sends green rows with slow VMs to the host speed, which is right. 3.4 names VMs beside a pool, which the knowledge base calls a design error. The waiting recommendations of DRS go into step 2.3 of the cluster CPU flow.

## Resource pool is slow
Flow: [`vsphere/object-types/resource-pool/resource-pool-slow`](../../ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md).

### 2.1 CPU slow
- Verdict: change. Name Max Limited as the reading that finds a limit.

### 3.2 CPU limit
- Verdict: change.
- Finding (judgement, high): the condition is right. The direct counter is missing.
- Proposed change: add Max Limited above 0 on the waiting VMs, and link step 2.1 of the CPU flow.

### 3.4 Shares and 3.5 Reservations
- Verdict: change the CPU part.
- Finding (judgement, high): 3.4 compares and gives no conclusion. 3.5 does not say that an idle CPU reservation is lent to others.
- Proposed change: link steps 2.2 and 2.3 of the CPU flow for CPU. The memory review links its own flow for memory.

### 3.6 Expandable reservation
- Verdict: keep. R-E2-059 in [flow-structure.md](../requirements/flow-structure.md) asks for this step, and the memory review keeps it with two added facts.
- The reading holds for CPU too. The type is read during admission control (sourced, high): [vSphere 9.1 documentation](https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1.html), p. 1889. So it slows no running VM (judgement, high).

### 3.1, 3.7 and 3.8
- Verdict: keep. 3.7 looks for pools and VMs at one level, which the linked design file explains. 3.8 has the right action.

## Windows is slow and Linux is slow
Flows: [`guest-os/system/troubleshooting/ms-windows-slow`](../../ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md) and [`guest-os/system/troubleshooting/linux-os-slow`](../../ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md).

### Windows 2.1 CPU queue
- Verdict: change.
- Finding (sourced, high): "read Processor Queue Length for each processor" cannot be done. Windows shows one total, and the reader divides it by the processor count. Evidence: [Microsoft Learn](https://learn.microsoft.com/en-us/biztalk/technical-guides/system-level-bottlenecks).
- Proposed change: "Read Processor Queue Length and divide it by the vCPU count."

### Linux 2.1 CPU queue
- Verdict: change.
- Finding (judgement, medium): the pressure value is read and has no conclusion.
- Proposed change: compare `avg10` of the `some` line with a normal period. Clearly higher → step 2.1.1, also when the run queue is not above the vCPU count.

### New step in both: logs and known issues
- Verdict: add. It takes over steps 5 and 6 of [guest-os-cpu-queue-high.md](guest-os-cpu-queue-high.md), one time for all technologies.

### Windows 2.1.1, and Linux 2.1.1, 2.6 and 3.1
- Verdict: keep. Linux 2.6 reads the time of each vCPU and does not use the average, which is the right way to find one full vCPU.

## VM folder is slow
- See [vm-folder-slow.md](vm-folder-slow.md).

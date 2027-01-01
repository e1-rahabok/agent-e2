# ESXi CPU slow

## Symptom
- Several VMs of one host wait for CPU: the Worst or 90th Percentile VM CPU Ready or Co-Stop rows of ESXi Performance (%) are yellow or worse, several VMs have CPU Overlap or Other Wait above its row, or the ESXi CPU contention alert fired.
- Started from step 1.1, step 2.1 or step 3.2 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), from step 2.1 of [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md), or from step 2 of [`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md).
- ESXi has no CPU contention of its own: it is a provider, and its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md), section ESXi and cluster performing). The host is not performing when its VMs face CPU contention. The flow reads that first, then looks for why: the counters and settings of the host first, then the cluster.

- Past slow period: vCenter level 1 keeps only Ready; read VCF Operations.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 VM CPU waits: Ready, Co-Stop, Overlap, Other Wait"]
    S12["1.2 Host speed"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Load["3. Load"]
    S31["3.1 Thread and Core Utilization, and against the peers"]
  end
  subgraph Self["4. Self configuration"]
    S41["4.1 ESXi power policy"]
    S42["4.2 BIOS power profile and C-states"]
    S43["4.3 Hyper-Threading"]
    S44["4.4 Side-Channel-Aware Scheduler"]
  end
  subgraph Children["5. Children configuration"]
    S51["5.1 VM Latency Sensitivity"]
    S52["5.2 VM NUMA settings"]
    S53["5.3 Large VMs"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S31 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44 ~~~ S51 ~~~ S52 ~~~ S53
  S11 -->|one VM or a few wait| TV(["Next object: VM CPU slow"])
  S11 -->|many VMs wait| Alone
  S12 -->|clearly below the base clock while busy| Alone
  S21 -->|other hosts affected too| TC(["Next object: Cluster CPU slow"])
  S21 -->|own cause: a wait, or Overlap or Other Wait| Load
  S21 -->|own cause: a low speed| Self
  S31 -->|high| S311["3.1.1 Hypervisor CPU: vSAN, NSX, kernel"]
  S31 -->|busier than its peers, or every host busy| TC
  S31 -->|not high: how the threads spread| S312["3.1.2 Imbalance and hot core"]
  S31 -->|not high: settings of the host| Self
  S31 -->|not high: settings and size of its VMs| Children
  S51 -->|the VM that waits has High| TV
  S53 -->|Ready or Co-stop not green| TV
  S11 -->|the waiting VMs share a pool or a limit| TP(["Next object: Resource pool CPU slow"])
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  class TV,TC,TP detail
```

## Checks

Do not reopen the flow that opened this one; return to it with the result. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

Steps such as 4.1 and 4.2 are independent: do them together. Steps 3.1.1 and 3.1.2 follow 3.1 only.

First ask whether this host is alone: phase 2. High utilization is load: phase 3 and the flow of the cluster. Utilization not high and VMs still slow is configuration, of two independent kinds: the settings of this host (phase 4) and the settings and size of its VMs (phase 5).

### 1. Problem

1.1 VM CPU waits (HostSystem, VirtualMachine).
   - Read the worst VM and the 90th percentile: the rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of HostSystem in `catalog/thresholds-performance` (kb [`vsphere/object-types/esxi/esxi-performance`](../../../object-types/esxi/esxi-performance.md)). The adapter publishes them as `vCommunity|ESXi Performance|<name>`.
   - Read VM CPU Overlap and Other Wait of the VMs too (rows `VirtualMachine/CPU Overlap` and `flow-vm-cpu-other-wait`). Leave out an idle VM on an affected build (step 4.1.1 of VM CPU slow).
   - Do not read the contention counters of the host. See [`vsphere/technology/cpu/metrics/comparisons/host-contention-metrics`](../metrics/comparisons/host-contention-metrics.md).
   - If all four rows are green, no VM has Overlap or Other Wait above its row, and Host speed is not clearly below the base clock, the host is not the cause. Return to the parent flow, as the last line of this flow says.
   - If a worst VM row is not green and the 90th percentile rows are green, or only one VM has Overlap or Other Wait above its row, one VM or a few VMs wait. The search starts at that VM, although a full NUMA node can also hold it back. A low Host speed still counts, and this flow goes on only for it. Open the flow of that VM: → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If a 90th percentile row is not green, or several VMs have Overlap or Other Wait above its row, many VMs wait. → phase 2.
   - If the waiting VMs share a resource pool, or their Max Limited is above 0, first open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md).

1.2 Host speed (HostSystem).
   - Read the host speed in the slow period: %A/MPERF in esxtop, the current clock as a percent of the base clock, on the processors that are busy. An idle processor clocks down by design. See [`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md) and [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md), which also shows it as the gap between VM CPU Used and VM CPU Run.
   - If esxtop did not run, ESXi CPU Usage (%) below ESXi CPU Core Utilization (%) shows a clock that dropped. Power saving at low load does this too. See [`vsphere/technology/cpu/metrics/host/usage`](../metrics/host/usage.md).
   - If the host speed is clearly below 100 while the processor is busy, every VM on the host runs slower with no contention. The score of the host does not measure this. → phase 2.
   - If the host speed is 100 or more on the busy processors, the clock is not the cause.

### 2. Am I alone?
Do this phase only when VM CPU waits shows that many VMs wait, or Host speed finds a low speed, or when step 3.2 of VM CPU slow opened this flow for a busy host (then read the waits of that VM on the other hosts).

2.1 Am I alone? (HostSystem).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../../sp5-framework/performance/am-i-alone.md).
   - Read on the other hosts of the cluster each counter that is not green here (Worst and 90th Percentile VM CPU Ready and VM CPU Co-Stop, VM CPU Overlap, VM CPU Other Wait, ESXi host speed). A host shows VM CPU Overlap or VM CPU Other Wait when several of its VMs are above the row.
   - VM CPU Ready, VM CPU Co-Stop or ESXi host speed, with a weak group, a group, most hosts or an outlier: → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md).
   - A group with a setting in common (power policy, BIOS profile, Hyper-Threading, ESXi build, driver version) and no sub-parent: read it on the affected hosts too.
   - Own cause (also after a weak group or an outlier): a wait → phase 3; a low speed → phase 4, power policy and BIOS only.
   - VM CPU Overlap and VM CPU Other Wait, alone or not: the cluster has no known part in them, so no cluster flow, → phase 3. Compare the hosts with and without it: ESXi build and driver versions for VM CPU Other Wait (affected builds: step 4.1.1 of VM CPU slow), IO load for VM CPU Overlap (step 3.1.1).

### 3. Load
Do this phase only when Am I alone? finds that the cause of a wait is on this host, or the wait is Overlap or Other Wait.

3.1 Thread and Core Utilization (HostSystem).
   - Read ESXi CPU Thread Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md)) and ESXi CPU Core Utilization ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)), for the host and for each NUMA node. Use the table of step 3.2 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md). Busy is the row flow-host-cpu-busy.
   - Do not read the Usage in %: above 100% on a busy host with no waiting VM it is Turbo, not overload. See [`vsphere/technology/cpu/metrics/host/usage`](../metrics/host/usage.md).
   - If the host is busy, utilization is high: few threads are free. → step 3.1.1. Advise the VMware admin to move VMs to a host with free threads; a vMotion lasts only if DRS agrees. When every host is busy, the advice is to add capacity or to reduce oversized VMs. Read Hyper-Threading too, step 4.3.
   - If the host is busier than its peers (placement), or if every host is busy (capacity), open the flow → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md) for DRS, balance and capacity. Compare the host with the other hosts of its cluster in Cluster Inter-Host Imbalance. See [`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md).
   - If the host is not busy and the VMs still wait, the host has free threads, and the cause is configuration. → step 3.1.2, → phase 4 and → phase 5.
   - If Core Utilization is above 80% and the host is not busy, every core runs a thread, so a second vCPU shares a core and runs slower. Do not read Thread Utilization below half as half of the speed being free.

3.1.1 Hypervisor CPU (HostSystem).
   - Do this step only when Thread and Core Utilization is high, or when a VM of the host has VM CPU Overlap that is not green: a burst of packets on a moderate host also raises it.
   - Read the Usage of the resource groups system, vim and iofilters. Compare it with the group user. See [`vsphere/architecture/overhead`](../../../architecture/overhead.md), section CPU metrics.
   - Read the packets and the IOPS of the VMs: both raise the CPU use of the kernel. If the host uses NSX Enhanced Data Path, it polls the NIC and takes whole cores.
   - If the share of the hypervisor is high, advise the VMware admin to move the VMs with the most packets or IOPS now, and to size the host with the static values for its stack later.
   - No source gives a limit for the share, so compare it with the other hosts of the cluster. If it is not higher and no core is full (Peak Core Usage), the hypervisor is not the cause. The share of the whole host hides one full core.

3.1.2 Imbalance and hot core (HostSystem).
   - Do this step only when Thread and Core Utilization is not high.
   - Read ESXi CPU Core Utilization of the processors of each NUMA node in the slow period. A 5-minute average hides cores that take turns: use esxtop.
   - Read ESXi CPU Imbalance, the count of running threads divided by the count of running cores. See [`vsphere/technology/cpu/metrics/host/imbalance`](../metrics/host/imbalance.md). The row Worst ESXi CPU Imbalance in `catalog/thresholds-risk` uses the same ratio for the hosts of a cluster. The adapter publishes it as `vCommunity|Cluster Risk|Worst ESXi CPU Imbalance`.
   - Read Peak Core Usage, the busiest core. If it stays high while the host average is low, one or more cores are hot, and the average hides them. See [`vsphere/technology/cpu/metrics/host/peak-core-usage`](../metrics/host/peak-core-usage.md).
   - If ESXi CPU Core Utilization is below two times ESXi CPU Thread Utilization and Core Utilization is below 100%, some cores run two threads while other cores are idle. The cause can be the workload, NUMA placement or a setting ([`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md), section Imbalance signal).
   - If one NUMA node is full and another has idle cores, find the VMs of the full node (NHN in esxtop) and read VM Latency Sensitivity, VM NUMA settings and Large VMs for them. The scheduler can place VMs that talk to each other on one node. On ESXi 7.x and 8.x, also read `Numa.LocalityWeightActionAffinity` ([`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md)). If it holds such VMs on a full node, advise the VMware admin to set it to 0. This takes effect after a vMotion or a power cycle of the VMs, and costs cache locality.
   - If every node has idle cores, a full node is not the cause.

### 4. Self configuration
Do this phase only when Am I alone? finds that the cause of a low speed is on this host, or Thread and Core Utilization is not high. Hyper-Threading is the exception: read it in every case, on a busy host too. With it off, Thread Utilization equals Core Utilization, so the host reads busy. Do ESXi power policy and BIOS power profile only for a low speed: a low clock raises no Ready by itself. Do Side-Channel-Aware Scheduler only when Thread and Core Utilization is not high.

4.1 ESXi power policy (HostSystem).
   - Read the power policy of the host. See [`vsphere/technology/cpu/configuration/host-power-management`](../configuration/host-power-management.md). The policy asks for a lower frequency, and the power controller of the processor sets it.
   - If Host speed is 100 or more on the busy processors, the policy is not the cause, whatever it says.
   - If the speed is low and the policy is Low Power, or a Custom policy that lowers the frequency, advise the VMware admin to set Balanced, and OS Controlled Mode in the BIOS. The policy changes with no restart, and it uses more power.
   - Recommend High Performance only for a latency-sensitive workload.
   - Do not use CPU Contention to clear the clock: it leaves out the effect of the frequency. CPU Latency counts it.

4.2 BIOS power profile and C-state settings (HostSystem).
   - First read the Technology line in Power Management of the host. With neither ACPI P-states nor ACPI CPPC on it, the BIOS controls the clock.
   - Then read the event log and the power cap of the server's management controller: after a lost power supply it can force the lowest clock. No setting in ESXi shows it.
   - Read the power profile and the C-state settings in the BIOS. See [`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md) and [`vsphere/technology/cpu/concepts/power-states`](../concepts/power-states.md).
   - If the profile lowers the frequency or puts cores to sleep, it is a cause, whatever the ESXi power policy says. Advise the VMware admin to change the profile, which needs maintenance mode and a restart. For a failed power supply, the advice is a hardware repair.
   - If ESXi controls the clock, no power cap is active and the profile lowers nothing, the BIOS is not the cause.

4.3 Hyper-Threading (HostSystem).
   - If Hyper-Threading is off and the processor supports it, the host has half the threads: it is a cause of Ready. Advise the VMware admin to turn it on in the BIOS and in `VMkernel.Boot.hyperthreading`, and then to restart the host. The admin asks the security team first if it was turned off for a side-channel risk.
   - If it is on, two busy threads of one core each run slower than one thread alone. ESXi counts a gain of 1.25 for the core. It does not count 2. See [`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md). This explains CPU Latency and no Ready.

4.4 Side-Channel-Aware Scheduler (HostSystem).
   - Read whether the Side-Channel-Aware Scheduler is on. It limits which threads can share a core. See [`vsphere/technology/cpu/configuration/side-channel-scheduling`](../configuration/side-channel-scheduling.md).
   - If it is on, VMs wait, cores are nearly all in use and Thread Utilization stays near half, the scheduler is a cause. Advise the VMware admin to ask the security team for version 2, which costs less than version 1 in nearly all cases. A change needs a restart. Do not recommend a change without that team.
   - If it is off, it is not the cause.

### 5. Children configuration
Do this phase only when Thread and Core Utilization is not high. Do VM Latency Sensitivity also when it is high.

5.1 VM Latency Sensitivity (VirtualMachine).
   - Find the VMs of the host with Latency Sensitivity High. The adapter publishes the setting as `vCommunity|Configuration|Latency Sensitivity Level`. See [`vsphere/technology/cpu/configuration/latency-sensitivity`](../configuration/latency-sensitivity.md).
   - If a VM has High, it owns one core for each vCPU (High with Hyperthreading takes one thread for each vCPU). Subtract those cores from the host and read the load of the other VMs against the cores that are left: they wait with Ready. If they wait for that reason, advise the VMware admin to set the VM to Normal when its owner agrees. This needs a power cycle.
   - If the VM that waits has High, and its VM CPU Contention is above its row, open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If no VM of the host has High, this setting is not the cause.

5.2 VM NUMA settings (VirtualMachine).
   - For a full node, read `numa.nodeAffinity` and Scheduling Affinity of its VMs. See [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md) and [`vsphere/technology/cpu/configuration/cpu-affinity`](../configuration/cpu-affinity.md). Such a VM can only run in its node or on its list, and waits beside idle cores. This is a cause of imbalance.
   - `numa.vcpu.maxPerMachineNode` caps the vCPUs on a node, so it spreads the VM. It is a cause of remote memory, a loss of speed.
   - If a setting is the cause, advise the VMware admin to remove it. This applies at the next power cycle.
   - If no VM of the full node has one of these settings, they are not the cause.

5.3 Large VMs (VirtualMachine).
   - Find the VMs of the host whose vCPU count is above the physical threads of one L3 domain of the host: an AMD EPYC CCD (or CCX) or an Intel Xeon compute tile. A VM is counted in vCPUs, and the host in physical threads.
   - If the host has one, check its VM CPU Co-Stop against the rows in `catalog/thresholds-performance`. See [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md) and [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md).
   - If a large VM has Ready or Co-stop that is not green, open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md) and do its size check.
   - If Ready and Co-stop of the large VMs are green, their size is only a risk.

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at What the affected VMs share, and the children, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Metadata
```yaml
id: vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- cpu
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- HostSystem
internal_derive:
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
- vsphere/technology/cpu/metrics/host/utilization
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/cpu/metrics/host/imbalance
- vsphere/technology/cpu/metrics/host/peak-core-usage
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/technology/cpu/configuration/latency-sensitivity
- vsphere/technology/cpu/configuration/numa-settings
- vsphere/technology/cpu/configuration/side-channel-scheduling
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/technology/cpu/concepts/power-states
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/architecture/overhead
- vsphere/architecture/provider-consumer
- vsphere/object-types/esxi/esxi-slow
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
- vsphere/technology/cpu/metrics/virtual-motherboard/co-stop
- sp5-framework/capacity/vm-size
- vsphere/object-types/esxi/esxi-performance
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
- vsphere/technology/cpu/metrics/host/usage
- vsphere/tools/esxtop/cpu
- vsphere/technology/cpu/configuration/cpu-affinity
- vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
- vsphere/technology/cpu/metrics/virtual-motherboard/overlap
- vsphere/technology/cpu/metrics/virtual-motherboard/other-wait
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
- 'To check: step 5.3 reads the VMs of the host against the monster VM row; the adapter publishes the monster ratio for a cluster only, so a host-level read is manual.'
status: draft
```

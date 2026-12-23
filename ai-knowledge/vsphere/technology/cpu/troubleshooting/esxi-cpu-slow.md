# ESXi CPU slow

## Symptom
- Several VMs of one host wait for CPU: the Worst or 90th Percentile VM CPU Ready or Co-Stop rows of ESXi Performance (%) are yellow or worse, or the ESXi CPU contention alert fired.
- Started from step 3 or step 1 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), or from step 2 of [`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md).
- ESXi has no CPU contention of its own: it is a provider, and its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md)). The drill down goes below the host: its counters and settings first, then the cluster.

## Flow
```mermaid
flowchart TD
  S1[1. Worst and 90th percentile VM Ready and Co-Stop, host speed] -->|many VMs wait| S2[2. Thread and Core Utilization, and against the peers]
  S1 -->|one VM only| TV[VM CPU slow]
  S1 -->|all green, back to the parent| TH[Back to ESXi host is slow]
  S2 -->|utilization high| S3[3. Hypervisor CPU: vSAN, NSX, kernel]
  S2 -->|utilization high| TC[Cluster CPU slow]
  S2 -->|utilization not high| S4[4. Imbalance and hot core]
  S4 --> S5
  S4 --> S6
  S4 --> S7
  S4 --> S8
  S4 --> S9
  S4 --> S10
  S4 --> S11
  subgraph Self[Self configuration]
    S5[5. ESXi power policy]
    S6[6. BIOS power profile and C-states]
    S7[7. Hyper-Threading]
    S8[8. Side-Channel-Aware Scheduler]
  end
  subgraph Children[Children configuration]
    S9[9. VM Latency Sensitivity]
    S10[10. VM NUMA settings]
    S11[11. Large VMs]
  end
  S9 --> TV
  S11 --> TV
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click TH "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
```

## Checks, in order
Steps 1 and 2 run in order. If utilization is high, the cause is load: do step 3 and open the flow of the cluster. If utilization is not high and VMs are still slow, the cause is configuration, of two kinds. Self configuration is the settings of this host: steps 5 to 8. Children configuration is the settings and the size of the VMs on this host: steps 9 to 11. Steps 5 to 11 are independent: do them in any order. The flow does not repeat the checks that ESXi host is slow does once for every technology (alerts, what the VMs share, the host against its peers, events and tasks, log, known bugs).

1. Worst and 90th percentile VM CPU Ready and Co-Stop, and host speed (HostSystem, VirtualMachine).
   - Read the rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of HostSystem in `catalog/thresholds-performance` (kb [`vsphere/object-types/esxi/esxi-performance`](../../../object-types/esxi/esxi-performance.md)). The adapter publishes them as `vCommunity|ESXi Performance|<name>`.
   - Reason: the contention counters of the host are an average of its VMs, and they hide the VM that waits. See [`vsphere/technology/cpu/metrics/comparisons/host-contention-metrics`](../metrics/comparisons/host-contention-metrics.md).
   - Read the host speed: the actual frequency of each physical CPU, against the base and the maximum frequency of the CPU. It shows as the gap between VM CPU Used and VM CPU Run, and as %A/MPERF in esxtop. See [`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md) and [`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](run-vs-used-gap.md).
   - If the host speed is far below the base frequency, every VM on the host runs slower with no contention. The score of the host does not measure this. Read steps 5 to 7.
   - If all four rows are green, the host is not the cause. Return to the flow → [`vsphere/object-types/esxi/esxi-slow`](../../../object-types/esxi/esxi-slow.md).
   - If a worst VM row is not green and the 90th percentile rows are green, one VM or a few VMs wait. The host is not the cause. Open the flow of that VM: → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If a 90th percentile row is not green, many VMs wait. → step 2.
2. Thread and Core Utilization, and against the peers (HostSystem).
   - Read ESXi CPU Thread Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md)) and ESXi CPU Core Utilization ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)).
   - Compare them with the host CPU symptom rows in `catalog/thresholds-alerts`, and with the rows host-cpu-cores-free and host-cpu-thread-utilization-target in `catalog/thresholds-capacity`.
   - Do not read the Usage in %. Reason: it includes Turbo, which is speed. It does not show capacity.
   - If the host is busy by the symptom rows, utilization is high. The host is out of CPU. → step 3.
   - If the host is busier than its peers, or if every host is busy, open the flow → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md) for DRS, balance and capacity. Compare the host with the other hosts of its cluster in Cluster Inter-Host Imbalance. See [`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md).
   - If cores are free by the row host-cpu-cores-free, utilization is not high, and the VMs still wait. The host has the capacity, and the cause is configuration. → step 4.
3. Hypervisor CPU (HostSystem).
   - Read the Usage of the resource groups system, vim and iofilters. Compare it with the group user. See [`vsphere/architecture/overhead`](../../../architecture/overhead.md), section CPU metrics.
   - Reason: the VMs cannot use the CPU that the kernel, vSAN and NSX take.
   - Network packets and storage IOPS raise the CPU use of the kernel. NSX Enhanced Data Path polls the NIC and takes whole cores.
   - If the share of the hypervisor is high, size the host with the static values for its stack, or move VMs.
4. Imbalance and hot core (HostSystem).
   - Read ESXi CPU Imbalance, the count of running threads divided by the count of running cores. See [`vsphere/technology/cpu/metrics/host/imbalance`](../metrics/host/imbalance.md). The row Worst ESXi CPU Imbalance in `catalog/thresholds-risk` uses the same ratio for the hosts of a cluster. The adapter publishes it as `vCommunity|Cluster Risk|Worst ESXi CPU Imbalance`.
   - Read Peak Core Usage, the busiest core. Reason: the average hides this core. See [`vsphere/technology/cpu/metrics/host/peak-core-usage`](../metrics/host/peak-core-usage.md).
   - If ESXi CPU Core Utilization is below two times ESXi CPU Thread Utilization, some cores run two threads while other cores are idle.
   - The scheduler puts vCPUs on separate cores before it puts two threads on one core. If a host with idle cores has two threads on one core, the cause is in the settings of the host or of its VMs.
   - Do the checks of self configuration: → step 5, → step 6, → step 7, → step 8.
   - Do the checks of children configuration: → step 9, → step 10, → step 11.
5. ESXi power policy (HostSystem).
   - If ESXi CPU Usage is below ESXi CPU Core Utilization, the kernel lowered the frequency of the cores.
   - Read the power policy of the host. See [`vsphere/technology/cpu/configuration/host-power-management`](../configuration/host-power-management.md). The policy High Performance prevents frequency scaling.
   - If the policy is Low Power, or a Custom policy that lowers the frequency, look at the host speed from step 1. A host speed below the base frequency shows that the policy held the host back.
   - If the policy is Balanced, it is a cause only for a latency-sensitive workload that needs High Performance. Reason: Balanced is the default, and it usually costs little or no performance.
   - CPU Latency counts the effect of the frequency. CPU Contention leaves it out.
6. BIOS power profile and C-state settings (HostSystem).
   - Read the power profile and the C-state settings in the BIOS. See [`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md) and [`vsphere/technology/cpu/concepts/power-states`](../concepts/power-states.md).
   - Reason: the BIOS settings can override the policy of step 5. A profile that lowers the frequency or puts cores to sleep adds latency.
7. Hyper-Threading (HostSystem).
   - Read whether Hyper-Threading is on.
   - If it is on, two busy threads of one core each run slower than one thread alone. ESXi counts a gain of 1.25 for the core. It does not count 2. See [`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md).
   - CPU Latency counts this effect. CPU Contention leaves it out.
8. Side-Channel-Aware Scheduler (HostSystem).
   - Read whether the Side-Channel-Aware Scheduler is on. It limits which threads can share a core. See [`vsphere/technology/cpu/configuration/side-channel-scheduling`](../configuration/side-channel-scheduling.md).
   - If it is on and the host has idle cores while two threads share one core, the scheduler is a cause.
9. VM Latency Sensitivity (VirtualMachine).
   - Find the VMs of the host with Latency Sensitivity High. The adapter publishes the setting as `vCommunity|Configuration|Latency Sensitivity Level`. See [`vsphere/technology/cpu/configuration/latency-sensitivity`](../configuration/latency-sensitivity.md).
   - If a VM has High, it takes whole cores, and the other VMs of the host get fewer. This is a cause of imbalance.
   - If the VM that waits has High, and its VM CPU Contention is above its row, open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
10. VM NUMA settings (VirtualMachine).
   - Find the VMs of the host with NUMA settings that pin vCPUs to a node: `numa.nodeAffinity` and `numa.vcpu.maxPerMachineNode`. See [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md).
   - If a VM has them, it can only run in its node, and the other cores of the host stay idle for it. This is a cause of imbalance.
11. Large VMs (VirtualMachine).
   - Find the VMs of the host whose vCPU count is above the row monster-vm-cpu in `catalog/thresholds-capacity`. Count the cores. Do not count the threads.
   - If the host has one, check its VM CPU Co-Stop against the rows in `catalog/thresholds-performance`. Reason: VM CPU Co-stop rises with the vCPU count, because a vCPU waits for its siblings. See [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md) and [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md).
   - If a large VM has Ready or Co-stop that is not green, open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md) and do its size check.

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at Active alerts, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- The VMs first: the host has no wait of its own, so its VMs score it. A single VM that waits ends the flow here.
- Utilization second: it separates a host out of CPU from a host with free cores, and it places the host against its peers.
- A busy host is a matter of load: the hypervisor CPU and the cluster. A host that is not busy while VMs wait is a matter of configuration, of two kinds: the settings of the host, and the settings and size of its VMs. Imbalance shows that the configuration is the cause.
- The two kinds are independent, so they run in parallel.
- Alerts, events, log and known bugs are not repeated here: ESXi host is slow checks them once.
- The cluster is the lower layer, and a drill down goes down.

## Interpretation
- Many VMs wait, Thread Utilization low, Core Utilization at its limit: every core runs a thread, so a second vCPU shares a core. Thread Utilization below half does not mean half of the speed is free.
- Many VMs wait, free cores, Usage below Core Utilization: frequency scaling. Set the power policy to High Performance for frequency-sensitive applications.
- Host busy, other hosts idle: placement. The cluster flow finds the DRS cause.
- Usage above 100% on a busy host with no waiting VM: Turbo, not overload.

## Misconceptions
- "Host CPU Ready is low, so no VM waits" → host contention averages its VMs. Read the worst VM and the 90th percentile.
- "Thread Utilization 50%, so half the host is free" → in space yes. In speed every core may already run a thread.
- "Core Utilization is the capacity of the host" → it counts a core as full when one thread runs. For capacity read Thread Utilization.
- "Usage above 100% means the host is overloaded" → Usage is measured against the base clock. Turbo pushes it past 100%.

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
- vsphere/object-types/esxi/esxi-slow
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'', steps 8 to 10: the order of imbalance causes (the Side-Channel-Aware Scheduler, latency sensitivity, NUMA settings) against field practice.'
- 'To check: step 11 reads the VMs of the host against the monster VM row; the adapter publishes the monster ratio for a cluster only, so a host-level read is manual.'
status: draft
```

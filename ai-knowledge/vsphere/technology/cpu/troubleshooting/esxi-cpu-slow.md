# ESXi CPU slow

## Symptom
- Several VMs of one host wait for CPU: the Worst or 90th Percentile VM CPU Ready or Co-Stop rows of ESXi Performance (%) are yellow or worse, or the ESXi CPU contention alert fired.
- Started from step 3 or step 1 of [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md), or from step 3 of [`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md).
- ESXi has no CPU contention of its own: it is a provider, and its contention is the contention of its VMs ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md)). The drill down goes below the host: its counters and settings first, then the cluster.

## Flow
```mermaid
flowchart TD
  S1[1. Worst and 90th percentile VM Ready and Co-stop, host speed] -->|green, or one VM only| E1[Stop: the host is not the cause]
  S1 -->|many VMs wait| S2[2. Thread and Core Utilization, and against the peers]
  S2 --> S3[3. Imbalance and hot core]
  S3 --> S4[4. Frequency and Hyper-Threading]
  S4 --> S5[5. Hypervisor CPU: vSAN, NSX, kernel]
  S5 --> S6[6. vCenter events]
  S6 --> S7[7. ESXi log]
  S7 --> S8[8. Broadcom KB articles]
  S2 -.-> TC[Cluster CPU contention]
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Worst and 90th percentile VM CPU Ready and Co-stop, and host speed (HostSystem, VirtualMachine).
   - Read the rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of HostSystem in `catalog/thresholds-performance` (kb [`vsphere/object-types/esxi/esxi-performance`](../../../object-types/esxi/esxi-performance.md)).
   - Reason: the contention counters of the host are an average of its VMs, and they hide the VM that waits. See [`vsphere/technology/cpu/metrics/comparisons/host-contention-metrics`](../metrics/comparisons/host-contention-metrics.md).
   - Read the host speed: the actual frequency of each physical CPU, against the base and the maximum frequency of the CPU. It shows as the gap between VM CPU Used and VM CPU Run, and as %A/MPERF in esxtop. See [`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md) and [`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](run-vs-used-gap.md).
   - If the host speed is far below the base frequency, every VM on the host runs slower with no contention. The score of the host does not measure this.
   - If all four rows are green, stop: the host is not the cause.
   - If a worst VM row is not green and the 90th percentile rows are green, one VM or a few VMs wait. Stop: the host is not the cause. Open the flow of that VM: [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md).
   - If a 90th percentile row is not green, many VMs wait. → step 2.
2. Thread and Core Utilization, and against the peers (HostSystem).
   - Read ESXi CPU Thread Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md)) and ESXi CPU Core Utilization ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)).
   - Compare them with the host CPU symptom rows in `catalog/thresholds-alerts`, and with the rows host-cpu-cores-free and host-cpu-thread-utilization-target in `catalog/thresholds-capacity`.
   - Do not read the Usage in %. Reason: it includes Turbo, which is speed. It does not show capacity.
   - If many VMs wait and cores are free by the row host-cpu-cores-free, the host has the capacity. The cause is the way that the VMs are placed on the cores. → step 3.
   - If the host is busy by the symptom rows, the host is out of CPU. Compare it with the other hosts of its cluster in Cluster Inter-Host Imbalance. See [`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md).
   - If the host is busier than its peers, or if every host is busy, open the flow → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md) for DRS, balance and capacity. Then → step 3.
3. Imbalance and hot core (HostSystem).
   - Read ESXi CPU Imbalance, the count of running threads divided by the count of running cores. See [`vsphere/technology/cpu/metrics/host/imbalance`](../metrics/host/imbalance.md). The row Worst ESXi CPU Imbalance in `catalog/thresholds-risk` uses the same ratio for the hosts of a cluster.
   - Read Peak Core Usage, the busiest core. Reason: the average hides this core. See [`vsphere/technology/cpu/metrics/host/peak-core-usage`](../metrics/host/peak-core-usage.md).
   - If ESXi CPU Core Utilization is below two times ESXi CPU Thread Utilization, some cores run two threads while other cores are idle.
   - The scheduler puts vCPUs on separate cores before it puts two threads on one core. If a host with idle cores has two threads on one core, look for one of these reasons:
     - A VM with latency sensitivity High takes whole cores. See [`vsphere/technology/cpu/configuration/latency-sensitivity`](../configuration/latency-sensitivity.md).
     - NUMA settings pin vCPUs to a node. See [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md).
     - The Side-Channel-Aware Scheduler limits which threads can share a core. See [`vsphere/technology/cpu/configuration/side-channel-scheduling`](../configuration/side-channel-scheduling.md).
   - Go to → step 4.
4. Frequency and Hyper-Threading (HostSystem).
   - If the Usage is below ESXi CPU Core Utilization, the kernel lowered the frequency of the cores.
   - Read the power policy ([`vsphere/technology/cpu/configuration/host-power-management`](../configuration/host-power-management.md), [`vsphere/technology/cpu/concepts/power-states`](../concepts/power-states.md)). The policy High Performance prevents frequency scaling.
   - Read the power settings in the BIOS. They can override the policy. See [`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md).
   - If Hyper-Threading is on, two busy threads of one core each run slower than one thread alone. ESXi counts a gain of 1.25 for the core. It does not count 2. See [`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md).
   - VM CPU Latency counts both effects. VM CPU Contention leaves them out.
   - Go to → step 5.
5. Hypervisor CPU (HostSystem).
   - Read the Usage of the resource groups system, vim and iofilters. Compare it with the group user. See [`vsphere/architecture/overhead`](../../../architecture/overhead.md), section CPU metrics.
   - Reason: the VMs cannot use the CPU that the kernel, vSAN and NSX take.
   - Network packets and storage IOPS raise the CPU use of the kernel. NSX Enhanced Data Path polls the NIC and takes whole cores.
   - If the share of the hypervisor is high, size the host with the static values for its stack, or move VMs.
   - Go to → step 6.
6. vCenter events (HostSystem).
   - Search the events of the host in the slow period for performance entries, especially about CPU.
   - Search for a hardware or configuration event, a change of the power policy, and maintenance mode.
   - Search for VMs that moved onto or off the host (vMotion, DRS migration, HA restart).
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 7.
7. ESXi log (HostSystem).
   - Search the ESXi logs of the host for CPU entries in the slow period. If you came from the flow of a VM, use the host of that VM.
   - Do not search the vCenter log. Reason: vCenter is the management plane and runs no VM.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 8.
8. Broadcom KB articles (HostSystem).
   - Search for known bugs of the ESXi build, the CPU microcode and the BIOS version, with the CPU symptom.
   - Use these search terms: "CPU usage high Turbo Boost Hyperthreading counter", "imbalanced CPU AMD EPYC", "power management latency".
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- The VMs first: the host has no wait of its own, so its VMs score it. A single VM that waits ends the flow here.
- Utilization before the settings: it separates a host out of CPU from a host with free cores, and it places the host against its peers.
- Imbalance, frequency and the hypervisor after utilization: each explains waiting with free cores, from the most to the least common cause.
- Events, logs and KB last: they add what the counters do not show, and each has a low chance of a hit.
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
- vsphere/object-types/esxi/esxi-performance
related: []
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: 'project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'', steps 6 to 8: the host events and the ESXi log files and keywords worth searching for CPU, against field practice; in step 8, the search terms come from project/sources/technology-slow-flows.md, section CPU: open points of the four existing flows, which rests on search summaries of Broadcom KB articles, not read in full.'
- 'To check: Section ''Checks, in order'', step 3: the order of imbalance causes (latency sensitivity, NUMA settings, the Side-Channel-Aware Scheduler) against field practice.'
status: draft
```

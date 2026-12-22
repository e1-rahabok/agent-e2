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
1. Worst and 90th percentile VM CPU Ready and Co-stop, and host speed (HostSystem, VirtualMachine). Host speed is the actual frequency of each physical CPU against the base and maximum frequency of the CPU: the gap between VM CPU Used and VM CPU Run, and esxtop %A/MPERF ([`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md), [`vsphere/technology/cpu/troubleshooting/run-vs-used-gap`](run-vs-used-gap.md)). The host score does not measure it, and a host held well below its base frequency runs every VM on it slower with no contention. The rows Worst VM CPU Ready, Worst VM CPU Co-Stop, 90th Percentile VM CPU Ready and 90th Percentile VM CPU Co-Stop of HostSystem in `catalog/thresholds-performance` (kb [`vsphere/object-types/esxi/esxi-performance`](../../../object-types/esxi/esxi-performance.md)). The host contention counters average its VMs and hide the one that waits, so read the worst VM and the percentile ([`vsphere/technology/cpu/metrics/comparisons/host-contention-metrics`](../metrics/comparisons/host-contention-metrics.md)). All green → stop: the host is not the cause. The worst VM not green and the 90th percentile green: one VM or a few wait, and the host is not the cause → stop; that VM's own flow is [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md). The 90th percentile not green: many VMs wait → step 2.
2. Thread and Core Utilization, and against the peers (HostSystem). ESXi CPU Thread Utilization and ESXi CPU Core Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md), [`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)). Rows: the host CPU symptom rows in `catalog/thresholds-alerts`; the rows host-cpu-cores-free and host-cpu-thread-utilization-target in `catalog/thresholds-capacity`. Usage in % is not read: it includes Turbo, which is speed, not capacity. Many VMs wait and cores are free by host-cpu-cores-free → the capacity is there, and the cause is how the VMs sit on the cores → step 3. The host busy by the symptom rows → the host is out of CPU. Read whether it is busier than the other hosts of its cluster with Cluster Inter-Host Imbalance ([`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../metrics/cluster/inter-host-imbalance.md)): busier than its peers, or every host busy → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](cluster-cpu-slow.md) for DRS, balance and capacity; then → step 3.
3. Imbalance and hot core (HostSystem). ESXi CPU Imbalance is the count of running threads divided by the count of running cores, and Peak Core Usage is the busiest core, which the average hides ([`vsphere/technology/cpu/metrics/host/imbalance`](../metrics/host/imbalance.md), [`vsphere/technology/cpu/metrics/host/peak-core-usage`](../metrics/host/peak-core-usage.md)). The row Worst ESXi CPU Imbalance in `catalog/thresholds-risk` applies the same ratio to the hosts of a cluster. Core Utilization below twice Thread Utilization: some cores run two threads while others idle. The scheduler spreads vCPUs over cores before it pairs threads, so a pairing on a host with idle cores has a reason: a VM with latency sensitivity High takes whole cores ([`vsphere/technology/cpu/configuration/latency-sensitivity`](../configuration/latency-sensitivity.md)); NUMA settings that pin vCPUs to a node ([`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md)); the Side-Channel-Aware Scheduler, which limits which threads may share a core ([`vsphere/technology/cpu/configuration/side-channel-scheduling`](../configuration/side-channel-scheduling.md)). → step 4.
4. Frequency and Hyper-Threading (HostSystem). Usage below Core Utilization means the kernel clocked the cores down; the power policy High Performance rules out frequency scaling, and the BIOS power settings can override the policy ([`vsphere/technology/cpu/configuration/host-power-management`](../configuration/host-power-management.md), [`vsphere/technology/cpu/concepts/power-states`](../concepts/power-states.md), [`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md)). With Hyper-Threading on, two busy threads of a core each run slower than one alone: ESXi counts a gain of 1.25 for the core, not 2 ([`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md)). CPU Latency counts both effects, and CPU Contention leaves them out. → step 5.
5. Hypervisor CPU (HostSystem). CPU that the kernel, vSAN and NSX take is not available to VMs. Read the Usage of the resource groups system, vim and iofilters against user ([`vsphere/architecture/overhead`](../../../architecture/overhead.md), section CPU metrics). Network packets and storage IOPS raise kernel use; NSX Enhanced Data Path polls the NIC and takes whole cores. The hypervisor share is high → size the host with the static values for its stack, or move VMs. → step 6.
6. vCenter events (HostSystem). Search the events of the host in the window for performance entries, especially CPU: a hardware or configuration event, a change of the power policy, maintenance mode, VMs that moved on or off the host (vMotion, DRS migration, HA restart). The chance of a hit is low, because slowness does not typically cause an event. → step 7.
7. ESXi log (HostSystem). Search the ESXi logs of the host in the window for CPU entries, read on the host object of the VM's host. Not the vCenter log: vCenter is the management plane and runs no VM. The chance of a hit is low, because slowness seldom writes a log entry. → step 8.
8. Broadcom KB articles (HostSystem). Search for known bugs of the ESXi build, the CPU microcode and the BIOS version with the CPU symptom. Search terms: "CPU usage high Turbo Boost Hyperthreading counter", "imbalanced CPU AMD EPYC", "power management latency". The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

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

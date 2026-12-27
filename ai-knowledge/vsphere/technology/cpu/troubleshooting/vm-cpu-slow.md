# VM CPU slow

## Symptom
- VM CPU Contention (VCF Operations) or CPU Latency (vCenter, esxtop %LAT_C) is high, the CPU rows of VM Performance (%) are yellow or worse, or the VM CPU contention alert fired.
- VM CPU Other Wait is high. The metrics above can stay low then: VM CPU Contention counts Other Wait only below 1%, and CPU Latency never counts it.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md), a health check performance step, or an alert. That flow checks VMware Tools, the virtual hardware version, the events and tasks of known impact, the log and the known bugs, so this flow does not repeat them.
- The two metrics count different waits. Contention, from Aria Operations 8.18: Ready (with the time held back by a limit), Co-stop, Overlap, and Other Wait when below 1%. CPU Latency also counts the effect of frequency scaling and Hyper-Threading, and leaves out the time held back by a limit ([`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](../metrics/virtual-motherboard/contention.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../metrics/virtual-motherboard/latency.md)).

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 Consumption: Usage against Run"]
    S12["1.2 Contention: Ready, Co-stop, Overlap, Other Wait"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Limit"]
    S22["2.2 Host Thread Utilization"]
    S23["2.3 VM size and NUMA"]
    S24["2.4 CPU affinity"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24
  S11 -->|Usage far below Run| TE[ESXi CPU slow]
  S11 -->|asked for more vCPUs| TN[Does this VM need more vCPUs?]
  S12 -->|all green, Windows VM| TW[Windows is slow]
  S12 -->|all green, Linux VM| TL[Linux is slow]
  S12 -->|Other Wait above its limit| TO[VM CPU Other Wait is high]
  S12 -->|Ready, Co-stop or Overlap not green| Cause
  S21 -->|VM in a pool| TP[Resource pool CPU slow]
  S22 -->|busy| TE
  S22 -->|busy| S221["2.2.1 Share"]
  S22 -->|free| TP
  S221 -->|VM in a pool| TP
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md" "Does this VM need more vCPUs?" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  click TO "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-other-wait-high.md" "VM CPU Other Wait is high" _blank
  click TW "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click TL "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.2.1 follows 2.2 only.

### 1. Problem
The two readings of the VM. Do both, also when one of them opens another flow.

1.1 Consumption (VirtualMachine).
   - Read VM CPU Usage and VM CPU Run (the row `VirtualMachine/CPU Run`, VM CPU Net Run, 5-minute average) and compare them. See [`vsphere/technology/cpu/metrics/virtual-motherboard/net-run`](../metrics/virtual-motherboard/net-run.md) and [`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../metrics/comparisons/consumption-metrics.md).
   - Run and Net Run are fairly similar: vSphere names it Run, VCF Operations names it Net Run.
   - If VM CPU Usage is far below VM CPU Run, the CPU clock speed is the issue: power saving and Hyper-Threading lower Usage. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md). The example and the reading are in [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md). If the question is whether the VM needs more vCPUs, open the decision tree → [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../decision-tree/vm-needs-more-vcpus.md).
   - If VM CPU Run is above 95% (the row CPU Run of VM Performance (%)), the VM itself is too small.

1.2 Contention (VirtualMachine).
   - Read the 20-second peaks of VM CPU Ready, VM CPU Co-stop and VM CPU Overlap. Compare them with the rows CPU Ready, CPU Co-Stop and CPU Overlap of VM Performance (%) in `catalog/thresholds-performance` (group VM contention, kb [`vsphere/object-types/vm/vm-performance`](../../../object-types/vm/vm-performance.md)).
   - Read the 20-second peak of VM CPU Other Wait (VCF Operations: Peak Other Wait within collection cycle). Compare it with the row flow-vm-cpu-other-wait in `catalog/thresholds-performance`. VM Performance (%) has no row for it.
   - If Ready, Co-stop and Overlap are green and Other Wait is not above its row, there is no issue at the VM level. End this flow. For a Windows VM, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md). For a Linux VM, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md).
   - If Ready, Co-stop or Overlap is not green, it does not matter which one. → phase 2.
   - If Other Wait is above its row, open the flow → [`vsphere/technology/cpu/troubleshooting/vm-other-wait-high`](vm-other-wait-high.md). It tells a blocked VM from an idle VM, and then looks for the cause. If it finds that the VM is idle, read Other Wait as clear in this step.
   - If Other Wait is above its row and one of the other three is not green, do both.
   - Reason: Other Wait is the time when a vCPU is blocked by something other than memory: disk IO, network IO, a vMotion or a snapshot. The steps of phase 2 do not look for these. Other Wait shows no correlation with Ready or Co-stop. See [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../metrics/virtual-motherboard/other-wait.md).
   - Reason: Ready, Co-stop and Overlap name different causes, and the steps of phase 2 look for all of them. See [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md) and [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../metrics/virtual-motherboard/overlap.md).

### 2. Cause
Do this phase only when Contention shows that Ready, Co-stop or Overlap is not green. More than one cause can be true at the same time, so do all the steps, also when one of them finds a cause.

2.1 Limit (VirtualMachine).
   - Read the CPU Limit in the VM settings.
   - Compare VM CPU Usage (MHz) with the CPU Limit, for the time when VM CPU Ready was high. See [`vsphere/technology/cpu/metrics/virtual-motherboard/usage`](../metrics/virtual-motherboard/usage.md).
   - If VM CPU Usage stays flat at or near the CPU Limit, the limit caused VM CPU Ready.
   - Reason: VM CPU Ready includes the time that a limit holds the VM back. vCenter calls this time Max Limited, and esxtop counts it as %MLMTD inside %RDY.
   - If VM CPU Usage is clearly below the CPU Limit, the limit is only a possible cause. Reason: VM CPU Usage is a 5-minute average that hides micro bursts.
   - If VM CPU Latency is near 0% and VM CPU Ready is high, suspect a limit. Reason: VM CPU Latency leaves out the time that a limit holds back.
   - If the VM is in a resource pool, read the limits of its parent pools too, also when the VM has a limit of its own. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its limit check.

2.2 Host Thread Utilization (HostSystem).
   - Find the host that ran the VM in the slow period. Read its ESXi CPU Thread Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md)) and compare it with the rows flow-host-cpu-busy and flow-host-cpu-free in `catalog/thresholds-performance`. Core Utilization is not used here.
   - If the host is busy (the row flow-host-cpu-busy), the host is the root cause: other VMs compete for CPU. To find why, open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md). Then → step 2.2.1.
   - If the host is free (the row flow-host-cpu-free), the host is not the cause. The cause can be in the resource pool or in the VM. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md). Leave out Share: shares act only on a busy host.
   - If the host is between the two rows, it is somewhat busy, which reads as grey: the imbalance or spread out pockets of free threads can be the cause. Free threads can sit on different compute tiles. Many large VMs relative to an AMD EPYC CCD or an Intel Xeon compute tile add to it.

2.2.1 Share (VirtualMachine).
   - Do this step only when Host Thread Utilization is busy. Reason: shares act only under contention, and only on the CPU that the reservations leave. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares.
   - Read the CPU shares of the VM, and compare them with the other VMs of the host. The shares of a VM follow its configured size, so a much larger VM gets more CPU time.
   - Example: one VM with 10 vCPUs and one with 1 vCPU each want to run one vCPU, and the host has one free physical thread. The VM with 10 vCPUs has 10 times the shares, so it gets the thread 10 times as often.
   - If the VM has much smaller shares than its neighbours and the neighbours are busy, the shares are the cause.
   - The vCPUs of a VM divide the shares of the VM. Default shares increase with the vCPU count, so every vCPU gets the same runtime. Shares that a person set keep their number after a resize.
   - An IO-heavy VM with low VM CPU Run can use up its shares and have VM CPU Ready. Reason: ESXi charges the shares against VM CPU Used, which includes the System time from IO. See [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU.
   - If the VM is in a resource pool, compare the shares of the pool with its sibling pools. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its shares check.

2.3 VM size and NUMA (VirtualMachine).
   - VM size and NUMA are one check. It matters only when the VM is larger than one L3 domain of the host: an AMD EPYC CCD (or CCX) or an Intel Xeon compute tile. A VM within one domain has no NUMA effect. See [`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md) and [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md).
   - Count threads: compare the vCPU count with the physical threads of one domain of the host, and with the physical threads of one NUMA node. Compare the memory of the VM with the memory of that node. Reason: a vCPU runs on one hardware thread and cannot run on two threads of a core, so the thread is the unit of a vCPU and of the limits of this step. The core is the unit of speed: two busy threads of one core each get 62.5% of it, which costs performance and sets no size limit; one unit also gives one verdict for one VM, and it is the unit of VM size. Broadcom counts cores per node, and counts threads only with `numa.vcpu.preferHT`; a VM above the cores of its node and within its threads is at risk, so read N%L and NRMEM.
   - If the VM is above one of the three, the VM is wide or reads remote memory. Use fewer vCPUs, after the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../decision-tree/oversized-vm-downsizing.md), or rebuild the layout for the host.
   - Reason: VM CPU Co-stop rises with the vCPU count, because a vCPU waits for its siblings, and a VM that spans domains makes VM CPU Ready and VM CPU Co-stop worse.
   - In esxtop, read N%L, NRMEM and NMIG in the slow period. See [`vsphere/tools/esxtop/memory`](../../../tools/esxtop/memory.md), section NUMA. N%L below 100% or NRMEM above 0 shows remote memory. NMIG is the count of NUMA moves. Take two samples to tell a steady placement from a migration.
   - Read the layout that the guest sees. See [`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md). CPU Hot Add deactivates vNUMA. A vMotion does not change the layout. A layout that was built for larger nodes stays until the next power cycle.
   - Read the settings that change the placement: `numa.vcpu.maxPerMachineNode` and `numa.nodeAffinity`. See [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md).

2.4 CPU affinity (VirtualMachine).
   - Read Scheduling Affinity in the CPU settings of the VM. See [`vsphere/technology/cpu/configuration/cpu-affinity`](../configuration/cpu-affinity.md).
   - If it is empty, this setting is not the cause.
   - If it has a list and VM CPU Ready is not green, the affinity is the cause. Remove the affinity, or make the list longer.
   - Reason: the vCPUs run only on the processors in the list. VM CPU Ready counts the time when those processors are busy, even when other cores are free.
   - Affinity also blocks the reservation and the shares, and takes the VM out of NUMA management.

Return to the parent flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md), the VM slow flow. Continue there at Known bugs, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- Consumption and contention are the problem: they are the two readings of the VM, and neither needs the other. Usage far below Run points to the clock speed, which is a host check, and contention clear ends the flow at the VM.
- Other Wait is read with the other three waits, because a VM can be blocked while they are green. It has its own flow, because its causes are not in phase 2.
- The four steps of phase 2 do not depend on each other: a limit says nothing about the host. Share follows the host utilization, because shares act only under contention. Overcommit is a ratio on paper; the utilization of the host is what happened in the window.
- VM size and NUMA are one check, and they do not need the host result: a VM below one L3 domain has no NUMA effect, and a wide VM waits for its siblings on a calm host.
- CPU affinity is a setting of the VM. A person who does one step at a time reads it after the measured causes.
- Latency Sensitivity is a setting that makes a VM take cores from the other VMs of the host, so it is a check at the ESXi host, in the flow of the host. The VM that this flow troubleshoots is the one that waits.
- VMware Tools, the virtual hardware version, the events, the log and the known bugs are checked once, at VM slow, and not repeated here.

## Interpretation
- Ready high with Usage flat at the limit: the VM is held back by design; raise or remove the limit, or accept it.
- Ready high on a host with free cores and no limit: the resource pool or the VM itself (size, NUMA, settings).
- Ready high on many VMs of one host: the ESXi flow finds why the host is busy.
- Co-stop high on a wide VM: fewer vCPUs, or a VM within one NUMA node.
- Usage far below Run: frequency or Hyper-Threading, read in the ESXi flow. Applications rarely notice Hyper-Threading.
- Other Wait high with Ready, Co-stop and Overlap green: the vCPU is blocked, or the VM is idle and ESXi counts the idle time wrongly. The Other Wait flow tells them apart.
- Ready, Co-stop, Overlap and Other Wait clear: no issue at the VM level; the Guest OS flow is next.

## Misconceptions
- "CPU Latency above 37.5% means CPU starvation" → Hyper-Threading and frequency alone can cause it; Contention leaves both out.
- "Contention and Latency are the same" → only before Aria Operations 8.18.
- "Contention and Latency are low, so the VM does not wait" → neither shows Other Wait of 1% or more. Read Other Wait itself.
- "Use Latency as the KPI" → too volatile. Use Ready.
- "High Ready, so add vCPUs" → more vCPUs make co-scheduling harder and can raise Ready and Co-stop.
- "The host is overcommitted, so that is the cause" → overcommit is a ratio on paper. The host's Thread Utilization and the Ready of its VMs show whether VMs waited.
- "Shares guarantee CPU" → shares act only under contention. A reservation is the guarantee.
- "Within one NUMA node, so size is cleared" → a large VM within one node still sees Ready and Co-stop; spanning nodes makes it worse.
- "CPU affinity gives the VM its own cores" → it limits where the VM runs and reserves nothing.
- "Usage is the VM's work" → Usage includes Turbo and moves with power management; Net Run is the time the VM ran, capped at 100%.

## Metadata
```yaml
id: vsphere/technology/cpu/troubleshooting/vm-cpu-slow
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
- VirtualMachine
internal_derive:
- vsphere/technology/cpu/metrics/virtual-motherboard/contention
- vsphere/technology/cpu/metrics/virtual-motherboard/latency
- vsphere/technology/cpu/metrics/comparisons/vm-contention-metrics
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/technology/cpu/metrics/virtual-motherboard/usage
- vsphere/technology/cpu/metrics/virtual-motherboard/co-stop
- vsphere/technology/cpu/metrics/virtual-motherboard/overlap
- vsphere/technology/cpu/metrics/virtual-motherboard/other-wait
- vsphere/technology/cpu/troubleshooting/vm-other-wait-high
- vsphere/technology/cpu/metrics/host/utilization
- vsphere/object-types/vm/vm-performance
- vsphere/architecture/resource-controls
- sp5-framework/performance/noisy-neighbour
- sp5-framework/capacity/vm-size
- vsphere/technology/cpu/configuration/numa-settings
- vsphere/technology/cpu/concepts/virtual-numa
- vsphere/technology/cpu/concepts/numa
- vsphere/tools/esxtop/memory
- vsphere/technology/cpu/configuration/cpu-affinity
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
- vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
- vsphere/object-types/vm/troubleshooting/vm-slow
related:
- sp5-framework/performance/performance-management
- vsphere/object-types/vm/vm-alerts
source:
  document: Knowledge base
  path: 'CPU > VM > Contention Metrics > Latency; project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
- 'To check: Co-stop causes in vsphere/technology/cpu/metrics/virtual-motherboard/co-stop: it lists snapshots (Broadcom KB 2000058, not found); the author reads a snapshot as extra disk reads, and Broadcom KB 327867 describes a vCPU blocked on a storage call while its siblings sit in Co-stop.'
status: draft
```

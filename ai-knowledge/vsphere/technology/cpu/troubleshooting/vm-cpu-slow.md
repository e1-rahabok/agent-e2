# VM CPU slow

## Symptom
- VM CPU Contention (VCF Operations) or CPU Latency (vCenter, esxtop %LAT_C) is high, the CPU rows of VM Performance (%) are yellow or worse, or the VM CPU contention alert fired.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md) (step 2), a health check performance step, or an alert.
- The two metrics count different waits. Contention, from Aria Operations 8.18: Ready (with the time held back by a limit), Co-stop, Overlap, and Other Wait when below 1%. CPU Latency also counts the effect of frequency scaling and Hyper-Threading, and leaves out the time held back by a limit ([`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](../metrics/virtual-motherboard/contention.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../metrics/virtual-motherboard/latency.md)).

## Flow
```mermaid
flowchart TD
  S1[1. Ready, Co-stop, Overlap, Run, Usage against the KPI levels] -->|all green, Latency low| E1[Stop: CPU is not the cause]
  S1 -->|Ready| S2[2. Limit]
  S1 -->|Co-stop| S5[5. VM size]
  S1 -->|Overlap| S9[9. VMware Tools and virtual devices]
  S2 --> S3[3. Host Thread and Core Utilization]
  S3 -->|cores free| S5
  S3 -->|host busy| S4[4. Share]
  S4 --> S5
  S5 --> S6[6. NUMA]
  S6 --> S7[7. Latency Sensitivity]
  S7 --> S8[8. CPU affinity]
  S8 --> S9
  S9 --> S10[10. vCenter events]
  S10 --> S11[11. VM log and ESXi log]
  S11 --> S12[12. Broadcom KB articles]
  S1 -.->|all green, Latency high| TE[ESXi CPU contention]
  S3 -.-> TE
  S7 -.-> TE
  S2 -.-> TP[Resource pool CPU limit or shares]
  S4 -.-> TP
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Ready, Co-stop, Overlap, Run and Usage (VirtualMachine).
   - Read the 20-second peaks of VM CPU Ready, VM CPU Co-stop and VM CPU Overlap. Compare them with the rows CPU Ready, CPU Co-Stop and CPU Overlap of VM Performance (%) in `catalog/thresholds-performance` (group VM contention, kb [`vsphere/object-types/vm/vm-performance`](../../../object-types/vm/vm-performance.md)).
   - Read VM CPU Run, the time that the VM ran on a CPU (row `VirtualMachine/CPU Run`). It is the work that was done.
   - Read VM CPU Usage, the consumption, which includes Turbo. See [`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../metrics/comparisons/consumption-metrics.md). Very high consumption can cause the contention.
   - If VM CPU Ready is not green, → step 2.
   - If VM CPU Co-stop is not green, → step 5.
   - If VM CPU Overlap is not green, → step 9. Reason: kernel work for disk and network IO interrupts the vCPU. See [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../metrics/virtual-motherboard/overlap.md).
   - If all three are green and VM CPU Latency is low, stop: CPU is not the cause.
   - If all three are green and VM CPU Latency is high, the cause is the frequency or Hyper-Threading. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md) and do its frequency and Hyper-Threading check. Reason: VM CPU Latency counts both effects, and VM CPU Contention leaves them out.
2. Limit (VirtualMachine).
   - Read the CPU Limit in the VM settings.
   - Compare VM CPU Usage (MHz) with the CPU Limit, for the time when VM CPU Ready was high. See [`vsphere/technology/cpu/metrics/virtual-motherboard/usage`](../metrics/virtual-motherboard/usage.md).
   - If VM CPU Usage stays flat at or near the CPU Limit, the limit caused VM CPU Ready.
   - Reason: VM CPU Ready includes the time that a limit holds the VM back. vCenter calls this time Max Limited, and esxtop counts it as %MLMTD inside %RDY.
   - If VM CPU Usage is clearly below the CPU Limit, the limit is only a possible cause. Reason: VM CPU Usage is a 5-minute average that hides micro bursts.
   - If VM CPU Latency is near 0% and VM CPU Ready is high, suspect a limit. Reason: VM CPU Latency leaves out the time that a limit holds back.
   - If the VM has no limit, read the limits of its parent pools. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its limit check.
   - Go to → step 3.
3. Host Thread and Core Utilization (HostSystem).
   - Find the host that ran the VM in the slow period. Read its ESXi CPU Thread Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md)) and ESXi CPU Core Utilization ([`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)).
   - Compare them with the host CPU symptom rows in `catalog/thresholds-alerts` and the row host-cpu-cores-free in `catalog/thresholds-capacity`.
   - If the host still has free cores by the row host-cpu-cores-free, the host has CPU for the VM, and the cause is on the VM. → step 5.
   - If the host is busy by the symptom rows, other VMs compete for CPU, and the shares decide which VM gets it. → step 4.
   - To find why the host is busy, open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md).
4. Share (VirtualMachine).
   - Read the CPU shares of the VM, and compare them with the other VMs of the host.
   - If the shares of the VM are low and its neighbours are busy, the shares are the cause.
   - Reason: shares act only under contention, and only on the CPU that the reservations leave. This is why you read them only after step 3 found a busy host. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares.
   - The vCPUs of a VM divide the shares of the VM. Default shares increase with the vCPU count, so every vCPU gets the same runtime. Shares that a person set keep their number after a resize.
   - An IO-heavy VM with low VM CPU Run can use up its shares and have VM CPU Ready. Reason: ESXi charges the shares against VM CPU Used, which includes the System time from IO. See [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU.
   - If the VM is in a resource pool, compare the shares of the pool with its sibling pools. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its shares check.
   - Go to → step 5.
5. VM size (VirtualMachine).
   - Compare the vCPU count with the physical cores of the host, with the row monster-vm-cpu in `catalog/thresholds-capacity`. Count the cores. Do not count the threads.
   - If the vCPU count is above the row and VM CPU Ready or VM CPU Co-stop is not green, the size is a cause. Use fewer vCPUs, after the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../decision-tree/oversized-vm-downsizing.md).
   - If the vCPU count is below the row, the size is not the cause.
   - Reason: VM CPU Co-stop rises with the vCPU count, because a vCPU waits for its siblings. See [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md) and [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md). A large VM can have VM CPU Ready and VM CPU Co-stop even when it fits in one NUMA node.
   - Go to → step 6.
6. NUMA (VirtualMachine).
   - Compare the vCPU count with the cores of one NUMA node of the host. Compare the memory of the VM with the memory of that node.
   - If the VM is above one of them, the VM is wide or reads remote memory. See [`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md). Reason: a VM that is below the size row can still span NUMA nodes, and this makes VM CPU Ready and VM CPU Co-stop worse.
   - In esxtop, read N%L, NRMEM and NMIG in the slow period. See [`vsphere/tools/esxtop/memory`](../../../tools/esxtop/memory.md), section NUMA. N%L below 100% or NRMEM above 0 shows remote memory. NMIG is the count of NUMA moves. Take two samples to tell a steady placement from a migration.
   - Read the layout that the guest sees. See [`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md). CPU Hot Add deactivates vNUMA. After a vMotion, the VM keeps a layout that was built for larger nodes until the next power cycle.
   - Read the settings that change the placement: `numa.vcpu.maxPerMachineNode` and `numa.nodeAffinity`. See [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md).
   - If the VM is wide, reads remote memory or has a layout that does not fit the host, this is the cause. Size the VM within one node, or rebuild the layout for the host.
   - Go to → step 7.
7. Latency Sensitivity (VirtualMachine).
   - Read Latency Sensitivity in the VM options: Normal, High or High with Hyperthreading. See [`vsphere/technology/cpu/configuration/latency-sensitivity`](../configuration/latency-sensitivity.md).
   - If it is Normal, this setting is not the cause.
   - If it is High, each vCPU is expected to get a core of its own, and VM CPU Contention is expected to stay at 0%. If VM CPU Contention is above its row, the VM did not get the cores.
   - Find the reason: the VM does not have the full memory and CPU reservations that High needs, or no node had enough non-exclusive cores at power-on.
   - Other VMs of the host that are set to High take cores from this VM. This is a check on the host. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md) and do its imbalance check.
   - Go to → step 8.
8. CPU affinity (VirtualMachine).
   - Read Scheduling Affinity in the CPU settings of the VM. See [`vsphere/technology/cpu/configuration/cpu-affinity`](../configuration/cpu-affinity.md).
   - If it is empty, this setting is not the cause.
   - If it has a list and VM CPU Ready is not green, the affinity is the cause. Remove the affinity, or make the list longer.
   - Reason: the vCPUs run only on the processors in the list. VM CPU Ready counts the time when those processors are busy, even when other cores are free.
   - Affinity also blocks the reservation and the shares, and takes the VM out of NUMA management.
   - Go to → step 9.
9. VMware Tools and virtual devices (VirtualMachine).
   - First read the adapter type of each virtual NIC and SCSI controller. The adapter type is the test. See [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md).
   - If an adapter is emulated (E1000, E1000e, LSI Logic) and the guest supports VMXNET3 or PVSCSI, every IO costs more host CPU. The cost is highest under high load, and it shows most in VM CPU Overlap.
   - Then read the status of VMware Tools: not installed, not running or out of date. VMware Tools supplies the paravirtual drivers. If it is missing, it matters only when the guest stays on emulated adapters. A missing VMware Tools is not a cause by itself.
   - If VM CPU Overlap is not green and the VM has emulated adapters, this is the cause. Install or update VMware Tools, then change to the paravirtual adapters.
   - Go to → step 10.
10. vCenter events (VirtualMachine, HostSystem).
   - Search the events of the VM and its host in the slow period for performance entries, especially about CPU.
   - Search for a reconfiguration of the CPU of the VM, a change of its CPU limit, shares or reservation, a DRS migration, and a host in maintenance mode.
   - Search for a vMotion that ended with a long downtime or a long stun time after the memory precopy. Read its Downtime and Stun time in VCF Operations Log Management ([`vsphere/object-types/vm/vmotion`](../../../object-types/vm/vmotion.md)).
   - Compare them with the rows flow-vm-vmotion-downtime and flow-vm-vmotion-stun-time in `catalog/thresholds-performance`.
   - If one is above its row, the guest was frozen at that time. This explains a slow period that starts at the vMotion.
   - If both are below their rows, the vMotion is not a finding. Reason: most vMotions are fast.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 11.
11. VM log and ESXi log (VirtualMachine).
   - Search the `vmware.log` of the VM and the ESXi logs of its host for CPU and NUMA entries in the slow period.
   - If a line contains "forcing UMA", CPU Hot Add deactivated vNUMA. See [`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md).
   - Do not search the vCenter log. Reason: vCenter is the management plane and runs no VM.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 12.
12. Broadcom KB articles (VirtualMachine, HostSystem).
   - Search for known bugs of the ESXi build, the virtual hardware version and VMware Tools, with the CPU symptom.
   - Use these search terms: "CPU ready high I/O workload", "sched.cpu.affinity", "co-stop snapshot", "latency sensitivity upgrade".
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- The parts of Contention first: each names a different cause, so the part that is not green picks the branch.
- Limit before the host: one read of one setting. Host utilization before shares: shares act only under contention. Overcommit is a ratio on paper; the utilization of the host is what happened in the window.
- VM size serves the Co-stop branch and follows the Ready branch: a wide VM waits for its siblings on a calm host. NUMA follows size: a VM can pass the size row and still span nodes, which makes the same Ready and Co-stop worse.
- VM settings come after the measured causes, as context, one read each. The Overlap branch skips to Tools and devices, because the kernel work for IO is what they change.
- Events, logs and KB last: each has a low chance of a hit. Placement, DRS, power management and Hyper-Threading are host checks in the ESXi flow: a drill down goes down.

## Interpretation
- Ready high with Usage flat at the limit: the VM is held back by design; raise or remove the limit, or accept it.
- Ready high on a host with free cores and no limit: the VM itself (size, NUMA, settings) and the events.
- Ready high on many VMs of one host: the ESXi flow finds why the host is busy.
- Co-stop high on a wide VM: fewer vCPUs, or a VM within one NUMA node.
- Overlap high with emulated adapters: the paravirtual drivers, which Tools supplies.
- Latency high, Contention green: frequency or Hyper-Threading, read in the ESXi flow. Applications rarely notice Hyper-Threading.
- A slow spell that starts at a vMotion with a long downtime or stun time: the vMotion, not CPU contention; the vMotion metrics hold the cause.

## Misconceptions
- "CPU Latency above 37.5% means CPU starvation" → Hyper-Threading and frequency alone can cause it; Contention leaves both out.
- "Contention and Latency are the same" → only before Aria Operations 8.18.
- "Use Latency as the KPI" → too volatile. Use Ready.
- "High Ready, so add vCPUs" → more vCPUs make co-scheduling harder and can raise Ready and Co-stop.
- "The host is overcommitted, so that is the cause" → overcommit is a ratio on paper. The host's Thread and Core Utilization and the Ready of its VMs show whether VMs waited.
- "Shares guarantee CPU" → shares act only under contention. A reservation is the guarantee.
- "Within one NUMA node, so size is cleared" → a large VM within one node still sees Ready and Co-stop; spanning nodes makes it worse.
- "A vMotion in the window explains the slowness" → most are fast; only a long downtime or stun time after the memory precopy does.
- "CPU affinity gives the VM its own cores" → it limits where the VM runs and reserves nothing.
- "VMware Tools only adds a console" → it brings the paravirtual drivers, which cut host CPU per IO.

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
- vsphere/technology/cpu/metrics/host/utilization
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/object-types/vm/vm-performance
- vsphere/architecture/resource-controls
- sp5-framework/performance/noisy-neighbour
- sp5-framework/capacity/vm-size
- vsphere/technology/cpu/configuration/numa-settings
- vsphere/technology/cpu/concepts/virtual-numa
- vsphere/technology/cpu/concepts/numa
- vsphere/tools/esxtop/memory
- vsphere/technology/cpu/configuration/latency-sensitivity
- vsphere/technology/cpu/configuration/cpu-affinity
- vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices
- vsphere/object-types/vm/vmotion
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
- vsphere/object-types/vm/troubleshooting/vm-slow
related:
- sp5-framework/performance/performance-management
- vsphere/object-types/vm/vm-alerts
source:
  document: Knowledge base
  path: 'CPU > VM > Contention Metrics > Latency; project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
- 'To check: the vCenter events worth searching in step 10 and the log keywords in step 11, against field practice; in step 12, the search terms come from project/sources/technology-slow-flows.md, section CPU: open points of the four existing flows, which rests on search summaries of Broadcom KB articles, not read in full.'
- 'To check: step 7, Contention above the row on a High VM means the cores were not granted: the knowledge base records Contention staying at 0% on a High VM (lab observation); no vendor document states what Ready means on such a VM.'
- 'To check: step 9 and the file it reads: the chain from missing Tools or emulated adapters to a higher Overlap is not stated by one document; Windows Update and recent Windows builds may carry the paravirtual drivers without Tools (Broadcom KB 82290, read only as a search summary); step 9 therefore tests the adapter type first and treats missing Tools as a cause only with emulated adapters.'
- 'To check: step 10, the rows flow-vm-vmotion-downtime and flow-vm-vmotion-stun-time take the 1 second level of the vMotion file; the file gives no source for it. The Broadcom KB 436882 (how to find the vMotion stun time in the logs) did not load; it was read only as a search summary.'
- 'To check: Co-stop causes in vsphere/technology/cpu/metrics/virtual-motherboard/co-stop: it lists snapshots (Broadcom KB 2000058, not found); the author reads a snapshot as extra disk reads, and Broadcom KB 327867 describes a vCPU blocked on a storage call while its siblings sit in Co-stop.'
status: draft
```

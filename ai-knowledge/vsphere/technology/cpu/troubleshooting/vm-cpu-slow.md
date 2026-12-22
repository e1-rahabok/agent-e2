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
1. Ready, Co-stop, Overlap, Run and Usage (VirtualMachine): the 20-second peaks of Ready, Co-stop and Overlap against the rows CPU Ready, CPU Co-Stop and CPU Overlap of VM Performance (%) in `catalog/thresholds-performance` (group VM contention, kb [`vsphere/object-types/vm/vm-performance`](../../../object-types/vm/vm-performance.md)). Read them with VM CPU Run (the time the VM ran on a CPU, the work done; row `VirtualMachine/CPU Run`) and VM CPU Usage (consumption, which includes Turbo: [`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../metrics/comparisons/consumption-metrics.md)). Very high consumption can cause the contention. All green and CPU Latency low → stop: CPU is not the cause. All green and CPU Latency high → frequency or Hyper-Threading, which Latency counts and Contention leaves out; both are host checks → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), its frequency and Hyper-Threading check. Ready not green → step 2. Co-stop not green → step 5. Overlap not green (kernel work for disk and network IO interrupts the vCPU: [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../metrics/virtual-motherboard/overlap.md)) → step 9.
2. Limit (VirtualMachine). Read the CPU Limit in the VM settings. A limit caps CPU Usage (MHz) ([`vsphere/technology/cpu/metrics/virtual-motherboard/usage`](../metrics/virtual-motherboard/usage.md)), so Usage flat at or near the Limit in the Ready window → the limit caused Ready: Ready includes the time a limit holds back (vCenter calls it Max Limited; esxtop counts %MLMTD inside %RDY). Usage clearly below the Limit → the limit is only a possibility, because Usage is a 5-minute average that masks micro bursts. CPU Latency near 0% with high Ready also points to a limit, because Latency leaves it out. No limit on the VM: read the limits of its parent pools → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md), its limit check. → step 3.
3. Host Thread and Core Utilization (HostSystem). The host that ran the VM, in the same window ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md), [`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)). Rows: the host CPU symptom rows in `catalog/thresholds-alerts` and the row host-cpu-cores-free in `catalog/thresholds-capacity`. Cores still free by that row → the host has CPU for the VM, and the cause is on the VM → step 5. Host busy by the symptom rows → other VMs compete, and shares decide who gets CPU → step 4. Why the host is busy: [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md).
4. Share (VirtualMachine). Shares act only under contention and only on the CPU that reservations leave ([`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares), so read them when step 3 found a busy host. Default shares scale with the vCPU count, so every vCPU gets the same runtime; shares set by hand keep their number after a resize. A VM's shares are shared among its vCPUs. Shares are charged against CPU Used, which includes System time from IO, so an IO-heavy VM with low Run can use its shares up and see Ready ([`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU). Low shares against busy neighbours → the cause. Shares of the VM's pool against its siblings → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md), its shares check. → step 5.
5. VM size (VirtualMachine). A VM can be large and still sit within one NUMA node, and still see Ready and Co-stop: Co-stop rises with the vCPU count, because a vCPU waits for its siblings ([`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md), [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md)). Compare the vCPU count with the host's physical cores (not threads) against the row monster-vm-cpu in `catalog/thresholds-capacity`. Above the row, with Ready or Co-stop not green → the size is a cause: fewer vCPUs, after the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../decision-tree/oversized-vm-downsizing.md). Below the row → size is not the cause. → step 6.
6. NUMA (VirtualMachine). A VM within the size row can still span NUMA nodes, which makes Ready and Co-stop more severe. Compare the vCPU count with the cores of one NUMA node of the host, and the VM's memory with the memory of that node: above either → the VM is wide or reads remote memory ([`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md)). In the window, esxtop N%L below 100%, NRMEM above 0 and NMIG, the count of NUMA moves; two samples tell a steady placement from a migration ([`vsphere/tools/esxtop/memory`](../../../tools/esxtop/memory.md), section NUMA). Then the layout the guest sees: CPU Hot Add deactivates vNUMA, and vMotion keeps a layout built for larger nodes until the next power cycle ([`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md)); settings that change placement: `numa.vcpu.maxPerMachineNode`, `numa.nodeAffinity` ([`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md)). A wide VM, remote memory or a layout that does not fit the host → the cause: size the VM within one node, or rebuild the layout for the host. → step 7.
7. Latency Sensitivity (VirtualMachine). Read Latency Sensitivity in the VM options: Normal, High or High with Hyperthreading ([`vsphere/technology/cpu/configuration/latency-sensitivity`](../configuration/latency-sensitivity.md)). Normal → not the cause. High → each vCPU should get a core of its own and Contention stays at 0%, so Contention above the row means the cores were not granted: High needs full memory and CPU reservations, and no node may have had enough non-exclusive cores at power-on. Other VMs of the host on High take cores from this VM, a host check → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), its imbalance check. → step 8.
8. CPU affinity (VirtualMachine). Read Scheduling Affinity in the VM's CPU settings ([`vsphere/technology/cpu/configuration/cpu-affinity`](../configuration/cpu-affinity.md)). Empty → not the cause. A list → the vCPUs run only there, so Ready counts the time those processors are busy while other cores are free; affinity also blocks reservation and shares, and takes the VM out of NUMA management. Affinity set and Ready not green → the cause: remove it or widen the list. → step 9.
9. VMware Tools and virtual devices (VirtualMachine). Read the adapter type of each virtual NIC and SCSI controller first: it is the test ([`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md)). An emulated adapter (E1000, E1000e, LSI Logic) where the guest supports VMXNET3 or PVSCSI → every IO costs more host CPU, most under high load and in Overlap. Then the Tools status (not installed, not running, out of date): Tools supplies the paravirtual drivers, so missing Tools matters when it leaves the guest on emulated adapters, and by itself it is not the cause. Overlap not green with emulated adapters → the cause: install or update Tools, then move to the paravirtual adapters. → step 10.
10. vCenter events (VirtualMachine, HostSystem). Search the events of the VM and its host in the window for performance entries, especially CPU: a reconfiguration of the VM's CPU, a change of its CPU limit, shares or reservation, a DRS migration, a host in maintenance mode, and a vMotion that ended with a long downtime or a long stun time after the memory precopy. Most vMotions are fast, so a vMotion alone is no finding: read its Downtime and Stun time against the rows flow-vm-vmotion-downtime and flow-vm-vmotion-stun-time in `catalog/thresholds-performance` (VCF Operations Log Management: [`vsphere/object-types/vm/vmotion`](../../../object-types/vm/vmotion.md)). Above a row → the guest was frozen then, which explains a slow spell that starts there. The chance of a hit is low, because slowness does not typically cause an event. → step 11.
11. VM log and ESXi log (VirtualMachine). Search the `vmware.log` of the VM and the ESXi logs of its host in the window for CPU and NUMA entries; "forcing UMA" shows that CPU Hot Add deactivated vNUMA ([`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md)). Not the vCenter log: vCenter is the management plane and runs no VM. The chance of a hit is low, because slowness seldom writes a log entry. → step 12.
12. Broadcom KB articles (VirtualMachine, HostSystem). Search for known bugs of the ESXi build, the virtual hardware version and VMware Tools with the CPU symptom. Search terms: "CPU ready high I/O workload", "sched.cpu.affinity", "co-stop snapshot", "latency sensitivity upgrade". The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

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

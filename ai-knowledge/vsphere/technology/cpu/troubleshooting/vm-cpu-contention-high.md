# VM CPU Contention or Latency is high

## Symptom
- VM CPU Contention (VCF Operations) or CPU Latency (vCenter, esxtop %LAT_C) is high, the CPU rows of VM Performance (%) are yellow or worse, or the VM CPU contention alert fired.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md) (step 4), a health check performance step, or an alert.
- The two metrics count different waits. Contention, from Aria Operations 8.18: Ready (with the time held back by a limit), Co-stop, Overlap, and Other Wait when below 1%. CPU Latency also counts the effect of frequency scaling and Hyper-Threading, and leaves out the time held back by a limit ([`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](../metrics/virtual-motherboard/contention.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../metrics/virtual-motherboard/latency.md)).

## Flow
```mermaid
flowchart TD
  S1[1. Ready, Co-stop, Overlap against the KPI levels] -->|all green, Latency low| E1[Stop: CPU is not the cause]
  S1 -->|Ready| S2[2. Limit]
  S1 -->|Co-stop| S5[5. VM size against the host and NUMA node]
  S1 -->|Overlap| S6[6. vCenter events]
  S2 --> S3[3. Host Thread and Core Utilization]
  S3 -->|cores free| S5
  S3 -->|host busy| S4[4. Share]
  S4 --> S5
  S5 --> S6
  S6 --> S7[7. VM log and ESXi log]
  S7 --> S8[8. Broadcom KB articles]
  S1 -.->|all green, Latency high| TE[ESXi CPU contention]
  S3 -.-> TE
  S2 -.-> TP[Resource pool CPU limit or shares]
  S4 -.-> TP
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high.md" "ESXi CPU contention is high" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high.md" "Resource pool limit or shares hold back VMs" _blank
```

## Checks, in order
1. Ready, Co-stop and Overlap (VirtualMachine): their 20-second peaks against the rows CPU Ready, CPU Co-Stop and CPU Overlap of VM Performance (%) in `catalog/thresholds-performance` (group VM contention, kb [`vsphere/object-types/vm/vm-performance`](../../../object-types/vm/vm-performance.md)). All green and CPU Latency low → stop: CPU is not the cause. All green and CPU Latency high → frequency or Hyper-Threading, which Latency counts and Contention leaves out; both are host checks → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high`](esxi-cpu-contention-high.md), its frequency and Hyper-Threading check. Ready not green → step 2. Co-stop not green → step 5. Overlap not green (kernel work for disk and network IO interrupts the vCPU: [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../metrics/virtual-motherboard/overlap.md)) → step 6.
2. Limit (VirtualMachine). Read the CPU Limit in the VM settings. A limit caps CPU Usage (MHz) ([`vsphere/technology/cpu/metrics/virtual-motherboard/usage`](../metrics/virtual-motherboard/usage.md)), so Usage flat at or near the Limit in the Ready window → the limit caused Ready: Ready includes the time a limit holds back (vCenter calls it Max Limited; esxtop counts %MLMTD inside %RDY). Usage clearly below the Limit → the limit is only a possibility, because Usage is a 5-minute average that masks micro bursts. CPU Latency near 0% with high Ready also points to a limit, because Latency leaves it out. No limit on the VM: read the limits of its parent pools → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high`](resource-pool-cpu-contention-high.md), its limit check. → step 3.
3. Host Thread and Core Utilization (HostSystem). The host that ran the VM, in the same window ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md), [`vsphere/technology/cpu/metrics/host/core-utilization`](../metrics/host/core-utilization.md)). Rows: the host CPU symptom rows in `catalog/thresholds-alerts` and the row host-cpu-cores-free in `catalog/thresholds-capacity`. Cores still free by that row → the host has CPU for the VM, and the cause is on the VM → step 5. Host busy by the symptom rows → other VMs compete, and shares decide who gets CPU → step 4. Why the host is busy: [`vsphere/technology/cpu/troubleshooting/esxi-cpu-contention-high`](esxi-cpu-contention-high.md).
4. Share (VirtualMachine). Shares act only under contention and only on the CPU that reservations leave ([`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares), so read them when step 3 found a busy host. Default shares scale with the vCPU count, so every vCPU gets the same runtime; shares set by hand keep their number after a resize. A VM's shares are shared among its vCPUs. Shares are charged against CPU Used, which includes System time from IO, so an IO-heavy VM with low Run can use its shares up and see Ready ([`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU). Low shares against busy neighbours → the cause. Shares of the VM's pool against its siblings → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-contention-high`](resource-pool-cpu-contention-high.md), its shares check. → step 5.
5. VM size (VirtualMachine). Co-stop rises with the vCPU count and with a VM wider than its NUMA node: a vCPU waits for its siblings ([`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md), [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md), [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md)). Compare the vCPU count with the cores of one NUMA node of the host. A wide VM with Co-stop → fewer vCPUs, or a VM within one NUMA node. → step 6.
6. vCenter events (VirtualMachine, HostSystem). Search the events of the VM and its host in the window for performance entries, especially CPU: a reconfiguration of the VM's CPU, a vMotion or DRS migration, a host in maintenance mode. The chance of a hit is low, because slowness does not typically cause an event. → step 7.
7. VM log and ESXi log (VirtualMachine). Search the `vmware.log` of the VM and the ESXi logs of its host in the window for CPU and NUMA entries; "forcing UMA" shows that CPU Hot Add deactivated vNUMA ([`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md)). Not the vCenter log: vCenter is the management plane and runs no VM. The chance of a hit is low, because slowness seldom writes a log entry. → step 8.
8. Broadcom KB articles (VirtualMachine, HostSystem). Search for known bugs of the ESXi build, the virtual hardware version and VMware Tools with the CPU symptom. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

## Order rationale
- The parts of Contention first: each names a different cause, so the part that is not green picks the branch.
- Limit before the host: one read of one setting. Host utilization before shares: shares act only under contention. Overcommit is a ratio on paper; the utilization of the host is what happened in the window.
- VM size serves the Co-stop branch and follows the Ready branch: a wide VM waits for its siblings on a calm host.
- Events, logs and KB last: each has a low chance of a hit. Placement, DRS, power management and Hyper-Threading are host checks in the ESXi flow: a drill down goes down.

## Interpretation
- Ready high with Usage flat at the limit: the VM is held back by design; raise or remove the limit, or accept it.
- Ready high on a host with free cores and no limit: the VM itself (size, NUMA) and the events.
- Ready high on many VMs of one host: the ESXi flow finds why the host is busy.
- Co-stop high on a wide VM: fewer vCPUs, or a VM within one NUMA node.
- Latency high, Contention green: frequency or Hyper-Threading, read in the ESXi flow. Applications rarely notice Hyper-Threading.

## Misconceptions
- "CPU Latency above 37.5% means CPU starvation" → Hyper-Threading and frequency alone can cause it; Contention leaves both out.
- "Contention and Latency are the same" → only before Aria Operations 8.18.
- "Use Latency as the KPI" → too volatile. Use Ready.
- "High Ready, so add vCPUs" → more vCPUs make co-scheduling harder and can raise Ready and Co-stop.
- "The host is overcommitted, so that is the cause" → overcommit is a ratio on paper. The host's Thread and Core Utilization and the Ready of its VMs show whether VMs waited.
- "Shares guarantee CPU" → shares act only under contention. A reservation is the guarantee.

## Metadata
```yaml
id: vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high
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
- vsphere/object-types/vm/troubleshooting/vm-slow
related:
- sp5-framework/performance/performance-management
- vsphere/object-types/vm/vm-alerts
source:
  document: Knowledge base
  path: CPU > VM > Contention Metrics > Latency
corrections: []
review_notes:
- 'To check: the vCenter events worth searching in step 6 and the log keywords in step 7, against field practice; the Broadcom KB search terms in step 8.'
- 'To check: Co-stop causes in vsphere/technology/cpu/metrics/virtual-motherboard/co-stop: it lists snapshots (Broadcom KB 2000058, not found); the author reads a snapshot as extra disk reads, and Broadcom KB 327867 describes a vCPU blocked on a storage call while its siblings sit in Co-stop.'
status: draft
```

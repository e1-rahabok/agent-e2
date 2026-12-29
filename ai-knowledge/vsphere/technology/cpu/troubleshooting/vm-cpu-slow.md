# VM CPU slow

## Symptom

- VM CPU Contention (VCF Operations) or CPU Latency (vCenter, esxtop %LAT_C) is high, the CPU rows of VM Performance (%) are yellow or worse, or the VM CPU contention alert fired.
- VM CPU Other Wait is high (phase 3). The metrics above can stay low then: VM CPU Contention counts Other Wait only below 1%, and CPU Latency never counts it.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md), a health check performance step, or an alert. That flow checks VMware Tools, the virtual hardware version, the events and tasks of known impact, the log and the known bugs, so this flow does not repeat them.
- Past slow period: vCenter level 1 keeps only Ready; read VCF Operations.
- The two metrics count different waits: [`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](../metrics/virtual-motherboard/contention.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../metrics/virtual-motherboard/latency.md).

## Flow

```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Consumption: Usage against Run"]
    S12["1.2 Contention: Ready, Co-stop, Overlap, Other Wait"]
    S121["1.2.1 Am I alone?"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Limit"]
    S22["2.2 Host Thread Utilization"]
    S23["2.3 VM size and NUMA"]
    S24["2.4 CPU affinity"]
  end
  subgraph Wait["3. Other Wait"]
    S31["3.1 Run, Idle and Other Wait"]
    S32["3.2 Snapshots"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S31 ~~~ S32
  S11 -->|Usage below Run, more than Overlap and Hyper-Threading explain| TE(["Next object: ESXi CPU slow"])
  S11 -->|Run above 95%| TN(["Details: Does this VM need more vCPUs?"])
  S12 -->|all green, Windows VM| TW(["Next object: Windows is slow"])
  S12 -->|all green, Linux VM| TL(["Next object: Linux is slow"])
  S12 -->|a counter is not green| S121
  S12 -->|all green, wide VM or remote memory| Cause
  S121 -->|other VMs of the host affected| TE
  S121 -->|only VMs of the pool affected: Ready or Co-stop| TP
  S121 -->|own cause: Ready, Co-stop or Overlap| Cause
  S121 -->|own cause: Other Wait| Wait
  S21 -->|VM in a pool| TP(["Next object: Resource pool CPU slow"])
  S22 -->|busy: why the host is busy| TE
  S22 -->|busy: what this VM gets| S221["2.2.1 Share"]
  S22 -->|free| TP
  S221 -->|VM in a pool| TP
  S31 -->|any Run| S311["3.1.1 ESXi build"]
  S32 -->|snapshot| TS(["Details: VM Storage slow"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md" "Does this VM need more vCPUs?" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click TW "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click TL "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
  class TE,TN,TW,TL,TP,TS detail
```

## Checks

Steps such as 2.1 and 2.2 are independent: do them together.

Step 1.2.1 follows 1.2 only. Step 2.2.1 follows 2.2 only.

Do not reopen the flow that opened this one; return to it with the result.

### 1. Problem

Two types of problems. Do both.

1.1 Consumption (VirtualMachine).

- Read VM CPU Usage and VM CPU Run (the row `VirtualMachine/CPU Run`, VM CPU Net Run, 5-minute average) and compare them. See [`vsphere/technology/cpu/metrics/virtual-motherboard/run`](../metrics/virtual-motherboard/run.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/net-run`](../metrics/virtual-motherboard/net-run.md) and [`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../metrics/comparisons/consumption-metrics.md).
- If Latency Sensitivity is High or High with Hyperthreading, do not compare Usage with Run.
- If VM CPU Usage is below VM CPU Run by more than Overlap and Hyper-Threading explain, and the VM was busy, the vCPUs run slowly. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), step 1.2. See [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md).
- If VM CPU Run is above 95% (the row CPU Run of VM Performance (%)), the vCPUs are full. Finish step 1.2, then open → [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../decision-tree/vm-needs-more-vcpus.md).
- Low Run but one full guest vCPU: read [`vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity`](../metrics/virtual-motherboard/usage-disparity.md); more vCPUs do not help.
- Read N%L and NRMEM in esxtop while the VM is slow ([`vsphere/tools/esxtop/memory`](../../../tools/esxtop/memory.md), section NUMA). N%L below 100% or NRMEM above 0 shows remote memory: the vCPUs run slower with no wait.

1.2 Contention (VirtualMachine).

- Read the 20-second peaks of VM CPU Ready, VM CPU Co-stop and VM CPU Overlap. Compare them with the rows CPU Ready, CPU Co-Stop and CPU Overlap of VM Performance (%) in `catalog/thresholds-performance` (group VM contention, kb [`vsphere/object-types/vm/vm-performance`](../../../object-types/vm/vm-performance.md)).
- Read the 20-second peak of VM CPU Other Wait (VCF Operations: Peak Other Wait within collection cycle). Compare it with the row flow-vm-cpu-other-wait in `catalog/thresholds-performance`. VM Performance (%) has no row for it.
- If the Guest OS CPU queue flow opened this flow, no step opens the Windows or the Linux flow: return to it.
- If Ready, Co-stop and Overlap are green and Other Wait is not above its row, there is no issue at the VM level when step 1.1 found no loss of speed and no remote memory. End this flow, except for a wide VM (see its bullet). For a Windows VM, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md). For a Linux VM, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md).
- If Ready, Co-stop or Overlap is not green, or Other Wait is above its row, → step 1.2.1.
- Ready, Co-stop and Overlap have causes of their own: read its row in the table.
- If step 1.1 found remote memory and Ready, Co-stop and Overlap are green, → phase 2, step VM size and NUMA only.
- A wide VM has more vCPUs or more memory than one NUMA node. When Ready, Co-stop and Overlap are green, a wide VM still needs the VM size and NUMA check, because remote memory raises none of them: → phase 2, step VM size and NUMA only. If that step finds no cause and phase 3 does not apply, open the Windows or Linux flow.
- Other Wait is the time when a vCPU is blocked by something other than memory: disk IO, network IO, a vMotion or a snapshot. It shows no correlation with Ready or Co-stop: a VM can be blocked while the other three are green. See [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../metrics/virtual-motherboard/other-wait.md).
- See [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md) and [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../metrics/virtual-motherboard/overlap.md).

| Signal | Cause | Step |
|---|---|---|
| Ready, Max Limited above 0 | limit | 2.1 |
| Ready, Max Limited 0 | host, node, shares, affinity | 2.2 to 2.4 |
| Co-stop | sibling Ready, limit, size, snapshot | 2.1 to 2.3 |
| Overlap | VMkernel IO work | 2.2 |
| Only Latency high | clock, busy sibling thread | 1.1 |
| Only remote memory | NUMA | 2.3 |

1.2.1 Am I alone? (VirtualMachine).

- Do this step only when a counter of Contention is not green, or Other Wait is above its row.
- Read each such counter on the other VMs of the host, same period, and of the pool on every host.
- Leave out an idle VM: counter green and Run low. A high Other Wait is idle only on an affected build (step 3.1.1): [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../metrics/virtual-motherboard/other-wait.md), section Known issue.
- Not alone: several of those VMs show the same counter above its row.
- Affected VMs on the host, at least one outside this pool (no pool: any): → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md).
- Affected VMs only in the pool, Ready or Co-stop: → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md). For Overlap or Other Wait, take it as this VM's own: a pool has no known part.
- If the host or pool flow opened this flow, use its result and do not open it again.
- Own cause: this VM is alone (then what is special about it is likely the cause), no other VM is busy, it is clearly worse than the others, or the host or pool flow found no cause. Ready, Co-stop or Overlap leads → phase 2. Other Wait leads → phase 3. Alone does not clear the host or the pool.

### 2. Cause

Do this phase only when Am I alone? finds that the cause of Ready, Co-stop or Overlap is this VM's own, or when Contention shows all three green for a wide VM or a VM with remote memory. In the second case, do only VM size and NUMA. More than one cause can be true at the same time, so do all the steps.

2.1 Limit (VirtualMachine).

- Read Max Limited (%MLMTD in esxtop), the part of Ready that a limit holds back. Above 0, a limit of the VM or of a parent pool is the cause; at 0, no limit is. A limit can also raise Co-stop.
- If Max Limited was not kept, a VM CPU Usage (MHz) flat at or near the CPU Limit shows the limit ([`vsphere/technology/cpu/metrics/virtual-motherboard/usage`](../metrics/virtual-motherboard/usage.md)).
- Raising a limit works at once. A limit that fitted fewer vCPUs is too low after a resize.
- If the VM is in a resource pool, read the limits of its parent pools too, also when the VM has a limit of its own. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its limit check.

2.2 Host Thread Utilization (HostSystem).

- Find the host that ran the VM in the slow period. Read its ESXi CPU Thread Utilization and Core Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md)). Busy is the row flow-host-cpu-busy in `catalog/thresholds-performance`.

| Core Utilization | Thread Utilization | State |
|---|---|---|
| Up to 80% | Below 75% | free cores |
| Above 80% | Below 75% | slower, not Ready |
| Any | 75% or more | Ready from host |

- If the host is busy, it is the root cause: other VMs compete for CPU. To find why, open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), at phase 2, and return with the result. If Am I alone? already opened it, use that result. Then → step 2.2.1.
- If not busy, still read each NUMA node (ESXi CPU slow, step 3.1.2). With free threads on all nodes, see Limit, VM size and NUMA, and CPU affinity.
- If the host is not busy and the VM is in a resource pool, open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md). Leave out Share: shares act only on a busy host.
- If Overlap is not green, find the VM with the most IO (packets, IOPS, VM CPU System), open ESXi CPU slow, step 3.1.1, and move that VM or this one.

2.2.1 Share (VirtualMachine).

- Do this step only when Host Thread Utilization is busy, which is contention on the host: shares act only then. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares.
- Read the CPU shares of the VM per vCPU, and compare them only with its siblings under the same parent. For VMs in different pools, compare the pools. Read the reservations of the other VMs: shares divide only what the used reservations leave.
- If each vCPU of the VM has much smaller shares than its busy siblings, the shares are the cause. Raise them, or set a reservation for an important VM. Both work at once and take CPU from the others.
- The vCPUs of a VM divide the shares of the VM. Default shares increase with the vCPU count, so every vCPU gets the same runtime. Shares that a person set keep their number after a resize.
- An IO-heavy VM with low VM CPU Run can use up its shares and have VM CPU Ready. See [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU.
- If the VM is in a resource pool, compare the shares of the pool with its sibling pools. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its shares check.

2.3 VM size and NUMA (VirtualMachine).

- Two checks. Width (wait): a VM larger than one L3 domain with Ready, Co-stop or Overlap, also on a free host. Distance (speed): remote memory from step 1.1, any VM size. See [`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md), section L3 domain, and [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md).
- Count threads: compare the vCPU count with the physical threads of one domain of the host, and with the physical threads of one NUMA node. Compare the memory of the VM with the memory of that node. See [`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md), section VM categories, and [`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md).
- Above the vCPU threads of one node or its memory, the VM is wide or reads remote memory. Above one L3 domain and inside one node, it only shares less cache. Use fewer vCPUs, or a size within one NUMA node, after the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../decision-tree/oversized-vm-downsizing.md), or rebuild the layout for the host.
- For remote memory, read NMIG, the count of NUMA moves, beside N%L and NRMEM. Take two samples to tell a steady placement from a migration.
- For a wide VM, read the layout that the guest sees, also when N%L is at 100%. See [`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md). CPU Hot Add deactivates vNUMA, unless `numa.allowHotadd` is TRUE on virtual hardware 20 or later. A vMotion does not change the layout. A layout that was built for larger nodes stays until the next power cycle.
- Read the settings that change the placement: `numa.vcpu.maxPerMachineNode` and `numa.nodeAffinity`. See [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md).
- If size does not explain Co-stop, do step 2.4 of the flow [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../storage/troubleshooting/vm-storage-slow.md).
- Fewer vCPUs need a power-off.

2.4 CPU affinity (VirtualMachine).

- Read Scheduling Affinity in the CPU settings of the VM. See [`vsphere/technology/cpu/configuration/cpu-affinity`](../configuration/cpu-affinity.md).
- If it is empty, this setting is not the cause.
- If it has a list, the affinity is the cause only when the listed processors, or the node of `numa.nodeAffinity`, are busy while others have idle time. A list needs at least one processor more than the VM has vCPUs.
- Remove the affinity. A longer list still keeps the VM out of NUMA management, and after a vMotion the list can point to other processors.
- Affinity also blocks the reservation and the shares, and takes the VM out of NUMA management.

### 3. Other Wait

Do this phase only when Am I alone? (step 1.2.1) finds that the cause of Other Wait is this VM's own. It runs beside phase 2 when Ready, Co-stop or Overlap is its own too. Steps 3.1 and 3.2 are independent: do them together. Step 3.1.1 follows 3.1 only.

3.1 Run, Idle and Other Wait (VirtualMachine).

- Read VM CPU Run, VM CPU Idle and VM CPU Other Wait of the slow period as 5-minute averages. See [`vsphere/technology/cpu/metrics/virtual-motherboard/idle`](../metrics/virtual-motherboard/idle.md).
- See [`vcf-operations/features/peak-20-second-metrics`](../../../../vcf-operations/features/peak-20-second-metrics.md), section Limitations.
- No source gives a number for a low Run. The states of a vCPU add up to 100%, so Idle and Other Wait together are 100% minus Run, Ready, Co-stop and Swap Wait.
- At any Run, → step 3.1.1: a low Run does not tell an idle VM from a blocked one, and a VM that runs half of the time can have its halted half booked as Other Wait.
- Step 3.2 looks for the cause of a wait that is real.

3.1.1 ESXi build (VirtualMachine, HostSystem).

- Do this step only when Run, Idle and Other Wait (step 3.1) is done, which is every time phase 3 runs, at any Run.
- Read the ESXi build of the host that ran the VM. Compare it with the affected builds: ESXi 7.0 Update 2 and later, before ESXi 8.0 Update 3j (Broadcom KB 338438, legacy 85393). See [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../metrics/virtual-motherboard/other-wait.md), section Known issue.
- If the build is not affected, the wait is real, whatever Run shows.
- If the build is affected and Run is low, ESXi counts idle time as Other Wait, and the value is no evidence of a wait. Read Other Wait as clear in step 1.2: if Ready, Co-stop and Overlap are green too, there is no issue at the VM level, so continue with the Guest OS flow that step 1.2 names; if one of them is not green, continue with phase 2. An update to ESXi 8.0 Update 3j or later removes the wrong value.
- If the build is affected and Run is not low, the value mixes a real wait with idle time counted wrongly, so the size of the real wait is unknown. Look for a snapshot or a vMotion in the slow period. Do not say that the VM is blocked. This is a judgement: the knowledge base describes idle VMs on an affected build, and the case has not been seen in the field.
- If the host runs ESXi 9, no affected build is documented here. Do not clear the VM on this step.

3.2 Snapshots (VirtualMachine).

- Look for snapshots on the VM, and for a snapshot that a backup left behind. Do step 2.4 of the flow → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../storage/troubleshooting/vm-storage-slow.md): a snapshot is read in the storage flow.
- If the VM has a snapshot, it is the likely cause of Other Wait. Remove it, then read Other Wait again. Removal can take hours: check that no backup uses it, and do it in a quiet hour. See [`vsphere/technology/storage/concepts/snapshot-impact`](../../storage/concepts/snapshot-impact.md).
- If the wait is real, and Other Wait stays high or the VM has no snapshot, do these actions:
  - vMotion the VM.
  - Update ESXi (including the physical device drivers), the virtual hardware and VMware Tools (the virtual device drivers) to the latest build.
  - If Other Wait is still high, open a support request with Broadcom.

Return to the parent flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../../object-types/vm/troubleshooting/vm-slow.md), the VM slow flow. Continue there at Known bugs, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- vsphere/technology/cpu/metrics/virtual-motherboard/idle
- vcf-operations/features/peak-20-second-metrics
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/technology/storage/troubleshooting/vm-storage-slow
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
- vsphere/technology/cpu/metrics/virtual-motherboard/run
- vsphere/technology/cpu/metrics/virtual-motherboard/net-run
- vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity
- vsphere/technology/cpu/metrics/comparisons/consumption-metrics
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow
- guest-os/system/troubleshooting/ms-windows-slow
- guest-os/system/troubleshooting/linux-os-slow
related:
- vsphere/technology/cpu/metrics/virtual-motherboard/wait
- sp5-framework/performance/performance-management
- vsphere/object-types/vm/vm-alerts
source:
  document: Knowledge base
  path: 'CPU > VM > Contention Metrics > Latency; CPU > VM > Wait Metrics > Other Wait; Broadcom KB 338438 (legacy 85393), Symptoms, Cause, Resolution; project/sources/technology-slow-flows.md > CPU: open points of the four existing flows'
corrections: []
review_notes:
- 'To check: ESXi 9 in Broadcom KB 338438 (https://knowledge.broadcom.com/external/article/338438) and in KB 435899, a similar rise of %VMWAIT on ESXi 8.0 (https://knowledge.broadcom.com/external/article/435899). Both were read only as a search summary, which names no fixed build and no ESXi 9 build.'
- 'To check: Co-stop causes in vsphere/technology/cpu/metrics/virtual-motherboard/co-stop: it lists snapshots (Broadcom KB 2000058, not found); Broadcom KB 304570 is the current source for snapshots (https://knowledge.broadcom.com/external/article/304570); the author reads a snapshot as extra disk reads, and Broadcom KB 327867 describes a vCPU blocked on a storage call while its siblings sit in Co-stop.'
status: draft
```

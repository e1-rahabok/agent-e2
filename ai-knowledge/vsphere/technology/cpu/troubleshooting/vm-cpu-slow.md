# VM CPU slow

## Symptom

- VM CPU Contention (VCF Operations) or CPU Latency (vCenter, esxtop %LAT_C) is high, the CPU rows of VM Performance (%) are yellow or worse, or the VM CPU contention alert fired.
- VM CPU Other Wait is high (phase 4). The metrics above can stay low then: VM CPU Contention counts Other Wait only below 1%, and CPU Latency never counts it.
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
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Limit"]
    S32["3.2 Host Thread Utilization"]
    S33["3.3 VM size and NUMA"]
    S34["3.4 CPU affinity"]
  end
  subgraph Wait["4. Other Wait"]
    S41["4.1 Run, Idle and Other Wait"]
    S42["4.2 Snapshots"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S41 ~~~ S42
  S11 -->|Usage below Run, more than Overlap and Hyper-Threading explain| TE(["Next object: ESXi CPU slow"])
  S11 -->|Usage below Run: the speed effect of the host| Alone
  S11 -->|Run above 95%| TN(["Details: Does this VM need more vCPUs?"])
  S12 -->|all green, Windows VM| TW(["Next object: Windows is slow"])
  S12 -->|all green, Linux VM| TL(["Next object: Linux is slow"])
  S12 -->|a counter is not green| Alone
  S12 -->|all green, wide VM or remote memory| Cause
  S21 -->|other VMs of the host affected| TE
  S21 -->|only VMs of the pool affected: Ready or Co-stop| TP
  S21 -->|own cause: Ready, Co-stop or Overlap| Cause
  S21 -->|own cause: Other Wait| Wait
  S31 -->|VM in a pool| TP(["Next object: Resource pool CPU slow"])
  S32 -->|busy: why the host is busy| TE
  S32 -->|busy: what this VM gets| S321["3.2.1 Share"]
  S32 -->|free| TP
  S321 -->|VM in a pool| TP
  S41 -->|any Run| S411["4.1.1 ESXi build"]
  S42 -->|snapshot| TS(["Details: VM Storage slow"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/esxi-cpu-slow.md" "ESXi CPU slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus.md" "Does this VM need more vCPUs?" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow.md" "Resource pool CPU slow" _blank
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click TW "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click TL "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
  class TE,TN,TW,TL,TP,TS detail
```

## Checks

Steps such as 3.1 and 3.2 are independent: do them together.

Step 3.2.1 follows 3.2 only.

Do not reopen the flow that opened this one; return to it with the result.

### 1. Problem

Two types of problems. Do both.

1.1 Consumption (VirtualMachine).

- Read VM CPU Usage and VM CPU Run (the row `VirtualMachine/CPU Run`, VM CPU Net Run, 5-minute average) and compare them. See [`vsphere/technology/cpu/metrics/virtual-motherboard/run`](../metrics/virtual-motherboard/run.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/net-run`](../metrics/virtual-motherboard/net-run.md) and [`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../metrics/comparisons/consumption-metrics.md).
- If Latency Sensitivity is High or High with Hyperthreading, do not compare Usage with Run.
- If VM CPU Usage is below VM CPU Run by more than Overlap and Hyper-Threading explain, and the VM was busy, the vCPUs run slowly. Open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), step 1.2, and → phase 2. See [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md).
- If VM CPU Run is above 95% (the row CPU Run of VM Performance (%)), the vCPUs are full. Finish step 1.2, then open → [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../decision-tree/vm-needs-more-vcpus.md).
- Low Run but one full guest vCPU: read [`vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity`](../metrics/virtual-motherboard/usage-disparity.md); more vCPUs do not help.
- Read N%L and NRMEM in esxtop while the VM is slow ([`vsphere/tools/esxtop/memory`](../../../tools/esxtop/memory.md), section NUMA). N%L below 100% or NRMEM above 0 shows remote memory: the vCPUs run slower with no wait.

1.2 Contention (VirtualMachine).

- Read the 20-second peaks of VM CPU Ready, VM CPU Co-stop and VM CPU Overlap. Compare them with the rows CPU Ready, CPU Co-Stop and CPU Overlap of VM Performance (%) in `catalog/thresholds-performance` (group VM contention, kb [`vsphere/object-types/vm/vm-performance`](../../../object-types/vm/vm-performance.md)).
- Read the 20-second peak of VM CPU Other Wait (VCF Operations: Peak Other Wait within collection cycle). Compare it with the row flow-vm-cpu-other-wait in `catalog/thresholds-performance`. VM Performance (%) has no row for it.
- If the Guest OS CPU queue flow opened this flow, no step opens the Windows or the Linux flow: return to it.
- If Ready, Co-stop and Overlap are green and Other Wait is not above its row, there is no issue at the VM level when step 1.1 found no loss of speed and no remote memory. End this flow, except for a wide VM (see its bullet). For a Windows VM, open the flow → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md). For a Linux VM, open the flow → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md).
- If Ready, Co-stop or Overlap is not green, or Other Wait is above its row, → phase 2.
- Ready, Co-stop and Overlap have causes of their own: read its row in the table.
- If step 1.1 found remote memory and Ready, Co-stop and Overlap are green, → phase 3, step VM size and NUMA only.
- A wide VM has more vCPUs or more memory than one NUMA node. When Ready, Co-stop and Overlap are green, a wide VM still needs the VM size and NUMA check, because remote memory raises none of them: → phase 3, step VM size and NUMA only. If that step finds no cause and phase 4 does not apply, open the Windows or Linux flow.
- Other Wait is the time when a vCPU is blocked by something other than memory: disk IO, network IO, a vMotion or a snapshot. It shows no correlation with Ready or Co-stop: a VM can be blocked while the other three are green. See [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../metrics/virtual-motherboard/other-wait.md).
- See [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../metrics/virtual-motherboard/co-stop.md) and [`vsphere/technology/cpu/metrics/virtual-motherboard/overlap`](../metrics/virtual-motherboard/overlap.md).

| Signal | Cause | Step |
|---|---|---|
| Ready, Max Limited above 0 | limit | 3.1 |
| Ready, Max Limited 0 | host, node, shares, affinity | 3.2 to 3.4 |
| Co-stop | sibling Ready, limit, size, snapshot | 3.1 to 3.3 |
| Overlap | VMkernel IO work | 3.2 |
| Only Latency high | clock, busy sibling thread | 1.1 |
| Only remote memory | NUMA | 3.3 |

### 2. Am I alone?

Do this phase only when Consumption (step 1.1) finds Usage below Run, or Contention (step 1.2) finds a counter that is not green. Run above 95%, a wide VM and remote memory do not lead here: a host or a pool never raises them.

2.1 Am I alone? (VirtualMachine).

- Read each finding that led here (Usage below Run; Ready, Co-stop, Overlap or Other Wait not green) on the other VMs of the host, and of the pool on every host, apart: same period, same row. The pool counts only for Ready and Co-stop: it has no known part in the others.
- Leave out an idle VM: counter green and Run low. A blocked VM has low Run, so it counts. A high Other Wait is idle only on an affected build (step 4.1.1).
- Place the VMs on the levels of the row. More than half of more than five above the first level: most VMs. Below that, a group needs an excess over the background of a normal day (no background: two or more above most others; in a large set the concentration decides), one host, pool or setting in common, and one window of the slow period. A share alone is no group. Up to five VMs: a small set, say so.
- Not alone (a group on the host, most VMs, or an outlier above the median of the group): → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md). A group only in one pool, Ready or Co-stop: → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md). A weak group or an outlier: the own cause runs too; most VMs: only when that flow finds none.
- A group with a setting in common (limit, shares, size, affinity, or the ESXi build for Other Wait) and no host or pool: no flow opens. Do phase 3 (Other Wait: 4) and read that setting on the affected VMs too.
- If the host or pool flow opened this flow, or step 1.1 opened the host flow (it stays open whatever this step finds), use its result and do not open it again.
- Own cause (alone, no group, or the flow found none that explains this VM): Ready, Co-stop or Overlap leads → phase 3. Other Wait leads → phase 4. Alone does not clear the host or the pool.

### 3. Cause

Do this phase only when Am I alone? finds that the cause of Ready, Co-stop or Overlap is this VM's own, or when step 3.1 of [`vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster`](../../../object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster.md) opened this flow (it asked already), or when Contention shows all three green for a wide VM or a VM with remote memory. In the third case, do only VM size and NUMA. More than one cause can be true at the same time, so do all the steps.

3.1 Limit (VirtualMachine).

- Read Max Limited (%MLMTD in esxtop), the part of Ready that a limit holds back. Above 0, a limit of the VM or of a parent pool is the cause; at 0, no limit is. A limit can also raise Co-stop.
- If Max Limited was not kept, a VM CPU Usage (MHz) flat at or near the CPU Limit shows the limit ([`vsphere/technology/cpu/metrics/virtual-motherboard/usage`](../metrics/virtual-motherboard/usage.md)).
- Raising a limit works at once. A limit that fitted fewer vCPUs is too low after a resize.
- If the VM is in a resource pool, read the limits of its parent pools too, also when the VM has a limit of its own. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its limit check.

3.2 Host Thread Utilization (HostSystem).

- Find the host that ran the VM in the slow period. Read its ESXi CPU Thread Utilization and Core Utilization ([`vsphere/technology/cpu/metrics/host/utilization`](../metrics/host/utilization.md)). Busy is the row flow-host-cpu-busy in `catalog/thresholds-performance`.

| Core Utilization | Thread Utilization | State |
|---|---|---|
| Up to 80% | Below 75% | free cores |
| Above 80% | Below 75% | slower, not Ready |
| Any | 75% or more | Ready from host |

- If the host is busy, it is the root cause: other VMs compete for CPU. To find why, open the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](esxi-cpu-slow.md), at phase 2, and return with the result. If Am I alone? already opened it, use that result. Then → step 3.2.1.
- If not busy, still read each NUMA node (ESXi CPU slow, step 3.1.2). With free threads on all nodes, see Limit, VM size and NUMA, and CPU affinity.
- If the host is not busy and the VM is in a resource pool, open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md). Leave out Share: shares act only on a busy host.
- If Overlap is not green, find the VM with the most IO (packets, IOPS, VM CPU System), open ESXi CPU slow, step 3.1.1, and move that VM or this one.

3.2.1 Share (VirtualMachine).

- Do this step only when Host Thread Utilization is busy, which is contention on the host: shares act only then. See [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Shares.
- Read the CPU shares of the VM per vCPU, and compare them only with its siblings under the same parent. For VMs in different pools, compare the pools. Read the reservations of the other VMs: shares divide only what the used reservations leave.
- If each vCPU of the VM has much smaller shares than its busy siblings, the shares are the cause. Raise them, or set a reservation for an important VM. Both work at once and take CPU from the others.
- The vCPUs of a VM divide the shares of the VM. Default shares increase with the vCPU count, so every vCPU gets the same runtime. Shares that a person set keep their number after a resize.
- An IO-heavy VM with low VM CPU Run can use up its shares and have VM CPU Ready. See [`sp5-framework/performance/noisy-neighbour`](../../../../sp5-framework/performance/noisy-neighbour.md), section CPU.
- If the VM is in a resource pool, compare the shares of the pool with its sibling pools. Open the flow → [`vsphere/technology/cpu/troubleshooting/resource-pool-cpu-slow`](resource-pool-cpu-slow.md) and do its shares check.

3.3 VM size and NUMA (VirtualMachine).

- Two checks. Width (wait): a VM larger than one L3 domain with Ready, Co-stop or Overlap, also on a free host. Distance (speed): remote memory from step 1.1, any VM size. See [`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md), section L3 domain, and [`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md).
- Count threads: compare the vCPU count with the physical threads of one domain of the host, and with the physical threads of one NUMA node. Compare the memory of the VM with the memory of that node. See [`vsphere/technology/cpu/concepts/numa`](../concepts/numa.md), section VM categories, and [`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md).
- Above the vCPU threads of one node or its memory, the VM is wide or reads remote memory. Above one L3 domain and inside one node, it only shares less cache. Use fewer vCPUs, or a size within one NUMA node, after the usage check of [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](../decision-tree/oversized-vm-downsizing.md), or rebuild the layout for the host.
- For remote memory, read NMIG, the count of NUMA moves, beside N%L and NRMEM. Take two samples to tell a steady placement from a migration.
- For a wide VM, read the layout that the guest sees, also when N%L is at 100%. See [`vsphere/technology/cpu/concepts/virtual-numa`](../concepts/virtual-numa.md). CPU Hot Add deactivates vNUMA, unless `numa.allowHotadd` is TRUE on virtual hardware 20 or later. A vMotion does not change the layout. A layout that was built for larger nodes stays until the next power cycle.
- Read the settings that change the placement: `numa.vcpu.maxPerMachineNode` and `numa.nodeAffinity`. See [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md).
- If size does not explain Co-stop, do step 2.4 of the flow [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../storage/troubleshooting/vm-storage-slow.md).
- Fewer vCPUs need a power-off.

3.4 CPU affinity (VirtualMachine).

- Read Scheduling Affinity in the CPU settings of the VM. See [`vsphere/technology/cpu/configuration/cpu-affinity`](../configuration/cpu-affinity.md).
- If it is empty, this setting is not the cause.
- If it has a list, the affinity is the cause only when the listed processors, or the node of `numa.nodeAffinity`, are busy while others have idle time. A list needs at least one processor more than the VM has vCPUs.
- Remove the affinity. A longer list still keeps the VM out of NUMA management, and after a vMotion the list can point to other processors.
- Affinity also blocks the reservation and the shares, and takes the VM out of NUMA management.

### 4. Other Wait

Do this phase only when Am I alone? (step 2.1) finds that the cause of Other Wait is this VM's own. It runs beside phase 3 when Ready, Co-stop or Overlap is its own too. Steps 4.1 and 4.2 are independent: do them together. Step 4.1.1 follows 4.1 only.

4.1 Run, Idle and Other Wait (VirtualMachine).

- Read VM CPU Run, VM CPU Idle and VM CPU Other Wait of the slow period as 5-minute averages. See [`vsphere/technology/cpu/metrics/virtual-motherboard/idle`](../metrics/virtual-motherboard/idle.md).
- See [`vcf-operations/features/peak-20-second-metrics`](../../../../vcf-operations/features/peak-20-second-metrics.md), section Limitations.
- No source gives a number for a low Run. The states of a vCPU add up to 100%, so Idle and Other Wait together are 100% minus Run, Ready, Co-stop and Swap Wait.
- At any Run, → step 4.1.1. A real wait: step 4.2.

4.1.1 ESXi build (VirtualMachine, HostSystem).

- Do this step only when Run, Idle and Other Wait (step 4.1) is done, which is every time phase 4 runs, at any Run.
- Read the ESXi build of the host that ran the VM. Compare it with the affected builds: ESXi 7.0 Update 2 and later, before ESXi 8.0 Update 3j (Broadcom KB 338438, legacy 85393). See [`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../metrics/virtual-motherboard/other-wait.md), section Known issue.
- If the build is not affected, the wait is real, whatever Run shows.
- If the build is affected and Run is low, ESXi counts idle time as Other Wait: no evidence of a wait. Read Other Wait as clear in step 1.2: if Ready, Co-stop and Overlap are green too, continue with the Guest OS flow that step 1.2 names; if not, continue with phase 3.
- If the build is affected and Run is not low, the value mixes a real wait with idle time, so the size of the real wait is unknown. Look for a snapshot or a vMotion in the period. Do not say the VM is blocked. This is a judgement.
- If the host runs ESXi 9, no affected build is documented here. Do not clear the VM on this step.

4.2 Snapshots (VirtualMachine).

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

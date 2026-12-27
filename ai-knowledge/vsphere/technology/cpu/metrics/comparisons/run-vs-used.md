# VM CPU Run and Used differ

## The reading
- VM CPU Run and Used differ by a wide margin, and someone asks whether the VM needs more vCPUs.
- Run is time only; Used also moves with frequency, Hyper-Threading and work done for the VM ([`vsphere/technology/cpu/metrics/virtual-motherboard/run`](../virtual-motherboard/run.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/used`](../virtual-motherboard/used.md)).
- Whether the VM needs more vCPUs is a capacity question: [`vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus`](../../decision-tree/vm-needs-more-vcpus.md).

## Causes of the gap
1. System (ms) and Overlap (ms) (VirtualMachine): work charged to the VM moves Used away from Run without any hardware effect ([`vsphere/technology/cpu/metrics/virtual-motherboard/system`](../virtual-motherboard/system.md)).
2. Frequency of the host (HostSystem): the host power management policy and the actual frequency (esxtop %A/MPERF) ([`vsphere/technology/cpu/concepts/power-states`](../../concepts/power-states.md)). The host check is step 1.2 of the flow → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../troubleshooting/esxi-cpu-slow.md).
3. Hyper-Threading (HostSystem): whether sibling threads are busy ([`vsphere/technology/cpu/concepts/hyper-threading`](../../concepts/hyper-threading.md)).

- A VM that waits (Ready, Co-stop, Overlap or Other Wait high) has a different problem, with its own flow: [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../troubleshooting/vm-cpu-slow.md).
- System and Overlap come first because they explain Used above Run with no hardware effect. Frequency comes before Hyper-Threading because power management is a setting that can be checked and changed; a busy sibling depends on the other VMs.

## Interpretation
| Pattern | Meaning | Next step |
|---|---|---|
| Used higher than Run | Turbo raises Used. System, VMX, MKS and Helper add to VM-level Used. | Check frequency and System. |
| Used lower than Run, little System and Overlap | Power saving and Hyper-Threading lower Used. | Do not add vCPUs. Check power management and SMT. |
| Used far below Run, Run far from 100%, the team asks for speed | Power saving plus SMT. | More vCPUs is the wrong answer: each vCPU runs slower; it is not short of run time. |
| Example: 1-vCPU VM, 2.095 GHz host, 2 GHz limit | Demand and Usage flat around 1.96 GHz (about 94%). Used about 18,600 ms (93%). Run much lower: Used 41% higher than Run. | Cause: CPU frequency. The VM ran above nominal clock speed because of Turbo Boost. Used grows with frequency; Run is time only. |

## Misconceptions
- "Used is far below Run, so the VM needs more vCPUs" → power saving and Hyper-Threading lower Used; more vCPUs do not change either.
- "CPU Used or Usage is high, so add vCPUs" → read Run first. Turbo raises Used and Usage above Run, and adding vCPUs does not change the frequency; a vCPU shortage shows in Run and the Guest OS run queue.

## Metadata
```yaml
id: vsphere/technology/cpu/metrics/comparisons/run-vs-used
retriever_guide: metric-meaning
scope: vsphere
technology:
- cpu
pillar:
- performance
- capacity
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
metric_class: consumption
internal_derive:
- vsphere/technology/cpu/metrics/virtual-motherboard/run
- vsphere/technology/cpu/metrics/virtual-motherboard/used
- vsphere/technology/cpu/metrics/virtual-motherboard/system
- vsphere/technology/cpu/concepts/power-states
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
same_name: []
same_meaning: []
related:
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/technology/cpu/metrics/virtual-motherboard/demand
- vsphere/technology/cpu/metrics/comparisons/consumption-metrics
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: CPU > VM > When Run is lower than Used; When Run is higher than Used
corrections: []
review_notes: []
status: draft
```

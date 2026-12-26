# VM CPU Run and Used differ

## Symptom
- VM CPU Run and Used differ by a wide margin, and someone asks whether the VM needs more vCPUs.
- Run is time only; Used also moves with frequency, Hyper-Threading and work done for the VM ([`vsphere/technology/cpu/metrics/virtual-motherboard/run`](../metrics/virtual-motherboard/run.md), [`vsphere/technology/cpu/metrics/virtual-motherboard/used`](../metrics/virtual-motherboard/used.md)).

## Flow
```mermaid
flowchart TD
  S1[1. Ready, Co-stop, Overlap or Other Wait high?] -->|yes| E1[VM CPU slow]
  S1 -->|no| S2[2. System and Overlap ms]
  S2 --> S3[3. Power management and frequency]
  S3 --> S4[4. Sibling threads busy?]
  S4 --> E4[Frequency, Hyper-Threading or System: not vCPU count]
  click E1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
```

## Checks, in order
1. Contention (VirtualMachine): Ready, Co-stop, Overlap and Other Wait. Any of them high → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](vm-cpu-slow.md). Low → step 2.
2. System (ms) and Overlap (ms) (VirtualMachine): they move Used away from Run ([`vsphere/technology/cpu/metrics/virtual-motherboard/system`](../metrics/virtual-motherboard/system.md)). → step 3.
3. Configuration, host (HostSystem). The host power management policy and the actual frequency (esxtop %A/MPERF) ([`vsphere/technology/cpu/concepts/power-states`](../concepts/power-states.md)). → step 4.
4. Hyper-Threading (HostSystem). Whether sibling threads are busy ([`vsphere/technology/cpu/concepts/hyper-threading`](../concepts/hyper-threading.md)).

## Order rationale
- Contention first: a VM that waits has a different problem, with its own flow.
- System and Overlap next: work charged to the VM explains Used above Run without any hardware effect.
- Frequency before Hyper-Threading: power management is a setting that can be checked and changed; a busy sibling depends on the other VMs.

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
id: vsphere/technology/cpu/troubleshooting/run-vs-used-gap
retriever_guide: troubleshooting
up_front: 'CPU Used or Usage is high, so add vCPUs'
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
internal_derive:
- vsphere/technology/cpu/metrics/virtual-motherboard/run
- vsphere/technology/cpu/metrics/virtual-motherboard/used
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/cpu/metrics/virtual-motherboard/system
- vsphere/technology/cpu/concepts/power-states
- vsphere/technology/cpu/concepts/hyper-threading
related:
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/technology/cpu/metrics/virtual-motherboard/demand
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: CPU > VM > When Run is lower than Used; When Run is higher than Used
corrections: []
review_notes:
- 'To check: the title. A symptom sub-flow of VM CPU slow (Run and Used differ). Not renamed on 2026-12-22: VM CPU slow is taken by the flow it hands off from.'
status: draft
```

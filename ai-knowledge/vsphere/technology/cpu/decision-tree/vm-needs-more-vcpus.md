# Does this VM need more vCPUs?

## Question
- Should this VM get more vCPUs, when its owner or application team asks for them?
- The answer is add or keep, with the reading that shows it.
- An operational question, answered by a decision tree. The VM health check reads it in its capacity step ([`vsphere/object-types/vm/vm-health-check`](../../../object-types/vm/vm-health-check.md)). The opposite question, a large VM that may give vCPUs back, is [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](oversized-vm-downsizing.md).

```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S1[1. Run against Usage] -->|Run near full or not| S2[2. Contention]
  S2 -->|Ready, Co-stop, Overlap or Other Wait high| E2(["Details: VM CPU slow"])
  S2 -->|all green, Run not near full| E1[Keep: the vCPUs are not full]
  S2 -->|all green, Run near full| S3[3. Guest OS: Run Queue]
  S3 -->|queue low| E3[Keep: the vCPUs are not short]
  S3 -->|queue high, every vCPU busy| E4[Add vCPUs]
  click E2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  class E2 detail
```

## Checks, in order
If a value is not given, name it, where a person reads it, and what it decides. Do not give a verdict that depends on it.
1. Run against Usage (VirtualMachine). Read VM CPU Run, the time the vCPUs ran, and VM CPU Usage over a long window. Run is time only; Usage and Used also move with frequency, Hyper-Threading and System time, so a high Usage does not show that the vCPUs are full ([`vsphere/technology/cpu/metrics/virtual-motherboard/run`](../metrics/virtual-motherboard/run.md), [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md)).
   - With Latency Sensitivity High, Run reads 100% on an idle VM. Ask the admin of the Guest OS for the busy time in the guest.
   - Run is the average of the vCPUs: read Usage Disparity for one full vCPU. Work that is not parallel keeps the answer at no.
   - Run is not near full (the row CPU Run of VM Performance (%) is green) → more vCPUs do not help. Power saving and Hyper-Threading lower Used: each vCPU runs slower. If Usage is far below Run, the cause is the speed of the host: [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../troubleshooting/esxi-cpu-slow.md), step 1.2. A waiting vCPU also does not run, so → step 2 before the verdict.
   - Run is near full (above 95%) → step 2.
2. Contention (VirtualMachine): 20-second peaks of Ready, Co-stop, Overlap and Other Wait. On an affected ESXi build, Other Wait is no evidence (step 4.1.1 of VM CPU slow). Any of them high → the VM waits, so a size change is not the first step. Open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../troubleshooting/vm-cpu-slow.md). All green → keep when Run is not near full, else → step 3.
3. Guest OS (the Guest OS layer): CPU Run Queue per vCPU, and Context Switch ([`guest-os/cpu/metrics/run-queue`](../../../../guest-os/cpu/metrics/run-queue.md), [`guest-os/cpu/metrics/context-switch`](../../../../guest-os/cpu/metrics/context-switch.md)). Read the queue against the KPI levels of the Guest OS.
   - Queue high (above the KPI levels) and every vCPU busy → add. Threads wait for a vCPU inside the guest, and the host does not hold the VM back. A high queue on one full vCPU is no reason to add.
   - Queue low → keep. The VM runs as fast as it can; more vCPUs add context switching.

## Verdicts
- Keep, Run not near full → the owner asks for speed, and the VM has idle vCPU time: more vCPUs is the wrong answer.
- Keep, the VM waits → give the result and the advice of the flow of step 2 first. Do not recommend more vCPUs.
- Add → advise the VMware admin to add vCPUs. The new size must fit one NUMA node of the smallest host of the cluster, in vCPUs and memory, or the VM becomes wide. CPU Hot Add must be on before, and by default it gives the guest one NUMA node; without it the VM needs a power-off. Ask the VMware admin for Ready, Co-stop and the queue in the same busy hours before and after ([`guest-os/cpu/metrics/run-queue`](../../../../guest-os/cpu/metrics/run-queue.md), section After a change of the vCPU count).

## Misconceptions
- "CPU Used or Usage is high, so add vCPUs" → read Run first. Turbo raises Used and Usage above Run; a vCPU shortage shows in Run and the Guest OS run queue.

## Metadata
```yaml
id: vsphere/technology/cpu/decision-tree/vm-needs-more-vcpus
retriever_guide: decision-tree
up_front: 'CPU Used or Usage is high, so add vCPUs'
scope: vsphere
technology:
- cpu
pillar:
- capacity
- performance
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
internal_derive:
- vsphere/technology/cpu/metrics/virtual-motherboard/run
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/cpu/troubleshooting/esxi-cpu-slow
- guest-os/cpu/metrics/run-queue
related:
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
- vsphere/technology/cpu/metrics/virtual-motherboard/used
- guest-os/cpu/metrics/context-switch
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
  path: CPU > VM > When Run is lower than Used; When Run is higher than Used
corrections: []
review_notes: []
status: draft
```

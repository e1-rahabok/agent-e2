# Does this VM need more vCPUs?

## Question
- Should this VM get more vCPUs, when its owner or application team asks for them?
- The answer is add or keep, with the reading that shows it.
- An operational question, answered by a decision tree; not a health check. The VM health check reads it in its capacity step ([`vsphere/object-types/vm/vm-health-check`](../../../object-types/vm/vm-health-check.md)). The opposite question, a large VM that may give vCPUs back, is [`vsphere/technology/cpu/decision-tree/oversized-vm-downsizing`](oversized-vm-downsizing.md).

```mermaid
flowchart TD
  S1[1. Run against Usage] -->|Run not near full| E1[Keep: the vCPUs are not full]
  S1 -->|Run near full| S2[2. Contention]
  S2 -->|Ready, Co-stop, Overlap or Other Wait high| E2[VM CPU slow]
  S2 -->|all green| S3[3. Guest OS: Run Queue]
  S3 -->|queue low| E3[Keep: the vCPUs are not short]
  S3 -->|queue high| E4[Add vCPUs]
  click E2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
```

## Checks, in order
1. Run against Usage (VirtualMachine). Read VM CPU Run, the time the vCPUs ran, and VM CPU Usage over a long window. Run is time only; Usage and Used also move with frequency, Hyper-Threading and System time, so a high Usage does not show that the vCPUs are full ([`vsphere/technology/cpu/metrics/virtual-motherboard/run`](../metrics/virtual-motherboard/run.md), [`vsphere/technology/cpu/metrics/comparisons/run-vs-used`](../metrics/comparisons/run-vs-used.md)).
   - Run is not near full (the row CPU Run of VM Performance (%) is green) → keep. The VM is not short of run time, and more vCPUs do not change the clock speed. If Usage is far below Run, the cause is the speed of the host: [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../troubleshooting/esxi-cpu-slow.md), step 1.2.
   - Run is near full (above 95%) → step 2.
2. Contention (VirtualMachine): Ready, Co-stop, Overlap and Other Wait. Any of them high → the VM waits, so a size change is not the first step: open the flow → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../troubleshooting/vm-cpu-slow.md). All green → step 3.
3. Guest OS (the Guest OS layer): CPU Run Queue per vCPU, and Context Switch ([`guest-os/cpu/metrics/run-queue`](../../../../guest-os/cpu/metrics/run-queue.md), [`guest-os/cpu/metrics/context-switch`](../../../../guest-os/cpu/metrics/context-switch.md)). Read the queue against the KPI levels of the Guest OS.
   - Queue high → add vCPUs.
   - Queue low → keep. The VM runs as fast as it can; more vCPUs add context switching.

## Interpretation
- Add: Run near full, no contention and a queue above the KPI levels. Threads wait for a vCPU inside the guest, and the host does not hold the VM back.
- Keep, Run not near full: the owner asks for speed, and the VM has idle vCPU time. Power saving and Hyper-Threading lower Used; each vCPU runs slower, and the VM is not short of run time. More vCPUs is the wrong answer ([`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../troubleshooting/esxi-cpu-slow.md)).
- Keep, contention high: more vCPUs make co-scheduling harder and can raise Ready and Co-stop.
- After an add, compare the same busy hours before and after, with Ready, Co-stop and the queue ([`guest-os/cpu/metrics/run-queue`](../../../../guest-os/cpu/metrics/run-queue.md), section After a change of the vCPU count).

## Misconceptions
- "Used is far below Run, so the VM needs more vCPUs" → power saving and Hyper-Threading lower Used; more vCPUs change neither.
- "CPU Used or Usage is high, so add vCPUs" → read Run first. Turbo raises Used and Usage above Run; a vCPU shortage shows in Run and the Guest OS run queue.
- "High Ready, so add vCPUs" → more vCPUs make co-scheduling harder.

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

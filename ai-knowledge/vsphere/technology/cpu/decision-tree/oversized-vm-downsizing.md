# Downsizing a large, idle VM

## Question
- Should this large VM give back vCPUs, and what evidence convinces its owner?
- The answer is downsize or keep, with the vCPU usage pattern that proves it.
- An operational question, answered by a decision tree; not a health check. The VM health check reads it in its efficiency step ([`vsphere/object-types/vm/vm-health-check`](../../../object-types/vm/vm-health-check.md)).

```mermaid
flowchart TD
  S1[1. vCPUs in use over a full business cycle] --> S2[2. Guest OS: Run Queue and Context Switch]
  S2 --> S3[3. Contention]
  S3 --> S4[4. Usage Disparity]
  S4 --> E4[Downsize, downsize with care, or keep]
```

## Checks, in order
If a value is not given, name it, where a person reads it, and what it decides. Do not give a verdict that depends on it.
1. vCPUs in use in the busy hours of a full business cycle: the peak of configured vCPUs minus Idle ([`guest-os/system/guest-os-sizing`](../../../../guest-os/system/guest-os-sizing.md), section CPU: exclude). Read VM CPU Run with the vCPU count, not Usage or Demand: they move with the clock and Hyper-Threading. Usage above 90% with Run below 90% is likely Turbo, not demand. An average over 90 days hides the monthly peak. A high Run in the busy hours means that the VM needs its size. → step 2.
2. Guest OS: CPU Run Queue and Context Switch. A high queue ends the case for a smaller VM. A downsize can raise the queue, by an amount the vCPU count alone does not predict (Ready, Co-stop and NUMA move with it), so advise the VMware admin to compare them before and after the change ([`guest-os/cpu/metrics/run-queue`](../../../../guest-os/cpu/metrics/run-queue.md), section After a change of the vCPU count). → step 3.
3. Contention: Co-stop, Ready, Other Wait, Swap Wait. With all low, the use of step 1 is the whole demand. A high Ready or Co-stop with a low use makes the case stronger: a smaller VM is easier to serve. → step 4.
4. Usage Disparity: Peak among vCPUs, Max - Min. A small gap means that the load is spread, not that it is small. The vCPUs in use are the average multiplied by the vCPU count. A worked VM: [`vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity`](../metrics/virtual-motherboard/usage-disparity.md).

## Verdicts
- Downsize: low use and low queue → advise the owner of the VM to go down to the vCPUs in use plus headroom, in steps.
- Downsize with care: a few full vCPUs → advise the owner to go down to the count of busy threads plus headroom.
- Keep: high use in the busy hours, or a high queue.
- Ask the owner for the sizing that the vendor asks for, and for the license cost.
- The application cannot use even one vCPU only when the average multiplied by the vCPU count is below 1.
- Cost: fewer vCPUs need a power-off. Software with a fixed thread count or a license for each vCPU needs a change too.

## Misconceptions
- "Low utilization alone convinces the owner" → owners who paid do not care. Show vCPU usage disparity.

## Metadata
```yaml
id: vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
retriever_guide: decision-tree
scope: vsphere
technology:
- cpu
pillar:
- capacity
- value
- performance
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
internal_derive:
- vsphere/technology/cpu/metrics/virtual-motherboard/usage-disparity
- vsphere/technology/cpu/metrics/virtual-motherboard/run
- guest-os/system/guest-os-sizing
- guest-os/cpu/metrics/run-queue
related:
- vsphere/technology/cpu/metrics/virtual-motherboard/usage
- vsphere/technology/cpu/concepts/idle-and-unused-vcpus
source:
  document: Knowledge base
  path: CPU > VM > Consumption Metrics > CPU Usage Disparity; Usage vs Net Run > Overall
corrections: []
review_notes: []
status: draft
```

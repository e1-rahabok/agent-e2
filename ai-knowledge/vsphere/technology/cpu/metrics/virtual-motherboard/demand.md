# VM CPU Demand

## Meaning
- What VM utilization would be had the VM experienced no issue, including Hyper-Threading.
- Like Usage, but assumes the VM does not share the physical core.
- An internal metric of the kernel resource scheduler. Ignore it for operations.
- Unit: MHz. Source: ESXi. VM level only. vCenter counter: cpu.demand.average.
- VM realm, not Guest OS realm: the VMkernel computes it and sees physical threads. Its value is affected by Hyper-Threading (it removes the Hyper-Threading charge that Usage applies).
- Not a contention counter: it does not measure a vCPU being unable to run.
- Relevance for operations: none: an internal value of the kernel scheduler. Under a limit it stays at Usage, so it is not unmet demand (section Not unmet demand), and Turbo moves it, so it is not a capacity reading. Read Run for sizing and Ready for contention.

## Not unmet demand
- Demand is not what Usage would be if the VM got all the runtime it demanded.
- Test: a VM with an intentional limit had Co-stop 8.78%, Ready 15.91%, Wait 13.16%, Run 62.15% (total 100%).
- Its Demand equalled Usage.
- Reason: from the kernel's view the VM did not demand more. The limit is intentional.

## Behaviour
- No competition for resources: Demand and Usage are similar.
- Both threads of the core busy: Usage is 37.5% lower. Demand is not.
- Demand is averaged over a longer time. Peaks are shorter but wider. Usage can be higher than Demand at some points.
- Turbo Boost: Demand (MHz) and Usage (MHz) can exceed 100% of total capacity. Total capacity is based on base clock speed.
- Example: a 32-vCPU Hadoop worker, the only VM on a host with more than 32 cores. Demand and Usage were identical and exceeded total capacity several times.

## Demand vs Usage vs Latency
- Demand jumps and Usage drops with Ready flat: the gap is the Hyper-Threading charge on Usage, not CPU time the VM was denied.
- CPU Latency can exceed Demand - Usage.
- Example: Demand 25%, Usage 15%, Latency about 20%.
- Reason: Latency includes both frequency and Hyper-Threading. Demand - Usage includes only Hyper-Threading.
- Older vRealize Operations CPU Contention behaved like Latency here. Since Aria Operations 8.18, CPU Contention is its own sum of Ready, Co-stop, Overlap and Other Wait, without frequency and Hyper-Threading. See [`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](contention.md).

## Formula (VCF Operations)
```text
Demand (%) = Demand (MHz) / Total Capacity (MHz) × 100
```

## Misconceptions
- "Demand - Usage = unmet demand" → a limit leaves Demand equal to Usage. Check Ready.
- "Demand includes the time a limit held the VM back" → no. Under a limit Demand stays at Usage; the held-back time shows in Ready and Max Limited.
- "Demand above 100% means add vCPUs" → Turbo raises Demand above 100%. See [`vsphere/technology/cpu/concepts/cpu-frequency`](../../concepts/cpu-frequency.md).
- "Usage above Demand is impossible" → Demand is smoothed over a longer window.

## Metadata
```yaml
id: vsphere/technology/cpu/metrics/virtual-motherboard/demand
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
layer:
- virtual-motherboard
metric_class: consumption
internal_derive:
- vsphere/technology/cpu/concepts/cpu-frequency
- vsphere/technology/cpu/metrics/virtual-motherboard/latency
same_name:
- vsphere/technology/cpu/metrics/host/demand
same_meaning: []
related:
- vsphere/technology/cpu/metrics/virtual-motherboard/usage
- vsphere/technology/cpu/metrics/virtual-motherboard/contention
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
source:
  document: Knowledge base; vSphere Web Services API 9.1 reference, CPU Counters
  path: CPU > VM > Consumption Metrics > Demand; https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/cpu_counters.html, demand
corrections: []
review_notes:
- 'To check: Section ''Not unmet demand'': vSphere Web Services API 9.1 defines `cpu.demand` as the CPU a VM would use with no CPU contention or CPU limit; the lab test in this section shows Demand equal to Usage under a limit. Repeat the limit test on a 9.1 host (https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/cpu_counters.html).'
status: draft
```

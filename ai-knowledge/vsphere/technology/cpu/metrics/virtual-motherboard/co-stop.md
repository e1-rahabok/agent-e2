# VM CPU Co-stop

## Meaning
- Time a vCPU is paused because it is too far ahead of a sibling vCPU of the same VM.
- Contention metric. Unit: ms (summation over the sample period).
- Relevance for operations: performance: part of the VM KPI (peak among vCPUs) and of VM CPU Contention; sizing: a sign that the VM is wider than the host or NUMA node serves well.

## Mechanism
- The kernel can run some vCPUs of a VM when it does not have physical threads for all of them.
- A running vCPU that gets too far ahead of a sibling that cannot be served (in Ready) is stopped.
- Reason: keep the vCPUs close enough in progress to prevent a Guest OS crash.
- Typical chain: one vCPU hits Ready. The others are co-stopped until all vCPUs are co-started.
- The co-stopped vCPUs stop even when physical threads are free for them.
![vCPU 0 hits Ready first; the other 7 vCPUs are co-stopped afterwards](../../images/vm-cpu-vcpu0-ready-causes-sibling-vcpus-costop.png)

## Scope
- Applies only to multi-vCPU (SMP) VMs. The Guest OS kernel runs parallel threads.
- Always 0 on a 1-vCPU VM.
- Tends to be higher on VMs with more vCPUs.

## Causes
- Ready on a sibling vCPU.
- Snapshots (Broadcom KB 2000058, 304570).
- A CPU limit.
- VM size relative to the NUMA boundary.

## Effect on the Guest OS
- Same as Ready: a freeze. The Guest OS cannot tell the cause.
- Include Co-stop in Guest OS CPU sizing: it is runtime the guest demanded.

## Values
- In a high-performing environment Co-stop stays below 1%.
- Observation: 2,429 production VMs, highest Co-stop per VM over 3 months (26,298 data points each). 97.69% of VMs stayed below 0.5%. 0.82% were 0.5-1%. 1.48% were 1-10%.
- Co-stop tends to be smaller than Ready.
- Ready and Co-stop may or may not correlate with Usage.
![Distribution of the highest Co-stop per VM across 2,429 VMs](../../images/vm-cpu-costop-highest-value-distribution-across-vms.png)

## Misconceptions
- "Co-stop is caused by ESXi, like Ready" → Co-stop is the VM's own vCPUs drifting apart: it rises with the vCPU count and the NUMA span, and a sibling's Ready often starts it. Reduce VM size, and read the siblings' Ready.
- "Co-stopped vCPUs had no physical thread" → threads can be free. The vCPU is held back to stay in step.
- "Co-stop applies to a 1-vCPU VM" → always 0.

## Metadata
```yaml
id: vsphere/technology/cpu/metrics/virtual-motherboard/co-stop
retriever_guide: metric-meaning
scope: vsphere
technology:
- cpu
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
layer:
- virtual-motherboard
metric_class: contention
internal_derive:
- vsphere/technology/cpu/concepts/vcpu-states
same_name: []
same_meaning: []
related:
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/technology/cpu/metrics/comparisons/vm-contention-metrics
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- vsphere/technology/cpu/concepts/cpu-topology
images:
  - path: ../../images/vm-cpu-vcpu0-ready-causes-sibling-vcpus-costop.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM CPU Ready', 'VM CPU Co-stop']
    image_type: timeline
  - path: ../../images/vm-cpu-costop-highest-value-distribution-across-vms.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM CPU Co-stop']
    image_type: distribution
    sample: '2,429 VMs'
source:
  document: Knowledge base
  path: CPU > VM > Contention Metrics > Co-stop
corrections: []
review_notes:
- 'To check: Section ''Causes'': Broadcom KB 304570 (https://knowledge.broadcom.com/external/article/304570) on snapshots, read only as a search summary.'
status: draft
```

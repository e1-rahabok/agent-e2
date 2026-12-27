# VM CPU Net Run (VCF Operations)

## Meaning
- Run minus the time the vCPU was interrupted by the kernel.
- Added to VCF Operations in July 2024.
- Name: VCF Operations calls it Net Run. vSphere calls the metric Run and has no Net Run. The two are fairly similar. See [`vsphere/technology/cpu/metrics/virtual-motherboard/run`](run.md).
- Relevance for operations: Guest OS sizing and capacity: the Run input with the interrupted time removed (section Reason); VM CPU alert symptoms in the threshold catalog test it.

## Formula
```text
Net Run = Run - Overlap
```

## Reason
- Run does not see Overlap, frequency or Hyper-Threading.
- Run is the input for Guest OS sizing. The interrupted portion (Overlap) must be removed.
- Net Run cannot exceed 100%.

## Net Run vs Usage
- Net Run can stay flat at 100% for 24 hours while Usage fluctuates widely.
- Usage can be higher or lower than Net Run. Usage moves with CPU speed and power management.
- High utilization: Usage (%) over-reports, due to Turbo Boost.
- Low utilization: Usage (%) under-reports, due to power saving.

## Misconceptions
- "Usage above Net Run means more work than possible" → Turbo raises Usage. Net Run caps at 100%.

## Metadata
```yaml
id: vsphere/technology/cpu/metrics/virtual-motherboard/net-run
retriever_guide: metric-meaning
scope: vsphere
technology:
- cpu
pillar:
- capacity
- performance
product:
- vcf-operations
object:
- VirtualMachine
layer:
- virtual-motherboard
metric_class: consumption
internal_derive:
- vsphere/technology/cpu/metrics/virtual-motherboard/run
- vsphere/technology/cpu/metrics/virtual-motherboard/overlap
same_name: []
same_meaning: []
related:
- vsphere/technology/cpu/metrics/virtual-motherboard/run
- vsphere/technology/cpu/metrics/virtual-motherboard/usage
- vsphere/technology/cpu/metrics/virtual-motherboard/overlap
source:
  document: Knowledge base
  path: CPU > VM > Consumption Metrics > Run | Net Run; Usage vs Net Run
corrections: []
review_notes: []
status: draft
```

# VM CPU Run

## Meaning
- Static-frequency CPU utilization, from the VM vantage point.
- The ESXi equivalent is called Utilization. See [`vsphere/technology/cpu/metrics/host/utilization`](../host/utilization.md).
- Source: ESXi provides Run in ms. vSphere Web Services API 9.1 defines `cpu.run` as time the VM is scheduled to run.
- Name: vSphere calls it Run. VCF Operations calls it Net Run (Run minus Overlap, added in July 2024). The two are fairly similar. See [`vsphere/technology/cpu/metrics/virtual-motherboard/net-run`](net-run.md).
- Relevance for operations: capacity and Guest OS sizing, because frequency and Hyper-Threading do not move it (section Outside Run's accounting). Remove Overlap first (Net Run).

## Reservation
- CPU reservation is on demand. It is not included in Run.

## Mechanism
- Run measures how long the vCPU runs. Unit: ms, not GHz.
- Run is binary: it counts whether the vCPU runs, not how much work it completes.
- Run does not see CPU frequency or Hyper-Threading.
- Run is one of 4 states: Run + Ready + Co-stop + Wait = 100%, per vCPU.
- vCenter real time and VCF Operations (any 5-minute point): 20,000 ms = 100% per vCPU; vCenter Past Day and longer charts sum the samples ([`sp5-framework/observability/collection-interval`](../../../../../sp5-framework/observability/collection-interval.md), section Base of a millisecond value). The VM value in ms is the sum over its vCPUs.
- Use Run for capacity (Run Time). Use throughput in MHz for performance (Run Quality).
- See [`vsphere/technology/cpu/concepts/vcpu-states`](../../concepts/vcpu-states.md) and [`vsphere/technology/cpu/concepts/run-time-vs-run-quality`](../../concepts/run-time-vs-run-quality.md).

## Run vs Guest OS
- The Guest OS counts time as running when its vCPU is in Ready or Co-stop. VM Run excludes that time.
- Guest OS IO processing shows as VM Run.

## Run vs Used
- Two VMs share one core, each runs half the time, half of it overlapping: Run 50%, Used 40.625%.
- Both threads busy all the time: Run 100%, Used 62.5%.

## Outside Run's accounting
- Interrupts (Overlap): Run keeps counting while the vCPU is interrupted, so Run holds the Overlap time. Net Run = Run - Overlap.
- System time: IO done by the hypervisor and charged back to the VM.
- Power management and frequency scaling.
- Simultaneous multithreading (Hyper-Threading).
- Run is the only consumption counter not affected by frequency scaling and Hyper-Threading.

## Instance
```text
Run (VM) = sum of Run (vCPU)
```
- In vCenter, VM-level Run can exceed 20,000 ms.

## Use
- Input for Guest OS sizing. Remove Overlap first: Net Run = Run - Overlap.
- Run higher than Used: the gap comes from power management, Hyper-Threading or both. Run cannot tell which.

## Misconceptions
- "Run 100% means full performance" → Run is time. Throughput depends on frequency and Hyper-Threading.
- "Compare Run (ms) across VMs" → ms scales with vCPU count. Use %.
- "Run includes the hypervisor IO done for the VM" → System is not in Run.
- "Run is low, so Other Wait is only accounting" → a blocked VM has a low Run too. Compare the ESXi build.

## Metadata
```yaml
id: vsphere/technology/cpu/metrics/virtual-motherboard/run
retriever_guide: metric-meaning
scope: vsphere
technology:
- cpu
pillar:
- performance
- capacity
product:
- vsphere
object:
- VirtualMachine
layer:
- virtual-motherboard
metric_class: consumption
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/technology/cpu/concepts/vcpu-states
- vsphere/technology/cpu/concepts/run-time-vs-run-quality
same_name: []
same_meaning:
- vsphere/technology/cpu/metrics/host/utilization
related:
- vsphere/technology/cpu/metrics/comparisons/consumption-metrics
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/technology/cpu/concepts/guest-os-vs-vm-cpu
- vsphere/technology/cpu/concepts/cpu-frequency
- vsphere/technology/cpu/metrics/virtual-motherboard/net-run
- vsphere/technology/cpu/metrics/virtual-motherboard/overlap
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
source:
  document: Knowledge base; vSphere Web Services API 9.1 reference, CPU Counters
  path: The World of Metrics > Metrics Nuances > Complexity > Naming Complexity; CPU > Architecture > State of a VM vCPU; 2 Metrics Not 1; CPU Efficiency; CPU > VM > Consumption Metrics > Run | Net Run; https://developer.broadcom.com/xapis/vsphere-web-services-api/9.1/cpu_counters.html, run
corrections: []
review_notes: []
status: draft
```

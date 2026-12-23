# VM: health check

## Answers
- Is this VM (virtual machine) healthy? Which VM metrics matter most, in what order: CPU, memory, storage, network.
- Which VM metrics show performance, and which only show consumption.

## Purpose
- A scheduled or on-demand check of one VM across every pillar: the what. What a health check is: [`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md). A failed step opens a troubleshooting flow: the why.
- A user complaint ("the VM is slow") is reactive: skip the health check and start at [`vsphere/object-types/vm/troubleshooting/vm-slow`](troubleshooting/vm-slow.md).

## Flow
```mermaid
flowchart TD
  S1[1. Availability Check] --> S2[2. Performance Check]
  S2 --> S3[3. Security and Compliance Check]
  S3 --> S4[4. Capacity Check]
  S4 --> S5[5. Configuration Check]
```

## Principle
- A VM is a consumer. Its performance is the runtime, memory, IO and network it demanded and did not get: contention.
- Order: contention first, then consumption, then context. Consumption sizes the VM; it does not show whether the VM suffers.
- Read contention at the 20-second peak, not the 5-minute average: short waits disappear in averages. See [`vcf-operations/features/peak-20-second-metrics`](../../../vcf-operations/features/peak-20-second-metrics.md).
- The VM is the virtual motherboard. Run queue, page-outs and disk queue inside the guest belong to the Guest OS layer. See [`guest-os/system/guest-os-performance`](../../../guest-os/system/guest-os-performance.md).

## Checks, in order
Order: availability, performance, security and compliance, capacity, configuration; within each pillar the what before the why ([`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md)).
1. Availability (VirtualMachine). Read it in [`vsphere/object-types/vm/vm-availability`](vm-availability.md). → step 2.
2. Performance: VM Performance (%) (VirtualMachine). Combines the VM contention metrics into one KPI with colour bands. Start here at scale ([`vsphere/object-types/vm/vm-performance`](vm-performance.md)). Green → step 3. Yellow or worse → read the sub-metrics in the reading order of that file (section Reading order when the score is not green): CPU, memory, storage and network contention, then consumption → [`vsphere/object-types/vm/vm-performance`](vm-performance.md). → step 3.
3. Security and compliance (VirtualMachine). Future, after 1.0. State what was not checked. → step 4.
4. Capacity: sizing (VirtualMachine). Read it in [`vsphere/object-types/vm/vm-capacity`](vm-capacity.md): consumption sizes the VM, and waste is read there. → step 5.
5. Configuration (VirtualMachine). [`vsphere/object-types/vm/configuration/vm-configuration-review`](configuration/vm-configuration-review.md). The minor items the first four checks do not cover, for example a configured guest operating system that does not match the one installed. Also read it when an earlier step failed: a configuration issue can cause an availability, performance or security problem, and known bugs are mostly configuration (older version, incompatible settings). Limits, shares and reservations explain contention the host does not cause ([`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md)). vMotion stun time: [`vsphere/object-types/vm/vmotion`](vmotion.md).

## Order rationale
- Availability first: a VM that is down has no performance problem.
- Contention before consumption (read in the VM Performance file): consumption sizes the VM; it does not show whether the VM suffers.
- No Guest OS step: the Guest OS is a separate realm. The hypervisor neither sees nor controls its run queue, disk queue or page-outs, so they do not decide the health of the VM. The Guest OS is checked as its own object.
- Capacity after availability, performance and security: sizing the VM is done when there is no problem. Configuration last: the first four checks cover most of it.

## Interpretation
- Present health and future health are read separately, never as one score.
- VM Performance green and the application slow → the VM gets what it demands; the wait is inside the Guest OS ([`guest-os/system/guest-os-performance`](../../../guest-os/system/guest-os-performance.md)).

## Misconceptions
- "VM CPU Usage is 95%, so the VM is short of CPU" → Usage includes Turbo and is consumption. Check Ready, Co-stop and Run.
- "Ballooned memory above 0, so the VM is slow" → balloon is reclamation. Check memory Latency.
- "The 5-minute average is low, so the VM did not wait" → check the 20-second peak.
- "Guest OS run queue is a VM metric" → it is the Guest OS layer.

## Metadata
```yaml
id: vsphere/object-types/vm/vm-health-check
retriever_guide: health-check
scope: vsphere
technology:
- cpu
- memory
- storage
- network
pillar:
- availability
- performance
- capacity
- value
product:
- vsphere
- vcf-operations
object:
- VirtualMachine
internal_derive:
- sp5-framework/concepts/health-check
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/network/vm-network-slow
- vsphere/object-types/vm/configuration/vm-configuration-review
- vsphere/technology/cpu/metrics/comparisons/vm-contention-metrics
- vsphere/technology/memory/metrics/comparisons/vm-memory-metrics
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/network/metrics/vm-network-metrics
- vsphere/object-types/vm/vm-performance
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/technology/cpu/metrics/virtual-motherboard/co-stop
- vsphere/technology/cpu/metrics/virtual-motherboard/contention
- vsphere/technology/cpu/metrics/virtual-motherboard/latency
- vsphere/technology/memory/metrics/virtual-motherboard/latency
- vsphere/technology/storage/metrics/virtual-motherboard/disk-latency
- vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io
- vsphere/technology/network/metrics/virtual-motherboard/packets-dropped
- vsphere/technology/cpu/metrics/comparisons/consumption-metrics
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/architecture/resource-controls
- vsphere/object-types/vm/vmotion
- vsphere/technology/cpu/decision-tree/oversized-vm-downsizing
- vsphere/technology/memory/metrics/virtual-motherboard/consumed
- guest-os/system/guest-os-sizing
- vsphere/technology/storage/metrics/virtual-motherboard/iops
- vsphere/technology/network/metrics/virtual-motherboard/throughput
- vsphere/technology/cpu/metrics/virtual-motherboard/idle-vm
related:
- vsphere/object-types/vm/vm-availability
- vsphere/object-types/vm/vm-capacity
- sp5-framework/concepts/health-check
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/cluster/cluster-health-check
- vcf-operations/features/peak-20-second-metrics
- guest-os/system/guest-os-performance
source:
  document: Knowledge base; vSphere 9.1 documentation
  path: Linked files in each section
corrections: []
review_notes:
- "Definition, first line: 'scheduled or on-demand check'. The author said the health check is not on-demand (2026-12-22); the on-request clause of sp5-framework/concepts/health-check is open for the author. Change this line with it."
status: draft
```

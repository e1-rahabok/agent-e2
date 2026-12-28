# ESXi CPU Utilization

## Meaning
- Static-frequency CPU utilization, from the host vantage point.
- The VM equivalent is called Run. See [`vsphere/technology/cpu/metrics/virtual-motherboard/run`](../virtual-motherboard/run.md).
- Relevance for operations: capacity. Read per thread (Thread Utilization), it is the ESXi capacity reading (section The capacity reading); the host CPU alert symptoms in the threshold catalog also test it.

## Vantage points
- Different vantage points: provider (ESXi) and consumer (VM).

## Mechanism
- Utilization is measured per thread. Each thread has its own 100%.
- ESXi Utilization (%) = average of thread utilization.
- It is a static counter: it ignores frequency. So it suits capacity management.
- Ready and Wait do not apply at this level. A thread runs or is idle.
- See [`vsphere/technology/cpu/concepts/cpu-measurement-levels`](../../concepts/cpu-measurement-levels.md).

## The capacity reading
- Capacity is about space (quantity); performance is about speed (quality).
- Each thread can run a vCPU or a kernel world, so the thread is the unit of capacity.
- So with Hyper-Threading on, Thread Utilization is the ESXi utilization for capacity management: the share of threads in use.
- Core Utilization overstates used capacity: it counts a core as fully used when one of its two threads runs, while the other thread can still take work.
- Usage (%) is not a capacity reading either: it includes frequency (Turbo), which is speed.
- Broadcom KB 431027 names `cpu.utilization` for capacity planning, because it is time-based; `cpu.usage` reflects physical core saturation and Turbo.
- Example: Usage 100%, Core Utilization 70%, Thread Utilization 40%. For capacity the host is at 40%: about 60% of the threads are idle.

## Thread Utilization
- Read Utilization (%) as Thread Utilization (%).
- Binary per moment per thread. Averaged over the sample: 50% = running half the time.
- Ignores frequency and Hyper-Threading. Relevant only with Hyper-Threading on.
- Disregards that Hyper-Threading does not deliver 2x. Example: both threads of every core busy = 100%; one thread per core = 50%.
- Usually lower than Core Utilization. Without Hyper-Threading, equal to it.
- See [`vsphere/technology/cpu/concepts/hyper-threading`](../../concepts/hyper-threading.md).

## Example: busy host
- 40 cores, 80 threads. Demand about 130%. Usage flat at 100%: an ESXi 7 host, where Usage was capped. From vSphere 8.0 Update 3 Usage is not capped and reads above 100% when Turbo runs cores above base frequency (Broadcom KB 417702; [`vsphere/technology/cpu/metrics/host/usage`](usage.md)).
- Core Utilization 85%: about 6 cores free, unless limits apply.
- Thread Utilization 62%: about 30 threads free.
- Host Ready peaked at 128 s with 250 vCPUs: 514 ms per vCPU, about 2.5%.
- Per VM over 7 hours: Ready about 2%, Co-stop below 0.1%. VMs average 15.29 vCPUs. Some had limits.
- Conclusion: no CPU performance problem despite Demand 130% and Usage at the 100% cap.

## Example: lightly loaded host
- Core Utilization 48%. Usage below Core Utilization: the clock speed dropped to save power: ESXi asked for a lower frequency and the processor set it.

## Misconceptions
- "The host is at 50%, so no VM can wait for a thread" → one NUMA node can be full while another is empty.
- "ESXi Utilization = sum of VM Run + kernel" → different vantage points. See [`vsphere/technology/cpu/concepts/cpu-measurement-levels`](../../concepts/cpu-measurement-levels.md).
- "Thread Utilization 50%, so half the host is free" → in space, yes: half the threads are free. In speed, no: every core may already run one thread, and a second thread shares the core (Hyper-Threading delivers about 1.25x per core, not 2x). Check Core Utilization for the speed effect.
- "Core Utilization is the ESXi utilization for capacity" → it counts a half-used core as full. ESXi CPU Utilization read per thread (Thread Utilization) is the capacity metric, not Core Utilization nor ESXi CPU Usage.

## Metadata
```yaml
id: vsphere/technology/cpu/metrics/host/utilization
retriever_guide: metric-meaning
up_front: 'Core Utilization is the ESXi utilization for capacity'
scope: vsphere
technology:
- cpu
pillar:
- performance
- capacity
product:
- vsphere
object:
- HostSystem
metric_class: consumption
internal_derive:
- vsphere/architecture/provider-consumer
- vsphere/technology/cpu/concepts/cpu-measurement-levels
same_name: []
same_meaning:
- vsphere/technology/cpu/metrics/virtual-motherboard/run
related:
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/technology/cpu/metrics/host/imbalance
source:
  document: Knowledge base; Broadcom KB 431027
  path: The World of Metrics > Metrics Nuances > Complexity > Naming Complexity; CPU > Architecture > ESXi ≠ VM + Kernel; CPU > ESXi > Thread Utilization; KB 431027, Resolution
corrections: []
review_notes: []
status: draft
```

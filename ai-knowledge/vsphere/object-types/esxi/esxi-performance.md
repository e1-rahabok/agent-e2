# ESXi Performance (%)

## Definition
- One score per ESXi host, 0-100%. 100 is perfect.
- It measures actual contention, not potential. It quantifies the problem; it does not explain the root cause.
- ESXi is a provider: it has no contention of its own. The KPI reads the contention of the powered-on VMs running on the host, plus the host's own physical network. See [`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing.
- The score says what: VMs face contention. It does not say why: the cause can lie in a VM, a resource pool, a datastore, a port group, a setting or another host.
- Not a built-in VCF Operations metric. 9 sub-metrics.
- Use: the first step of the ESXi health check ([`vsphere/object-types/esxi/esxi-health-check`](esxi-health-check.md)). When the score drops, open the 9 sub-metrics of that host.

## Design
- Same 9 sub-metrics and the same limits as Cluster Performance ([`vsphere/object-types/cluster/cluster-performance`](../cluster/cluster-performance.md)), measured over the VMs of one host instead of the whole cluster: depth (the worst VM) and breadth (the 90th percentile), at 20-second peaks ([`sp5-framework/performance/performance-kpi-design`](../../../sp5-framework/performance/performance-kpi-design.md), section Depth and breadth).
- A VM belongs to the host named in its `summary|parentHost` property; it counts only when `summary|runtime|powerState` is Powered On.

## Thresholds
- Limits (best, green, yellow, orange, zero-at, for 5 minutes, 20 seconds and 2 seconds): `catalog/thresholds-performance`, section `kpi`. They are shown with this file; this file holds the reasons.

- The red range ends where the sub-metric scores 0.
- Excluded: while bad packets are exactly 0, the row is left out of the KPI, so it does not add a free 100. Any bad packet is yellow and counts.

## Sub-metric formulas
| Sub-metric | Source (VCF Operations) | Catalog row (KPI) |
|---|---|---|
| Ready (worst, 90th percentile) | VM `cpu\|20_sec_peak_readyPct` | Worst peak vCPU Ready among VMs on the host (%); 90th percentile peak vCPU Ready among VMs on the host (%) |
| Co-stop (worst, 90th percentile) | VM `cpu\|20_sec_peak_costopPct` | Worst peak vCPU Co-stop among VMs on the host (%); 90th percentile peak vCPU Co-stop among VMs on the host (%) |
| Memory wait (worst, 90th percentile) | Memory Wait of each VM on the host: VM `mem\|20_sec_peak_host_contentionPct` plus NVMe wait, with the NVMe read latency of this host ([`vsphere/object-types/vm/vm-performance`](../vm/vm-performance.md), section Memory Wait) | Worst peak memory wait among VMs on the host (%); 90th percentile peak memory wait among VMs on the host (%) |
| Disk latency (worst, 90th percentile) | VM `virtualDisk\|20_sec_peak_totalLatency_average` | Worst peak disk latency among virtual disks of VMs on the host (ms); 90th percentile peak disk latency among virtual disks of VMs on the host (ms) |
| Bad network packets | Host: (errorsRx + errorsTx + droppedRx + droppedTx) / (packetsRx + packetsTx) × 100 in the last 5-minute cycle | ESXi (error + dropped) network packets (%) |

- Bad packets are never averaged over a longer time: that hides a spike. Packets Received and Transmitted totals are deactivated by default in VCF Operations; activate them in the policy first.
- It replaces the former "ESXi Bad Network Packets" super metric.

## Scoring
- Each sub-metric scores 100-0 against its limits; the KPI is a weighted average where a worse score weighs more. Rule shared by every KPI: [`sp5-framework/performance/performance-kpi-design`](../../../sp5-framework/performance/performance-kpi-design.md), section Scoring.
- Nothing wrong: bad packets 0 (excluded), the other 8 score 100. KPI = 100.
- One VM with 200 ms disk latency: the worst-VM disk row is a quarter into red (160-320 ms) and scores 18.75 with weight 9.51. The 90th percentile stays 0: one VM is not a broad problem. KPI = (7 × 100 + 18.75 × 9.51) / (7 + 9.51) ≈ 53.2.
- A host with no powered-on VMs: no VM sub-metric has data; bad packets 0 are left out. KPI = 100.
- Missing data: a sub-metric with no data, or a stat older than 10 minutes, is left out, never counted as 0. A host that is not connected gets no KPI.

## Reading order when the score is not green
- Open the sub-metric that drives the score down, then read consumption. The routes to the slow flows are below.

1. Which sub-metric fails (HostSystem, VirtualMachine). Open the sub-metric that drives the score down:
   - CPU Ready or Co-stop → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). The VMs that wait have their own flow, [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../technology/cpu/troubleshooting/vm-cpu-slow.md).
   - Memory latency → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md). Host memory Latency is an average of VMs: use the worst VM ([`vsphere/technology/memory/metrics/host/latency`](../../technology/memory/metrics/host/latency.md)).
   - Disk latency → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md): split KAVG (kernel), DAVG (device), QAVG (queue) ([`vsphere/technology/storage/concepts/esxi-storage-latency-stack`](../../technology/storage/concepts/esxi-storage-latency-stack.md)).
   - Bad network packets → [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md) and [`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md).
   - A complaint about the host with no failed check, or a green score and slow VMs → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md), which also reads the host's speed.
   - → step 2.
2. Performance, consumption: CPU (HostSystem). Core Utilization and Thread Utilization are primary; complement with Usage (MHz) ([`vsphere/technology/cpu/metrics/host/core-utilization`](../../technology/cpu/metrics/host/core-utilization.md), [`vsphere/technology/cpu/metrics/host/utilization`](../../technology/cpu/metrics/host/utilization.md)). Usage and Demand can exceed 100% (Turbo; Demand sums VM demand): not an overload signal on their own ([`vsphere/technology/cpu/metrics/comparisons/host-consumption-metrics`](../../technology/cpu/metrics/comparisons/host-consumption-metrics.md)). Hot cores and NUMA nodes: Peak Core Usage and Imbalance ([`vsphere/technology/cpu/metrics/host/peak-core-usage`](../../technology/cpu/metrics/host/peak-core-usage.md)). → step 3.
3. Performance, consumption: memory (HostSystem). Capacity reads ESXi Memory Consumed, conservative, with ballooned, compressed and swapped memory as saturation; ESXi Memory Utilization mixes in Guest OS counters ([`vsphere/technology/memory/metrics/host/utilization`](../../technology/memory/metrics/host/utilization.md), section Reason). Consumed holds guest cache, so high Consumed alone is not a problem ([`vsphere/technology/memory/metrics/host/consumed`](../../technology/memory/metrics/host/consumed.md)). Leading warnings: Balloon and State. Past contention: Swap and Compressed ([`vsphere/technology/memory/metrics/comparisons/host-memory-metrics`](../../technology/memory/metrics/comparisons/host-memory-metrics.md)). Memory tiering hosts: active memory against DRAM, NVMe latency ([`vsphere/technology/memory/concepts/memory-tiering`](../../technology/memory/concepts/memory-tiering.md)). State Soft or worse → [`vsphere/technology/memory/esxi-memory-slow`](../../technology/memory/esxi-memory-slow.md). → step 4.
4. Performance, consumption: storage, network and GPU (HostSystem). Device, adapter and path throughput and IOPS ([`vsphere/technology/storage/metrics/host/disk`](../../technology/storage/metrics/host/disk.md), [`vsphere/technology/storage/metrics/host/adapter-and-path`](../../technology/storage/metrics/host/adapter-and-path.md)). Network throughput per vmnic ([`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md)). GPU utilization, memory and temperature are statistics level 4 counters: no history at the default level ([`vsphere/technology/gpu/gpu-monitoring`](../../technology/gpu/gpu-monitoring.md))..

## Misconceptions
- "ESXi CPU Ready is the host's contention" → host Ready sums its VMs and hides the one that suffers; this KPI takes the worst VM and the 90th percentile.
- "ESXi Performance is low, so the host is overloaded" → it scores VM contention and bad packets, not utilization. A host can be busy and score 100.
- "Host with no VMs scores 100, so the host is fine" → the KPI has nothing to score; availability and configuration are separate health check steps.
- "ESXi KPI = average of its VM Performance KPIs" → different metrics: depth and breadth across the VMs, plus the host network.
- "ESXi Performance (%) is green, so the host is not slow" → the KPI measures contention only. A host held at a low frequency runs its VMs slower with no Ready or Co-stop.
- "The host's average Ready is low, so no VM waits" → the average hides the worst VM; read the worst VM and the 90th percentile.

## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-performance
retriever_guide: metric-meaning
up_front: 'ESXi Performance (%) is green, so the host is not slow'
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- vcf-operations
object:
- HostSystem
metric_class: contention
internal_derive:
- sp5-framework/performance/performance-kpi-design
- vsphere/object-types/cluster/cluster-performance
same_name: []
same_meaning: []
related:
- sp5-framework/performance/performance-management
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/vm/vm-performance
- vsphere/architecture/provider-consumer
images:
source:
  document: Knowledge base
  path: 'ESXi Performance (%): the Cluster Performance design applied to the VMs of one host'
corrections: []
review_notes: []
status: draft
```

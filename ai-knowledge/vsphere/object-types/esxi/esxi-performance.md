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

## Routes to the slow flows
- CPU Ready or Co-stop not green → [`vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`](../../technology/cpu/troubleshooting/esxi-cpu-slow.md). The VMs that wait have their own flow, [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../technology/cpu/troubleshooting/vm-cpu-slow.md).
- Memory wait not green → [`vsphere/technology/memory/esxi-memory-slow`](../../technology/memory/esxi-memory-slow.md). Host memory Latency is an average of VMs: read the worst VM ([`vsphere/technology/memory/metrics/host/latency`](../../technology/memory/metrics/host/latency.md)).
- Disk latency not green → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../../technology/storage/troubleshooting/esxi-storage-slow.md). It splits the latency into kernel, device and queue ([`vsphere/technology/storage/concepts/esxi-storage-latency-stack`](../../technology/storage/concepts/esxi-storage-latency-stack.md)).
- Bad network packets → [`vsphere/technology/network/esxi-network-slow`](../../technology/network/esxi-network-slow.md). The counters: [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md) and [`vsphere/technology/network/metrics/host/errors`](../../technology/network/metrics/host/errors.md).
- A complaint about the host with no failed sub-metric, or a green score and slow VMs → [`vsphere/object-types/esxi/esxi-slow`](esxi-slow.md), which also reads the speed of the host.
- Consumption counters: CPU ([`vsphere/technology/cpu/metrics/comparisons/host-consumption-metrics`](../../technology/cpu/metrics/comparisons/host-consumption-metrics.md)), memory ([`vsphere/technology/memory/metrics/comparisons/host-memory-metrics`](../../technology/memory/metrics/comparisons/host-memory-metrics.md)), storage ([`vsphere/technology/storage/metrics/host/disk`](../../technology/storage/metrics/host/disk.md), [`vsphere/technology/storage/metrics/host/adapter-and-path`](../../technology/storage/metrics/host/adapter-and-path.md)), network ([`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md)) and GPU ([`vsphere/technology/gpu/gpu-monitoring`](../../technology/gpu/gpu-monitoring.md)).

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

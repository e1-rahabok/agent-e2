# VM Performance (%)

## Definition
- One 0-100% score per VM. 100 is perfect.
- It scores the VM as a virtual motherboard: is ESXi giving it the CPU, memory, disk and network it asks for? What happens inside Windows or Linux is scored by Guest OS Performance (%) ([`guest-os/system/guest-os-performance`](../../../guest-os/system/guest-os-performance.md)).
- Not a built-in VCF Operations metric. Scored on every powered-on VM; a powered-off VM gets no score: its stats are old.
- VM Guest OS KPI: the average of VM Performance (%) and Guest OS Performance (%), one score per VM for the application team. A VM without VMware Tools has no Guest OS Performance, so its VM Guest OS KPI is its VM Performance alone.
- Use: a problem check of the VM performance health check ([`vsphere/object-types/vm/vm-performance-health-check`](vm-performance-health-check.md)); when it drops, open the sub-metric that pulls it down.

## Sub-metrics
| Group | Sub-metric | Source (VCF Operations) | Catalog row (KPI) |
|---|---|---|---|
| VM contention | CPU Co-stop | `cpu\|20_sec_peak_costopPct` | Peak CPU Co-stop among any vCPU (%) |
| VM contention | CPU Ready | `cpu\|20_sec_peak_readyPct` | Peak CPU Ready among any vCPU (%) |
| VM contention | CPU Overlap | `cpu\|20_sec_peak_overlap` | Peak CPU Overlap (%) |
| VM contention | Memory Wait | `mem\|20_sec_peak_host_contentionPct` plus NVMe wait (tiered hosts) | Peak memory wait (%) |
| VM contention | Disk Latency | `virtualDisk\|20_sec_peak_totalLatency_average` | Peak read/write latency among vDisks (ms) |
| VM contention | Network Dropped Tx | `net\|droppedTxPct_max` | Peak network TX dropped packets (%) |
| VM utilization | CPU Run | `cpu\|net_run` | CPU Net Run (%) |
| IaaS high utilization | Memory Ballooned | `mem\|balloonPct` | VM Memory Ballooned (%) |
| IaaS high utilization | Memory Zip Swap | (`mem\|compressed_average` + `mem\|swapped_average`) ÷ `guest\|used_memory` × 100 | VM swapped + zipped memory (%) |

- 20-second peaks where they exist, not 5-minute averages: the KPI is a leading indicator ([`vcf-operations/features/peak-20-second-metrics`](../../../vcf-operations/features/peak-20-second-metrics.md)).
- Limits: `catalog/thresholds-performance`, section `kpi`, lines with this file as `kb`.
- Excluded while green, so they do not add a free 100: CPU Overlap below 0.5% (some overlap is normal), Network Dropped Tx at exactly 0 (drops are rare; any drop is yellow), CPU Run below 95% (a VM that is not busy says nothing about its performance; above 95% the VM itself is too small).

## Reasons
- CPU uses 4 metrics (Co-stop, Ready, Overlap, Net Run). They do not peak in the same 20-second period, so they cannot be combined. Known limitation: CPU weight is larger.
- Ready, Co-stop and Overlap have different thresholds: different sensitivity. Ready tends to be 2x Co-stop.
- High CPU utilization threshold: high utilization means work is done; only above 95% does the VM's own size limit it.
- Memory Wait: see section Memory Wait. NVMe wait reads Latest values. Limits of NVMe wait (vMotion precopy, time base, release, collection): [`vsphere/object-types/cluster/cluster-performance`](../cluster/cluster-performance.md), section Limitations. VM and Guest OS can have memory problems independently.
- Ballooned and Zip Swap are leading indicators, not real performance problems.
- Compressed and Swapped are combined: both result from the same action (reclaiming a page), so together they tell the complete picture.
- Zip Swap has a tighter band than Memory Contention (green 0-0.25% vs 0-0.5%) although it is less serious: it is measured on 5-minute samples, Memory Contention on 20-second peaks. A 5-minute average reads lower than a 20-second peak, so its band must be lower too.
- Zip Swap is divided by Guest OS used memory, not configured memory: configured memory includes memory the Guest OS does not use, so the % would under-report the risk.
- Network: vCenter has no latency or retransmit counter, so transmit dropped packets are used. Drops are retransmitted and often unnoticed, so the threshold is not low.

## Memory Wait
- Memory Wait = Memory Contention + NVMe wait, per VM: the share of vCPU time spent waiting for memory, in the bands of Memory Contention. It is the memory row here, and the worst-VM and 90th-percentile memory rows of Cluster Performance and ESXi Performance. The pack calculates it; it is not a vSphere counter.
- Why Agent E2 creates the metric: memory tiering moves the memory wait out of Memory Contention.
  - Memory Contention is mostly the wait for a page fault on a swapped or compressed page ([`vsphere/technology/memory/metrics/virtual-motherboard/latency`](../../technology/memory/metrics/virtual-motherboard/latency.md)).
  - On a tiered host, once DRAM consumed passes about 80%, ESXi moves cold pages to the NVMe tier instead of compressing or swapping them. Compression and swap become rare: they are expected only when DRAM and NVMe are both nearly full ([`vsphere/technology/memory/concepts/memory-tiering`](../../technology/memory/concepts/memory-tiering.md)). So Memory Contention reads near 0 by design.
  - The wait has not gone: a vCPU that touches a cold page waits for the whole NVMe read, and Memory Contention does not count it (the counter is unaware of tiering). A KPI on Memory Contention alone scores that VM healthy.
  - NVMe wait is computed ([`vsphere/object-types/cluster/cluster-performance`](../cluster/cluster-performance.md), section NVMe wait formula) and added. Without tiering NVMe wait is 0, and Memory Wait equals Memory Contention.
  - NVMe wait has no KPI row of its own, because a separate row would be left out on clusters without tiering, and the weights of the other rows would then differ between tiered and non-tiered clusters.

## Not used
| Area | Metric | Reason |
|---|---|---|
| CPU | Other Wait | Too many CPU metrics inflate CPU weight. Idle VMs on ESXi 7.0 Update 2 and later, before 8.0 Update 3j, show raised Other Wait by accounting (Broadcom KB 338438): false positives ([`vsphere/technology/cpu/metrics/virtual-motherboard/other-wait`](../../technology/cpu/metrics/virtual-motherboard/other-wait.md), section Known issue). |
| Memory | Consumed, Active, Granted | Do not indicate performance problems. |
| Storage | Outstanding IO | A function of IOPS and latency: duplicate. |
| Storage | Snapshot latency | Covered by CPU Other Wait. |
| Storage | Datastore latency | An average of the VMs on the datastore; the VM's own disk latency is in the KPI. |
| Network | Broadcast, multicast | Undesirable, but do not cause performance problems. |
| Network | Error packets | VMware Tools does not provide them. |
| Network | Network queue | No such metric. |
| Network | Receive dropped | Too many false positives. |
| Network | Packets per second | 100% cannot be quantified. |
| Ratio | Guest OS IOPS : VM IOPS | Should be near 1 or stable. The Guest OS reports the last value, the VM the average. No data yet. |
| Cluster | VM DRS Score | About execution efficiency and cluster performance; reuses KPI metrics. |
| vMotion | Downtime, stun time | Not enough data for ranges beyond green (0.2 s). |

- VM DRS Score = Performance Goodness × 0.8 / CPU Demand. 0.8 is the performance degradation threshold. It considers CPU, memory (including tiering), network, Fault Tolerance, vSAN, storage and maintenance. A low score does not mean the VM runs badly: it reflects execution efficiency ([`vsphere/object-types/cluster/configuration/drs-migration-levels`](../cluster/configuration/drs-migration-levels.md), section Cluster DRS Score).

## Scoring
- The scoring shared by every KPI: [`sp5-framework/performance/performance-kpi-design`](../../../sp5-framework/performance/performance-kpi-design.md), section Scoring.
- Nothing wrong: Overlap, Dropped Tx and Run are in their excluded green and left out; the other 6 score 100. KPI = 100.
- CPU Ready 10%: a quarter into red (8 to 16) scores 18.75, weight 9.51. KPI = (5 × 100 + 18.75 × 9.51) / (5 + 9.51) ≈ 46.74.
- CPU Run 98%: halfway through orange (97 to 99) scores 37.5, weight 5.66. KPI ≈ 69.67.
- 0.25% dropped packets: halfway through yellow (0 to 0.5) scores 62.5, weight 2.83. KPI ≈ 87.99.
- Missing data: a sub-metric with no data, or a stat older than 10 minutes, is left out, never counted as perfect. A VM without VMware Tools has no Zip Swap (it needs `guest|used_memory`). With no data at all, the KPI is not published.

## Reading order when the score is not green
- Read only the resources whose sub-metric fails. Contention first, then consumption.
```mermaid
flowchart TD
  P1[1. CPU contention] --> P2[2. Memory contention]
  P2 --> P3[3. Storage contention]
  P3 --> P4[4. Network contention]
  P4 --> P5[5. Consumption]
  P1 -->|not green| T1["VM CPU slow"]
  P2 -->|not green| T2["VM Memory slow"]
  P3 -->|not green| T3["VM Storage slow"]
  P4 -->|receive drops| T4["VM Network slow"]
  click T1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-slow.md" "VM CPU slow" _blank
  click T2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click T3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
  click T4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
```
1. CPU contention (VirtualMachine). Ready and Co-stop are the main counters; Overlap and Other Wait usually read much lower ([`vsphere/technology/cpu/metrics/comparisons/vm-contention-metrics`](../../technology/cpu/metrics/comparisons/vm-contention-metrics.md)). Read Ready against Run: 2% Ready on 10% Run is bad; 2% Ready on 98% Run is fine ([`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../../technology/cpu/metrics/virtual-motherboard/ready.md)). Co-stop: [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../../technology/cpu/metrics/virtual-motherboard/co-stop.md). Contention (VCF Operations) includes limit time ([`vsphere/technology/cpu/metrics/virtual-motherboard/contention`](../../technology/cpu/metrics/virtual-motherboard/contention.md)). Latency includes Hyper-Threading and frequency effects: not a pure wait ([`vsphere/technology/cpu/metrics/virtual-motherboard/latency`](../../technology/cpu/metrics/virtual-motherboard/latency.md)). Peak CPU Ready among any vCPU (%), Peak CPU Co-stop among any vCPU (%) or Peak CPU Overlap (%) not green on its `kpi` row in `catalog/thresholds-performance` → [`vsphere/technology/cpu/troubleshooting/vm-cpu-slow`](../../technology/cpu/troubleshooting/vm-cpu-slow.md). → step 2.
2. Memory contention (VirtualMachine). Latency is the contention counter for reclaimed pages ([`vsphere/technology/memory/metrics/virtual-motherboard/latency`](../../technology/memory/metrics/virtual-motherboard/latency.md)). On a tiered host also NVMe wait, which Latency does not count ([`vsphere/object-types/cluster/cluster-performance`](../cluster/cluster-performance.md)). Then, in order: swap-in, decompression, host cache, balloon. Ballooned, swapped and compressed memory are past reclamation, not current waiting ([`vsphere/technology/memory/metrics/comparisons/vm-memory-metrics`](../../technology/memory/metrics/comparisons/vm-memory-metrics.md)). Peak RAM Contention (%) not green on its `kpi` row → [`vsphere/technology/memory/vm-memory-slow`](../../technology/memory/vm-memory-slow.md). → step 3.
3. Storage contention (VirtualMachine). Disk latency per virtual disk, read and write separately ([`vsphere/technology/storage/metrics/virtual-motherboard/disk-latency`](../../technology/storage/metrics/virtual-motherboard/disk-latency.md)). Outstanding IO: queued IO adds latency at any load ([`vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io`](../../technology/storage/metrics/virtual-motherboard/outstanding-io.md)). Bus resets and commands aborted should stay at 0. Peak read/write latency among vDisks (ms) not green on its `kpi` row → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](../../technology/storage/troubleshooting/vm-storage-slow.md). → step 4.
4. Network contention (VirtualMachine). Dropped packets are the only network contention metric of a VM; vSphere has no network latency or retransmit counter ([`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](../../technology/network/metrics/virtual-motherboard/packets-dropped.md)). Transmit drops: Peak network TX dropped packets (%) against its `kpi` row. Receive drops, which the KPI leaves out → [`vsphere/technology/network/vm-network-slow`](../../technology/network/vm-network-slow.md). → step 5.
5. Consumption (VirtualMachine). CPU Run and Usage, memory Consumed, disk IOPS and throughput, network throughput ([`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../../technology/cpu/metrics/comparisons/consumption-metrics.md)). Very high consumption can cause the contention of steps 1-4; with no contention, it explains the load. The same order as [`vsphere/object-types/vm/troubleshooting/vm-slow`](troubleshooting/vm-slow.md), steps 3.1 to 3.4, which open the Level 3 flows that read these metrics.

## Misconceptions
- "CPU Run 70% lowers the score" → below 95% the row is left out of the KPI; only a VM busy above 95% is scored on it.
- "VM Performance is green, so the application is fine" → it stops at the virtual motherboard; read Guest OS Performance (%) for what runs inside.
- "One dropped packet barely moves the KPI" → any drop leaves the excluded green and counts, at least at yellow.
- "Ballooned memory means the VM is slow" → ballooning is a leading indicator; Memory Contention shows the wait.
- "A KPI of 100 on a VM with no data is healthy" → with no data the KPI is not published at all.
- "Use datastore latency in the VM KPI" → it is an average of the VMs on the datastore; the KPI reads the VM's own disk latency.
- "A low VM DRS Score means the VM runs badly" → it reflects execution efficiency, not contention; read VM Performance (%).
- "The host of the VM is idle, so no host slows this VM" → with Fault Tolerance, a busy host of the Secondary VM slows the Primary VM.
- "The daily chart is flat, so nothing happened" → read the 20-second peak in the complaint window.
- "Our SLA is met, so the VM is not slow" → an SLA is a monthly contract number, often on the wrong object (the cluster, not the VM); troubleshoot with the KPI.
- "Contention found, so the cause is the host" → a limit or an old version on the VM can cause it; check configuration and known bugs.

## Metadata
```yaml
id: vsphere/object-types/vm/vm-performance
retriever_guide: metric-meaning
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
- VirtualMachine
layer:
- virtual-motherboard
metric_class: contention
internal_derive:
- sp5-framework/performance/performance-kpi-design
- vsphere/technology/cpu/metrics/virtual-motherboard/other-wait
same_name: []
same_meaning: []
related:
- guest-os/system/guest-os-performance
- vcf-operations/features/peak-20-second-metrics
- vsphere/object-types/vm/vm-health-check
- sp5-framework/performance/performance-management
- vsphere/object-types/cluster/configuration/drs-migration-levels
images:
source:
  document: Knowledge base
  path: 'Consumer Objects > Performance: VM & Guest OS > VM Performance (%); Metrics Not Used'
corrections: []
review_notes:
- 'To check: Section ''Sub-metrics'': the denominator of `mem|balloonPct` (configured memory or Guest OS used memory); VCF Operations 9.1 metric definitions, Virtual Machine metrics.'
- 'To check: Section ''Not used'': the VM DRS Score formula (Performance Goodness × 0.8 / CPU Demand) and its inputs; the vSphere 9.1 documentation (p. 1896) defines the score only as VM happiness, a measure of execution efficiency, and the vSphere 7 blog page cited before no longer serves the article.'
status: draft
```

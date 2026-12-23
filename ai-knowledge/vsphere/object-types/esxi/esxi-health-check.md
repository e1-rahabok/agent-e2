# ESXi: health check

## Answers
- Is this ESXi (ESX) host healthy? Which metrics matter most on a host, in what order?
- Which host metrics show performance, and which show capacity.

## Purpose
- A scheduled or on-demand check of one host across every pillar: the what. What a health check is: [`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md). A failed step opens a troubleshooting flow: the why.

## Flow
```mermaid
flowchart TD
  S1[1. Availability: future] --> S2[2. ESXi Performance green?]
  S2 -->|no| P["Read the sub-metrics and consumption in the ESXi Performance file"]
  S2 -->|yes| P
  P --> S3[3. Configuration review]
  S3 --> S4[4. Capacity: memory state, hot host, then the cluster]
  S4 -.->|CPU headroom| D4["Does this ESXi host have CPU headroom?"]
  S4 -->|hand over| H4["vSphere cluster: health check"]
  click D4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom.md" "Does this ESXi host have CPU headroom?" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-health-check.md" "vSphere cluster: health check" _blank
```

## Principle
- ESXi is a provider. It has no contention of its own: its Ready and Co-stop are sums of its VMs. See [`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md).
- Host performance is read from the contention of its VMs, at the worst VM and the 90th percentile: ESXi Performance (%).
- By default, Host-level contention counters average all VMs. Average is a lagging indicator as it hides the VM that suffers. See [`vsphere/technology/cpu/metrics/comparisons/host-contention-metrics`](../../technology/cpu/metrics/comparisons/host-contention-metrics.md).
- Host utilization is capacity, not performance. A host can run at high utilization with no VM waiting, and VMs can wait on a lightly utilized host.

## Checks, in order
Order: availability, performance, security, capacity; within each pillar the what before the why ([`sp5-framework/concepts/health-check`](../../../sp5-framework/concepts/health-check.md)).
1. Availability (HostSystem). Future, after 1.0: host not responding, disconnected, PSOD and soft errors come mostly from logs and events. State what was not checked. → step 2.
2. Performance: ESXi Performance (%) (HostSystem). One score from the 8 VM contention sub-metrics (worst VM and 90th percentile of Ready, Co-stop, memory latency, disk latency) and the host's bad network packets, each against its `kpi` row in `catalog/thresholds-performance` (rows with esxi-performance as `kb`). See [`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md). Then read the sub-metrics that fail, and consumption, in the reading order of that file (section Reading order when the score is not green) → [`vsphere/object-types/esxi/esxi-performance`](esxi-performance.md). → step 3.
3. Configuration (HostSystem). [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](configuration/esxi-configuration-review.md). Also the drill-down when an earlier step failed: a configuration issue can cause an availability, performance or security problem, and known bugs are mostly configuration (older version, incompatible settings). Power management and BIOS settings change what utilization means ([`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md), [`vsphere/object-types/esxi/configuration/bios-settings`](configuration/bios-settings.md)). Hypervisor overhead (vSAN, NSX, kernel): [`vsphere/architecture/overhead`](../../architecture/overhead.md). → step 4.
4. Capacity (HostSystem). Two host-level signals only: the memory state as the leading warning ([`vsphere/technology/memory/metrics/host/state`](../../technology/memory/metrics/host/state.md)) and a hot host against its cluster ([`vsphere/technology/cpu/metrics/cluster/inter-host-imbalance`](../../technology/cpu/metrics/cluster/inter-host-imbalance.md)). CPU headroom of this host → [`vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom`](../../technology/cpu/decision-tree/host-cpu-capacity-headroom.md). Then hand over to the cluster, because a host is sized as part of its cluster → [`vsphere/object-types/cluster/cluster-health-check`](../cluster/cluster-health-check.md), its capacity step (Cluster Consumption and Cluster Risk).

- Waste (wastage, reclamation) is not part of the ESXi health check: VMs move between hosts by DRS and HA, so waste is read on the cluster and its VMs ([`vsphere/object-types/cluster/cluster-health-check`](../cluster/cluster-health-check.md)).
- Not checked in 1.0: security and compliance (future phase).

## Order rationale
- Availability first: a host that is down has no performance problem. Then performance, then capacity; waste is read on the cluster.
- Performance from the KPI before raw counters: one score covers depth and breadth; the sub-metric points to the flow.
- Consumption inside performance: it explains the contention found in steps 2-3; utilization alone does not show whether a VM waits.
- Capacity last and short: a host is sized as part of its cluster, so only the memory state and a hot host are read here.

## Interpretation
- Present health and future health are read separately, never as one score.
- ESXi Performance red with low utilization → contention from something other than load: limits, NUMA placement, a noisy VM, storage below the host.
- ESXi Performance green with high utilization → the host works hard and serves its VMs; a capacity question, not a performance one.

## Documentation guidance (esxtop)
- Performance Best Practices for vSphere 9.1 gives esxtop utilization levels for a host: load average and a PCPU ceiling and warning ([`vsphere/tools/esxtop/cpu`](../../tools/esxtop/cpu.md), section Documentation guidance).
- These levels describe a host in normal operation. They say nothing about the loss of a host: in a cluster of N identical hosts with one failure to tolerate, the N - 1 hosts left carry the whole load, so each runs at N / (N - 1) times its normal utilization. A host just under 80% in a small cluster lands above 90% after a failure. The check belongs to the cluster (step 8), not to the host.
- Knowledge base reading: these are utilization levels, so they are capacity signals. Confirm a performance problem with the contention of the host's VMs (step 2). Load average 1.00 means all PCPUs fully used. See [`vsphere/tools/esxtop/cpu`](../../tools/esxtop/cpu.md).

## Misconceptions
- "Host CPU at 90%, so VMs are slow" → check ESXi Performance: worst VM Ready and Co-stop.
- "Host Ready is low, so every VM is fine" → it is an average. Check the worst VM.
- "Demand 130%, so the host is overloaded" → check Core Utilization, Thread Utilization and VM contention.
- "Host memory Consumed at 95%, so add memory" → check balloon, swap-in and worst VM memory Latency.
- "The host is up and ESXi Performance is green, so it is healthy" → health at present time only; safety (security, compliance, configuration) is part of present health, and capacity is read separately under future health.
- "Every host is below the 80% esxtop ceiling, so nothing to do" → the ceiling is for normal operation. Multiply by N / (N - 1) for the load after one host is lost; HA admission control does not warn, because it counts reservations, not usage.
- "Hosts are busy, so add a host now" → high utilization with no VM waiting is not a defect; the reason to add capacity is the load after a failure, decided in the cluster check.

## Metadata
```yaml
id: vsphere/object-types/esxi/esxi-health-check
retriever_guide: health-check
scope: vsphere
technology:
- cpu
- gpu
- memory
- storage
- network
pillar:
- performance
- capacity
product:
- vsphere
- vcf-operations
object:
- HostSystem
internal_derive:
- vsphere/object-types/esxi/esxi-performance
- vsphere/object-types/esxi/esxi-slow
- sp5-framework/concepts/health-check
- vsphere/technology/cpu/metrics/comparisons/host-contention-metrics
- vsphere/technology/cpu/metrics/comparisons/host-consumption-metrics
- vsphere/technology/cpu/decision-tree/host-cpu-capacity-headroom
- vsphere/technology/memory/metrics/comparisons/host-memory-metrics
- vsphere/technology/storage/concepts/esxi-storage-latency-stack
- vsphere/technology/cpu/troubleshooting/vm-cpu-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/technology/memory/metrics/host/latency
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/host/errors
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/cpu/metrics/host/utilization
- vsphere/technology/cpu/metrics/host/peak-core-usage
- vsphere/technology/memory/metrics/host/consumed
- vsphere/technology/memory/metrics/host/utilization
- vsphere/technology/memory/concepts/memory-tiering
- vsphere/technology/storage/metrics/host/disk
- vsphere/technology/storage/metrics/host/adapter-and-path
- vsphere/technology/network/metrics/host/throughput
- vsphere/technology/gpu/gpu-monitoring
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/architecture/overhead
- vsphere/technology/memory/metrics/host/state
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/cluster-health-check
related:
- sp5-framework/concepts/health-check
- vsphere/object-types/vm/vm-health-check
- vsphere/object-types/cluster/cluster-health-check
- vsphere/architecture/provider-consumer
- vsphere/tools/vsphere-client/performance-guidance
- vsphere/tools/esxtop/cpu
source:
  document: Knowledge base; vSphere 9.1 documentation; Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: Linked files in each step; section 'Documentation guidance (esxtop)' from ESX CPU Considerations (pp. 27-28)
corrections: []
review_notes:
- "Definition, first line: 'scheduled or on-demand check'. The author said the health check is not on-demand (2026-12-22); the on-request clause of sp5-framework/concepts/health-check is open for the author. Change this line with it."
status: draft
```

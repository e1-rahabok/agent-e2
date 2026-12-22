# ESXi Memory slow

## Symptom
- The worst VM Memory Latency on a host is high, the host memory State is Soft or worse, or VMs on the host show ballooned, compressed or swapped memory.
- Started from step 5 of [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), or from steps 3, 5 and 8 of [`vsphere/object-types/esxi/esxi-health-check`](../../object-types/esxi/esxi-health-check.md).
- ESXi has no memory contention of its own: its memory wait is the wait of its VMs. The drill down goes below the host: tiering, swap storage, hardware, then the cluster.

## Flow
```mermaid
flowchart TD
  S1[1. Worst VM Memory Latency of the host above threshold?] -->|no| E1[Stop: the host is not the cause]
  S1 -->|yes| S2[2. Memory State: High, Clear, Soft, Hard or Low?]
  S2 -->|High or Clear| E2[Stop: the host is not the cause]
  S2 -->|Soft or worse| S3[3. Ballooned, compressed and swapped on the host]
  S3 --> S4[4. Who consumes: VMs, kernel, vSAN, NSX, overhead]
  S4 --> S5[5. Memory tiering: NVMe wait]
  S5 --> S6[6. Swap file placement and host cache]
  S6 --> S7[7. DIMM population and BIOS]
  S7 --> S8[8. Cluster headroom and balance]
  S5 -.-> D5[Is memory tiering slowing this host?]
  S6 -.-> D6[ESXi Storage slow]
  S8 -.-> D8[Cluster health check]
  click D5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  click D6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click D8 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/cluster/cluster-health-check.md" "Cluster health check" _blank
```

## Checks, in order
1. Worst VM Memory Latency (HostSystem, VirtualMachine). The worst VM on the host, because ESXi Memory Latency averages the VMs and hides the one that waits ([`vsphere/technology/memory/metrics/host/latency`](metrics/host/latency.md)). Limits: row Worst VM Memory Latency of HostSystem in the threshold catalog (`catalog/thresholds-performance`), and, for the breadth, the row 90th Percentile VM Memory Latency, whose limit is lower than the depth limit. Above → step 2. Otherwise → stop.
2. ESXi Memory State and memory reclaimed (HostSystem) ([`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md)). Memory reclaimed is the memory the host takes from its VMs by ballooning ([`vsphere/technology/memory/metrics/host/ballooned`](metrics/host/ballooned.md)), with the compressed and swapped memory of the host ([`vsphere/technology/memory/metrics/host/swap-used`](metrics/host/swap-used.md)). High and Clear: the host does not reclaim → stop: the host is not the cause. Soft: ballooning starts. Hard and Low: compression and swapping start; Low blocks new VM memory allocations (levels of each State: [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), sections States and Ballooning start point). Soft or worse → step 3.
3. Ballooned, compressed and swapped (HostSystem, VirtualMachine). The host totals, then the VMs that hold them. Swap out without swap in: past pressure, no wait yet. Swap in: the guest asks for pages back, so the wait is real ([`vsphere/technology/memory/concepts/swap-and-compression`](concepts/swap-and-compression.md)). → step 4.
4. ESXi Memory Consumed (HostSystem) ([`vsphere/technology/memory/metrics/host/consumed`](metrics/host/consumed.md)). It is VM pages plus the kernel, vSAN, NSX and VM overhead, so it exceeds the sum of the VMs ([`vsphere/technology/memory/concepts/memory-overhead`](concepts/memory-overhead.md)). High Consumed alone is not a problem: it holds guest cache. Reservations cannot be overcommitted: read Reservation available ([`vsphere/technology/memory/metrics/host/reservation`](metrics/host/reservation.md)). → step 5.
5. Memory tiering (HostSystem). On a tiered host, a fetch from NVMe is a wait that VM Memory Latency does not count → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md). Otherwise → step 6.
6. Swap file placement and host cache (HostSystem, Datastore). The swap file lives on a datastore, and a slow datastore turns every swap in into a long wait. Preferred: local SSD, then remote SSD, then the fastest storage; swap to host cache on SSD helps ([`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md)). A slow swap datastore → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../storage/troubleshooting/esxi-storage-slow.md). → step 7.
7. DIMM population and BIOS (HostSystem). DIMMs balanced across channels, no asymmetry across sockets ([`vsphere/technology/memory/configuration/memory-hardware`](configuration/memory-hardware.md)); BIOS memory settings ([`vsphere/object-types/esxi/configuration/bios-settings`](../../object-types/esxi/configuration/bios-settings.md)). → step 8.
8. Cluster headroom and balance (ClusterComputeResource). A host sized for HA runs below the ballooning point in normal operation ([`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section HA headroom). A host hotter than its peers → [`vsphere/object-types/cluster/cluster-health-check`](../../object-types/cluster/cluster-health-check.md).

## Order rationale
- The worst VM first: the host has no wait of its own, so its VMs score it.
- State next: it separates host pressure from no host pressure, and ends the flow when the host does not reclaim.
- What was reclaimed, then who consumes: the what before the why.
- Tiering before swap placement: a tiered host has a second wait that Latency misses.
- Hardware and cluster last: slowest to change, and the cluster is the next layer down.

## Interpretation
- State High with ballooned VMs: the host is not reclaiming, so the cause is not host pressure; the limit concept explains it ([`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md)).
- Soft with no swap in: pressure now, no wait yet.
- Hard with swap in on one VM: that VM's pages are cold or limited; read its limit and shares.

## Misconceptions
- "Host Consumed near 100% is a problem" → memory is cache; check balloon, swap in and VM contention.
- "Ballooning starts early, at a share of host memory well below full" → it starts in the Soft State, see host-memory-states, section Ballooning start point.
- "Host memory Latency is low, so no VM waits" → check the worst VM.

## Metadata
```yaml
id: vsphere/technology/memory/esxi-memory-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- memory
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- HostSystem
internal_derive:
- vsphere/technology/memory/metrics/host/latency
- vsphere/technology/memory/metrics/host/state
- vsphere/technology/memory/metrics/host/consumed
- vsphere/technology/memory/metrics/host/reservation
- vsphere/technology/memory/concepts/host-memory-states
- vsphere/technology/memory/concepts/memory-limit
- vsphere/technology/memory/concepts/swap-and-compression
- vsphere/technology/memory/concepts/memory-overhead
- vsphere/technology/memory/configuration/host-level-swapping
- vsphere/technology/memory/configuration/memory-hardware
- vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/object-types/cluster/cluster-health-check
related:
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/esxi/esxi-performance
source:
  document: Knowledge base synthesis of the files in internal_derive
  path: n/a
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 3 to 8 against field practice; step 2 (State separates host pressure from a limit) follows host-memory-states and memory-limit.'
status: draft
```

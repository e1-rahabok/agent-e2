# ESXi Memory slow

## Symptom
- The worst VM Memory Latency on a host is high, the host memory State is Soft or worse, or VMs on the host show ballooned, compressed or swapped memory.
- A past slow period: at the default statistics level, vCenter keeps the history of the swap-in rate and the balloon only. The other memory counters are level 2: read them in VCF Operations, or raise the level.
- Started from step 2.1 or step 3.4 of [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), from step 1.1.1 of [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md), or from step 2 of [`vsphere/object-types/esxi/esxi-health-check`](../../object-types/esxi/esxi-health-check.md).
- The host is not performing when its VMs wait for memory ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). ESXi has no memory contention of its own: its memory wait is the wait of its VMs. The drill down goes below the host: tiering, swap storage, hardware, then the cluster.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Worst memory wait of the VMs"]
    S112["1.1.2 Am I alone?"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Reclamation rates on the host"]
    S22["2.2 ESXi Memory Consumed: VMs, kernel, vSAN, NSX, overhead"]
    S23["2.3 Memory tiering: NVMe wait"]
    S24["2.4 Swap file placement"]
    S25["2.5 Cluster headroom and balance"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25
  S11 -->|above its limit, or a guest pages under a balloon| S111["1.1.1 ESXi Memory State and memory reclaimed"]
  S11 -->|compare the hosts| S112
  S111 -->|Soft or worse| Cause
  S112 -->|own cause, Soft or worse| Cause
  S112 -->|other hosts short too| TC
  S111 -->|limit on one VM| TV(["Next object: VM Memory slow"])
  S111 -->|limit on a pool| TR(["Next object: Resource pool Memory slow"])
  S23 -->|NVMe wait| TT(["Details: Is memory tiering slowing this host?"])
  S24 -->|slow datastore| TS(["Details: ESXi Storage slow"])
  S25 -->|hotter than its peers| TC(["Next object: Cluster Memory slow"])
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click TR "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click TT "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
  class TV,TR,TT,TS,TC detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Steps 1.1.1 and 1.1.2 follow 1.1 only. A failing DIMM and the DIMM population raise no memory wait: the ESXi host is slow flow checks them.

### 1. Problem

1.1 Worst memory wait of the VMs (HostSystem, VirtualMachine).
   - Read VM Memory Latency and, on a tiered host, NVMe wait of the VMs on the host, at the 20-second peak. See [`vsphere/technology/memory/metrics/host/latency`](metrics/host/latency.md).
   - Compare the sum of the worst VM with the row Worst VM Memory Latency of HostSystem in `catalog/thresholds-performance`. This row is the depth limit.
   - Compare the 90th percentile with the row 90th Percentile VM Memory Latency. This row is the breadth limit, and it is lower than the depth limit.
   - If VMs are ballooned, read the guest page-in of the VMs with the largest balloon, as in step 2.1 of [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md). A balloon can slow a guest while the memory wait is green.
   - If a value is above its limit, or a guest pages in because of the balloon, → step 1.1.1 and → step 1.1.2, to compare the hosts.
   - If nothing waits, return to the parent flow.

1.1.1 ESXi Memory State and memory reclaimed (HostSystem).
   - Do this step only when Worst memory wait of the VMs is above its limit, or a guest pages in because of the balloon.
   - Read ESXi Memory State in the slow period. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md) and [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section Reading the state of a slow period.
   - Read the reclaimed memory: the ballooned memory that the host takes from its VMs ([`vsphere/technology/memory/metrics/host/ballooned`](metrics/host/ballooned.md)), and the compressed and swapped memory of the host ([`vsphere/technology/memory/metrics/host/swap-used`](metrics/host/swap-used.md)).
   - Soft: ballooning starts. Hard or Low: compression and swapping start, and in Low the host also blocks new memory allocations of the VMs. → phase 2.
   - High or Clear: the host does not reclaim memory now. A balloon target or swap target above 0 means a limit: → [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md) for one VM, or → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md) when the VMs share a pool. Targets at 0 with swap-in or decompression are pages reclaimed in the past: open the VM flow for those VMs.
   - NVMe wait above 0: do the step Memory tiering, in every state.

1.1.2 Am I alone? (HostSystem).
   - Do this step only when a value of Worst memory wait of the VMs is above its limit, the worst VM or the 90th percentile, or a guest pages in because of the balloon.
   - Read on the other hosts of the cluster, same period, what is not green here: VM Memory Latency plus NVMe wait, worst VM and 90th percentile; guest page-in under a balloon; ESXi Memory State; ballooned, compressed and swapped memory. Leave out an idle host: all green, ESXi Memory Consumed low.
   - Not alone: several hosts show it: → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md). If it opened this flow, use its result and do not open it again.
   - Own cause (alone, no other host busy, clearly worse, or the cluster flow found none): the cause is on this host, → phase 2. Alone does not clear the cluster.

### 2. Cause
Do this phase only when ESXi Memory State and memory reclaimed shows Soft or worse and Am I alone? finds that the cause is on this host. Do all the steps, also when one of them finds a cause. Memory tiering also runs in every state when NVMe wait is part of the memory wait.

2.1 Reclamation rates on the host (HostSystem, VirtualMachine).
   - Read the swap-out and compression rates: reclamation now. Read the swap-in and decompression rates: the wait. The amounts show only what is held. See [`vsphere/technology/memory/concepts/swap-and-compression`](concepts/swap-and-compression.md).
   - A VM that swaps in touches pages that ESXi took: it has a limit, low shares or a working set that grew. For the VMs that swap in, open the flow [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), unless that flow opened this one.

2.2 ESXi Memory Consumed (HostSystem).
   - Read ESXi Memory Consumed by consumer, and compare each with the time before the slow period. See [`vsphere/technology/memory/metrics/host/consumed`](metrics/host/consumed.md). It contains the pages of the VMs, the kernel, vSAN, NSX and the VM overhead, so it is above the sum of the VMs. See [`vsphere/technology/memory/concepts/memory-overhead`](concepts/memory-overhead.md).
   - High ESXi Memory Consumed alone is no problem. If the VMs grew, find them. If the kernel, vSAN or NSX grew, name it.
   - Read the reserved memory. See [`vsphere/technology/memory/metrics/host/reservation`](metrics/host/reservation.md). Much reserved and idle memory leaves the other VMs to give all the pages.
   - If active memory is close to the capacity, the host needs fewer VMs or more memory.

2.3 Memory tiering (HostSystem).
   - Do this step when NVMe wait is part of the memory wait, in every state of the host.
   - → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md).

2.4 Swap file placement (HostSystem, Datastore).
   - Do this step only when the host has swap-in. The datastore of the swap file sets the length of each swap-in.
   - Find the datastore of the swap files and its read latency. The order of preference is: local SSD, then remote SSD, then the fastest storage. A new location applies at the next power-on, or at a vMotion to a host with another location. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - If the datastore of the swap files is slow, → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../storage/troubleshooting/esxi-storage-slow.md).

2.5 Cluster headroom and balance (ClusterComputeResource).
   - Read ESXi Memory State and ESXi Memory Consumed (%) of the peers. A host that is sized for HA stays below the ballooning point in normal operation. See [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section HA headroom.
   - One full host among hosts with free memory is a placement problem.
   - Action: move VMs with vMotion to a host with free memory, which works at once. Reduce oversized VMs, which needs a power-off. Add memory or hosts, which takes longest.
   - If the host is hotter than its peers, → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md), unless that flow opened this one.

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at What the affected VMs share, and the children, the step after its parallel checks. If another flow opened this flow, return to that flow instead.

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
- vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/technology/memory/cluster-memory-slow
- vsphere/technology/memory/resource-pool-memory-slow
- vsphere/technology/memory/vm-memory-slow
- guest-os/memory/guest-os-memory-pressure
- vsphere/object-types/esxi/esxi-slow
related:
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/esxi/esxi-performance
source:
  document: Knowledge base synthesis of the files in internal_derive; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'project/sources/technology-slow-flows.md > Memory: causes at the ESXi host'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.5 against field practice.'
- 'To check: Section ''Checks'', step 1.1.1: the use of the balloon and swap targets to tell a limit from the past is Claude''s judgment.'
status: draft
```

# ESXi Memory slow

## Symptom
- The worst VM Memory Latency on a host is high, the host memory State is Soft or worse, or VMs on the host show ballooned, compressed or swapped memory.
- A past slow period: at the default statistics level, vCenter keeps the history of the swap-in rate and the balloon only. The other memory counters are level 2: read them in VCF Operations, or raise the level.
- Started from step 2.1 or step 3.4 of [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), from step 2.1 of [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md), or from step 2 of [`vsphere/object-types/esxi/esxi-health-check`](../../object-types/esxi/esxi-health-check.md).
- The host is not performing when its VMs wait for memory ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). ESXi has no memory contention of its own: its memory wait is the wait of its VMs. The drill down goes below the host: tiering, swap storage, hardware, then the cluster.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Worst memory wait of the VMs"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Reclamation rates on the host"]
    S32["3.2 ESXi Memory Consumed: VMs, kernel, vSAN, NSX, overhead"]
    S33["3.3 Memory tiering: NVMe wait"]
    S34["3.4 Swap file placement"]
    S35["3.5 Cluster headroom and balance"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35
  S11 -->|above its limit, or a guest pages under a balloon| S111["1.1.1 ESXi Memory State and memory reclaimed"]
  S11 -->|a value above its limit, or a guest pages under a balloon| Alone
  S111 -->|Soft or worse| Cause
  S21 -->|own cause, Soft or worse| Cause
  S21 -->|other hosts short too| TC
  S111 -->|limit on one VM| TV(["Next object: VM Memory slow"])
  S111 -->|limit on a pool| TR(["Next object: Resource pool Memory slow"])
  S33 -->|NVMe wait| TT(["Details: Is memory tiering slowing this host?"])
  S34 -->|slow datastore| TS(["Details: ESXi Storage slow"])
  S35 -->|hotter than its peers| TC(["Next object: Cluster Memory slow"])
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-slow.md" "VM Memory slow" _blank
  click TR "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click TT "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
  class TV,TR,TT,TS,TC detail
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. Step 1.1.1 follows 1.1 only. A failing DIMM and the DIMM population raise no memory wait: the ESXi host is slow flow checks them. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Problem

1.1 Worst memory wait of the VMs (HostSystem, VirtualMachine).
   - Read VM Memory Latency and, on a tiered host, NVMe wait of the VMs on the host, at the 20-second peak. See [`vsphere/technology/memory/metrics/host/latency`](metrics/host/latency.md).
   - Compare the sum of the worst VM with the row Worst VM Memory Latency of HostSystem in `catalog/thresholds-performance`. This row is the depth limit.
   - Compare the 90th percentile with the row 90th Percentile VM Memory Latency. This row is the breadth limit, and it is lower than the depth limit.
   - If VMs are ballooned, read the guest page-in of the VMs with the largest balloon, as in step 3.1 of [`guest-os/memory/guest-os-memory-pressure`](../../../guest-os/memory/guest-os-memory-pressure.md). A balloon can slow a guest while the memory wait is green.
   - If a value is above its limit, or a guest pages in because of the balloon, → step 1.1.1 and → phase 2, to compare the hosts.
   - If nothing waits, return to the parent flow.

1.1.1 ESXi Memory State and memory reclaimed (HostSystem).
   - Do this step only when Worst memory wait of the VMs is above its limit, or a guest pages in because of the balloon.
   - Read ESXi Memory State in the slow period. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md) and [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section Reading the state of a slow period.
   - Read the reclaimed memory: the ballooned memory that the host takes from its VMs ([`vsphere/technology/memory/metrics/host/ballooned`](metrics/host/ballooned.md)), and the compressed and swapped memory of the host ([`vsphere/technology/memory/metrics/host/swap-used`](metrics/host/swap-used.md)).
   - Soft: ballooning starts. Hard or Low: compression and swapping start, and in Low the host also blocks new memory allocations of the VMs. → phase 3.
   - High or Clear: the host does not reclaim memory now. A balloon target or swap target above 0 means a limit: → [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md) for one VM, or → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md) when the VMs share a pool. Targets at 0 with swap-in or decompression are pages reclaimed in the past: open the VM flow for those VMs.
   - NVMe wait above 0: do the step Memory tiering, in every state.

### 2. Am I alone?
Do this phase only when Worst memory wait of the VMs (step 1.1) is above its limit, the worst VM or the 90th percentile, or a guest pages in because of the balloon.

2.1 Am I alone? (HostSystem).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - Read on the other hosts of the cluster, same period: VM Memory Latency plus NVMe wait, worst VM and 90th percentile; guest page-in under a balloon; ESXi Memory State; ballooned, compressed and swapped memory.
   - A group, most hosts, or an outlier: → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md).
   - Own cause: → phase 3.

### 3. Cause
Do this phase only when ESXi Memory State and memory reclaimed shows Soft or worse and Am I alone? finds that the cause is on this host. Do all the steps, also when one of them finds a cause. Memory tiering also runs in every state when NVMe wait is part of the memory wait.

3.1 Reclamation rates on the host (HostSystem, VirtualMachine).
   - Read the swap-out and compression rates: reclamation now. Read the swap-in and decompression rates: the wait. The amounts show only what is held. See [`vsphere/technology/memory/concepts/swap-and-compression`](concepts/swap-and-compression.md).
   - A VM that swaps in touches pages that ESXi took: it has a limit, low shares or a working set that grew. For the VMs that swap in, open the flow [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), unless that flow opened this one.
   - If the swap-out and compression rates are 0, the host does not swap out or compress now. The swapped pages that VMs read back were taken in the past. This does not clear the balloon: in the state Soft, the host takes memory through the balloon only.

3.2 ESXi Memory Consumed (HostSystem).
   - Read ESXi Memory Consumed by consumer, and compare each with the time before the slow period. See [`vsphere/technology/memory/metrics/host/consumed`](metrics/host/consumed.md). It contains the pages of the VMs, the kernel, vSAN, NSX and the VM overhead, so it is above the sum of the VMs. See [`vsphere/technology/memory/concepts/memory-overhead`](concepts/memory-overhead.md).
   - High ESXi Memory Consumed alone is no problem. If the VMs grew, name the VMs whose VM Memory Consumed rose the most. If the kernel, vSAN or NSX grew, name it.
   - Read the reserved memory. See [`vsphere/technology/memory/metrics/host/reservation`](metrics/host/reservation.md). If much of it is reserved and idle, the other VMs give all the pages, and the reservations are a possible cause. Advise the VMware admin to lower each reservation that exceeds the active working set of its VM.
   - If active memory is close to the capacity, the load is a possible cause. Advise the VMware admin to run fewer VMs on the host, or to add memory.

3.3 Memory tiering (HostSystem).
   - Do this step when NVMe wait is part of the memory wait, in every state of the host.
   - → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md).

3.4 Swap file placement (HostSystem, Datastore).
   - Do this step only when the host has swap-in. The datastore of the swap file sets the length of each swap-in.
   - Read which datastore holds the swap files, and its read latency. No source gives a limit for it, so compare it with the other datastores of the host.
   - If it is slow, it lengthens each swap-in and is not the reason for the swapping. → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../storage/troubleshooting/esxi-storage-slow.md).
   - For a slow datastore, advise the VMware admin to put the swap files on faster storage. The order of preference is: local SSD, then remote SSD, then the fastest storage. The new location applies at the next power-on, or at a vMotion to a host with another location. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).

3.5 Cluster headroom and balance (ClusterComputeResource).
   - Read ESXi Memory State and ESXi Memory Consumed (%) of the peers. A host that is sized for HA stays below the ballooning point in normal operation. See [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section HA headroom.
   - If this host is Soft or worse and its peers have free memory, the placement is the cause. If the peers are Soft or worse too, the cluster is short of memory.
   - If this step finds the cause, advise the VMware admin to move VMs with vMotion to a host with free memory, which works at once, to reduce oversized VMs, which needs a power-off, or to add memory or hosts, which takes longest.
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

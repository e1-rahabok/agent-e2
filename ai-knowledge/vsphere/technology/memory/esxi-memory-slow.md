# ESXi Memory slow

## Symptom
- The worst VM Memory Latency on a host is high, the host memory State is Soft or worse, or VMs on the host show ballooned, compressed or swapped memory.
- Started from step 2.4 of [`vsphere/technology/memory/vm-memory-slow`](vm-memory-slow.md), or from step 2 of [`vsphere/object-types/esxi/esxi-health-check`](../../object-types/esxi/esxi-health-check.md).
- The host is not performing when its VMs wait for memory ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). ESXi has no memory contention of its own: its memory wait is the wait of its VMs. The drill down goes below the host: tiering, swap storage, hardware, then the cluster.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 Worst VM Memory Latency of the host"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Ballooned, compressed and swapped on the host"]
    S22["2.2 ESXi Memory Consumed: VMs, kernel, vSAN, NSX, overhead"]
    S23["2.3 Memory tiering: NVMe wait"]
    S24["2.4 Swap file placement and host cache"]
    S25["2.5 DIMM population and BIOS"]
    S26["2.6 Failing DIMM"]
    S27["2.7 Cluster headroom and balance"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27
  S11 -->|above its limit| S111["1.1.1 ESXi Memory State and memory reclaimed"]
  S111 -->|Soft or worse| Cause
  S23 -->|tiered host| TT["Is memory tiering slowing this host?"]
  S24 -->|slow datastore| TS["ESXi Storage slow"]
  S27 -->|hotter than its peers, or several hosts short| TC["Cluster Memory slow"]
  click TT "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 1.1.1 follows 1.1 only.

### 1. Problem

1.1 Worst VM Memory Latency (HostSystem, VirtualMachine).
   - Read VM Memory Latency of the worst VM on the host. Reason: ESXi Memory Latency is an average of the VMs, and it hides the VM that waits. See [`vsphere/technology/memory/metrics/host/latency`](metrics/host/latency.md).
   - Compare it with the row Worst VM Memory Latency of HostSystem in `catalog/thresholds-performance`. This row is the depth limit.
   - Compare the 90th percentile with the row 90th Percentile VM Memory Latency. This row is the breadth limit, and it is lower than the depth limit.
   - If a value is above its limit, → step 1.1.1.
   - If no value is above its limit, stop.

1.1.1 ESXi Memory State and memory reclaimed (HostSystem).
   - Do this step only when Worst VM Memory Latency is above its limit.
   - Read ESXi Memory State. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md).
   - Read the reclaimed memory: the ballooned memory that the host takes from its VMs ([`vsphere/technology/memory/metrics/host/ballooned`](metrics/host/ballooned.md)), and the compressed and swapped memory of the host ([`vsphere/technology/memory/metrics/host/swap-used`](metrics/host/swap-used.md)).
   - If the state is High or Clear, the host does not reclaim memory. Stop: the host is not the cause.
   - If the state is Soft, ballooning starts. → phase 2.
   - If the state is Hard or Low, compression and swapping start. In Low, the host also blocks new memory allocations of the VMs. → phase 2.
   - For the levels of each state, see [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), sections States and Ballooning start point.

### 2. Cause
Do this phase only when ESXi Memory State and memory reclaimed shows Soft or worse. Do all the steps, also when one of them finds a cause.

2.1 Ballooned, compressed and swapped (HostSystem, VirtualMachine).
   - Read the totals of the host. Then find the VMs that hold this memory. See [`vsphere/technology/memory/concepts/swap-and-compression`](concepts/swap-and-compression.md).
   - If there is swap out and no swap in, the pressure is in the past, and no VM waits yet.
   - If there is swap in, the wait is real. Reason: the guest asks for its pages back.

2.2 ESXi Memory Consumed (HostSystem).
   - Read ESXi Memory Consumed. See [`vsphere/technology/memory/metrics/host/consumed`](metrics/host/consumed.md). It contains the pages of the VMs, the kernel, vSAN, NSX and the VM overhead, so it is above the sum of the VMs. See [`vsphere/technology/memory/concepts/memory-overhead`](concepts/memory-overhead.md).
   - If only ESXi Memory Consumed is high, there is no problem. Reason: it also contains the cache of the guests.
   - Read the reservation that is still available. Reason: a host cannot overcommit reservations. See [`vsphere/technology/memory/metrics/host/reservation`](metrics/host/reservation.md).

2.3 Memory tiering (HostSystem).
   - If the host has memory tiering, open the flow → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md). Reason: a fetch from NVMe is a wait that VM Memory Latency does not count.

2.4 Swap file placement and host cache (HostSystem, Datastore).
   - Find the datastore of the swap files. Reason: on a slow datastore, every swap-in is a long wait.
   - The order of preference is: local SSD, then remote SSD, then the fastest storage. Swap to host cache on SSD helps. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - If the datastore of the swap files is slow, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../storage/troubleshooting/esxi-storage-slow.md).

2.5 DIMM population and BIOS (HostSystem).
   - Make sure that the DIMMs are balanced across the channels and are the same on all sockets. See [`vsphere/technology/memory/configuration/memory-hardware`](configuration/memory-hardware.md).
   - Read the memory settings in the BIOS. See [`vsphere/object-types/esxi/configuration/bios-settings`](../../object-types/esxi/configuration/bios-settings.md).

2.6 Failing DIMM (HostSystem).
   - Read the hardware health of the host, and the memory error lines in vmkernel.log.
   - If there is a storm of corrected errors in the slow period, a DIMM is the cause. Replace the DIMM.
   - Reason: a DIMM that continues to correct errors, or whose pages ESXi retires, can slow a host long before it fails.

2.7 Cluster headroom and balance (ClusterComputeResource).
   - Compare the memory use of the host with its peers. A host that is sized for HA stays below the ballooning point in normal operation. See [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section HA headroom.
   - If the host is hotter than its peers, or if several hosts are short of memory, open the flow → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md).

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at What the affected VMs share, and the children, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- The worst VM first: the host has no wait of its own, so its VMs score it.
- State next: it separates host pressure from no host pressure, and ends the flow when the host does not reclaim.
- The steps of phase 2 do not depend on each other. A person who does one step at a time reads what was reclaimed before who consumes it: the what before the why.
- Memory tiering has a step of its own: a tiered host has a second wait that Latency misses.
- That person reads hardware and cluster last: slowest to change, and the cluster is the next layer down.

## Interpretation
- State High with ballooned VMs: the host is not reclaiming, so the cause is not host pressure; the limit concept explains it ([`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md)).
- Soft with no swap in: pressure now, no wait yet.
- Hard with swap in on one VM: that VM's pages are cold or limited; read its limit and shares.

## Misconceptions
- "Host Consumed near 100% is a problem" → memory is cache; check balloon, swap in and VM contention.
- "Ballooning starts early, at a share of host memory well below full" → it starts in the Soft State, see host-memory-states, section Ballooning start point.
- "Host memory Latency is low, so no VM waits" → check the worst VM.
- "A DIMM that corrects its errors costs nothing" → a storm of corrected errors can slow the host before the DIMM fails.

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
- vsphere/technology/memory/cluster-memory-slow
- vsphere/architecture/log-files
- vsphere/object-types/esxi/esxi-slow
related:
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/esxi/esxi-performance
source:
  document: Knowledge base synthesis of the files in internal_derive; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'project/sources/technology-slow-flows.md > Memory: causes at the ESXi host; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.7 against field practice; step 1.1.1 (State separates host pressure from a limit) follows host-memory-states and memory-limit.'
- 'To check: Section ''Checks'', step 2.6 (failing DIMM) comes from search summaries of Broadcom KB 434881 and KB 441951, not read in full (https://knowledge.broadcom.com/external/article/434881).'
status: draft
```

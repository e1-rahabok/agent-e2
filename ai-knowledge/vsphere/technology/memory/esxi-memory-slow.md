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
  S7 --> S8[8. Failing DIMM]
  S8 --> S9[9. Cluster headroom and balance]
  S9 --> S10[10. vCenter events]
  S10 --> S11[11. ESXi log]
  S11 --> S12[12. Broadcom KB articles]
  S5 -.-> D5[Is memory tiering slowing this host?]
  S6 -.-> D6[ESXi Storage slow]
  S9 -.-> D8[Cluster Memory slow]
  click D5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
  click D6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click D8 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Worst VM Memory Latency (HostSystem, VirtualMachine).
   - Read VM Memory Latency of the worst VM on the host. Reason: ESXi Memory Latency is an average of the VMs, and it hides the VM that waits. See [`vsphere/technology/memory/metrics/host/latency`](metrics/host/latency.md).
   - Compare it with the row Worst VM Memory Latency of HostSystem in `catalog/thresholds-performance`. This row is the depth limit.
   - Compare the 90th percentile with the row 90th Percentile VM Memory Latency. This row is the breadth limit, and it is lower than the depth limit.
   - If a value is above its limit, → step 2.
   - If no value is above its limit, stop.
2. ESXi Memory State and memory reclaimed (HostSystem).
   - Read ESXi Memory State. See [`vsphere/technology/memory/metrics/host/state`](metrics/host/state.md).
   - Read the reclaimed memory: the ballooned memory that the host takes from its VMs ([`vsphere/technology/memory/metrics/host/ballooned`](metrics/host/ballooned.md)), and the compressed and swapped memory of the host ([`vsphere/technology/memory/metrics/host/swap-used`](metrics/host/swap-used.md)).
   - If the state is High or Clear, the host does not reclaim memory. Stop: the host is not the cause.
   - If the state is Soft, ballooning starts. → step 3.
   - If the state is Hard or Low, compression and swapping start. In Low, the host also blocks new memory allocations of the VMs. → step 3.
   - For the levels of each state, see [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), sections States and Ballooning start point.
3. Ballooned, compressed and swapped (HostSystem, VirtualMachine).
   - Read the totals of the host. Then find the VMs that hold this memory. See [`vsphere/technology/memory/concepts/swap-and-compression`](concepts/swap-and-compression.md).
   - If there is swap out and no swap in, the pressure is in the past, and no VM waits yet.
   - If there is swap in, the wait is real. Reason: the guest asks for its pages back.
   - Go to → step 4.
4. ESXi Memory Consumed (HostSystem).
   - Read ESXi Memory Consumed. See [`vsphere/technology/memory/metrics/host/consumed`](metrics/host/consumed.md). It contains the pages of the VMs, the kernel, vSAN, NSX and the VM overhead, so it is above the sum of the VMs. See [`vsphere/technology/memory/concepts/memory-overhead`](concepts/memory-overhead.md).
   - If only ESXi Memory Consumed is high, there is no problem. Reason: it also contains the cache of the guests.
   - Read the reservation that is still available. Reason: a host cannot overcommit reservations. See [`vsphere/technology/memory/metrics/host/reservation`](metrics/host/reservation.md).
   - Go to → step 5.
5. Memory tiering (HostSystem).
   - If the host has memory tiering, open the flow → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md). Reason: a fetch from NVMe is a wait that VM Memory Latency does not count.
   - If the host has no memory tiering, → step 6.
6. Swap file placement and host cache (HostSystem, Datastore).
   - Find the datastore of the swap files. Reason: on a slow datastore, every swap-in is a long wait.
   - The order of preference is: local SSD, then remote SSD, then the fastest storage. Swap to host cache on SSD helps. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - If the datastore of the swap files is slow, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](../storage/troubleshooting/esxi-storage-slow.md).
   - Go to → step 7.
7. DIMM population and BIOS (HostSystem).
   - Make sure that the DIMMs are balanced across the channels and are the same on all sockets. See [`vsphere/technology/memory/configuration/memory-hardware`](configuration/memory-hardware.md).
   - Read the memory settings in the BIOS. See [`vsphere/object-types/esxi/configuration/bios-settings`](../../object-types/esxi/configuration/bios-settings.md).
   - Go to → step 8.
8. Failing DIMM (HostSystem).
   - Read the hardware health of the host, and the memory error lines in vmkernel.log.
   - If there is a storm of corrected errors in the slow period, a DIMM is the cause. Replace the DIMM.
   - Reason: a DIMM that continues to correct errors, or whose pages ESXi retires, can slow a host long before it fails.
   - Go to → step 9.
9. Cluster headroom and balance (ClusterComputeResource).
   - Compare the memory use of the host with its peers. A host that is sized for HA stays below the ballooning point in normal operation. See [`vsphere/technology/memory/concepts/host-memory-states`](concepts/host-memory-states.md), section HA headroom.
   - If the host is hotter than its peers, or if several hosts are short of memory, open the flow → [`vsphere/technology/memory/cluster-memory-slow`](cluster-memory-slow.md).
   - Go to → step 10.
10. vCenter events (HostSystem).
   - Search the events of the host in the slow period for VMs that moved onto it (DRS, HA restart), and for a peer in maintenance mode.
   - Search for a memory hardware alarm, and for a change of a reservation.
   - No event shows ballooning or swapping.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 11.
11. ESXi log (HostSystem).
   - Search vmkernel.log for the memory error lines of a DIMM. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Search vmkernel.log for `MemSchedAdmit`, a memory request that the host refused. A management agent that is out of memory also shows there, and such a host answers slowly.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 12.
12. Broadcom KB articles (HostSystem).
   - Search for "correctable ECC" and "memory admission check failed". Add the ESXi build and the server model.
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- The worst VM first: the host has no wait of its own, so its VMs score it.
- State next: it separates host pressure from no host pressure, and ends the flow when the host does not reclaim.
- What was reclaimed, then who consumes: the what before the why.
- Tiering before swap placement: a tiered host has a second wait that Latency misses.
- Hardware and cluster last among the causes: slowest to change, and the cluster is the next layer down.
- Events, log and KB last: they add what the counters do not show.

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
related:
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/esxi/esxi-health-check
- vsphere/object-types/esxi/esxi-performance
source:
  document: Knowledge base synthesis of the files in internal_derive; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'project/sources/technology-slow-flows.md > Memory: causes at the ESXi host; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 3 to 9 against field practice; step 2 (State separates host pressure from a limit) follows host-memory-states and memory-limit.'
- 'To check: Section ''Checks, in order'', steps 8 and 11 (failing DIMM, `MemSchedAdmit`, agents) come from search summaries of Broadcom KB 434881, KB 441951, KB 318439 and KB 318664, not read in full (https://knowledge.broadcom.com/external/article/434881, https://knowledge.broadcom.com/external/article/318439).'
status: draft
```

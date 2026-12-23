# VM Memory slow

## Symptom
- VM memory Latency (VCF Operations: Memory Contention) is high, or the memory row of VM Performance (%) is yellow or worse.
- Entered from [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md) (step 3), a health check performance step, or an alert.

## Flow
```mermaid
flowchart TD
  S1[1. Latency high? On a tiered host, NVMe wait above 0?] -->|no| E1[Stop: memory is not the cause]
  S1 -->|NVMe wait only| S5
  S1 -->|no, but ballooned| S3
  S1 -->|yes| S2[2. Swap-in or decompression?]
  S2 --> S3[3. Memory limit on the VM or its pool]
  S3 --> S4[4. Shares and reservation against other VMs]
  S4 --> S5[5. Host memory pressure]
  S5 --> S6[6. Balloon driver]
  S6 --> S7[7. Storage of the swap file]
  S7 --> S8[8. Remote memory across NUMA nodes]
  S8 --> S9[9. vCenter events]
  S9 --> S10[10. VM log and ESXi log]
  S10 --> S11[11. Broadcom KB articles]
  S3 -.->|limit on the pool| D3[Resource pool Memory slow]
  S5 -.->|tiered host| D5["Is memory tiering slowing this host?"]
  S5 -.->|host State Soft or worse| D5b["ESXi Memory slow"]
  click D3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/resource-pool-memory-slow.md" "Resource pool Memory slow" _blank
  click D5b "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/esxi-memory-slow.md" "ESXi Memory slow" _blank
  click D5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host.md" "Is memory tiering slowing this host?" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Latency (VirtualMachine).
   - Read VM Memory Latency. The limit is the row `VirtualMachine/Memory Wait`. See [`vsphere/technology/memory/metrics/virtual-motherboard/latency`](metrics/virtual-motherboard/latency.md).
   - VM Memory Latency shows that a VM waits for reclaimed pages. It leaves out the balloon. On a host with memory tiering, it does not count the fetches from NVMe.
   - If VM Memory Latency is high, → step 2.
   - If VM Memory Latency is low, VM Memory Ballooned is above the first level of its row, and the Guest OS is paging, → step 3. Reason: the balloon can slow the guest, and VM Memory Latency does not show it.
   - If VM Memory Latency is low without that balloon condition, and the host has memory tiering, read the NVMe read bandwidth and the NVMe wait of the VM. See [`vsphere/object-types/cluster/cluster-performance`](../../object-types/cluster/cluster-performance.md), section NVMe wait formula. If the NVMe wait is above 0, → step 5. If it is 0, stop.
   - If VM Memory Latency is low without that balloon condition, and the host has no memory tiering, stop.
2. Swap-in rate and decompression rate (VirtualMachine).
   - Read the swap-in rate and the decompression rate of the VM. They show the source of the wait. See [`vsphere/technology/memory/metrics/virtual-motherboard/swap-in-rate`](metrics/virtual-motherboard/swap-in-rate.md).
   - Go to → step 3.
3. Memory limit (VirtualMachine).
   - Read the memory Limit of the VM.
   - Read VM Memory Consumed, the memory that the VM holds on the host. Very high consumption can cause the latency of step 1.
   - If VM Memory Consumed stays flat near the limit, the limit is the cause, even when the host has free memory. See [`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md) and [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - After someone raises the limit, the wait ends slowly. Reason: a swapped page comes back only when the guest touches it.
   - If the VM has no limit and VM Memory Consumed is still flat, or if other VMs of the pool also wait, look for the limit of the pool or of a parent pool. Open the flow → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md).
   - Go to → step 4.
4. Shares and reservation (VirtualMachine).
   - Compare the memory shares and the reservation of the VM with the other VMs of the host.
   - If the VM is in a resource pool, find out if the pool has enough for all its VMs.
   - Shares act only when the host is short of memory.
   - ESXi takes more memory from a VM that holds much idle memory, so a VM with low active memory loses its pages first.
   - Go to → step 5.
5. Host memory pressure (HostSystem).
   - Read the swap out, the compressed memory and the ballooned memory of the other VMs on the host. See [`vsphere/technology/memory/concepts/swap-and-compression`](concepts/swap-and-compression.md).
   - If there is swap out and no swap in, the pressure is in the past, and no VM waits yet.
   - If the host has memory tiering, read the NVMe read bandwidth of the VM. A fetch from NVMe is a wait that VM Memory Latency does not always count. Open the flow → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md).
   - If the ESXi Memory State is Soft or worse, open the flow → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md).
   - If the ESXi Memory State is not Soft or worse, → step 6.
6. Balloon driver (VirtualMachine).
   - Find out if the balloon driver is installed and if VMware Tools runs. VMware Tools installs the driver. See [`vsphere/technology/memory/concepts/ballooning`](concepts/ballooning.md) and [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md).
   - If this VM has swap and no balloon, and the VMs beside it balloon, the missing driver is the cause.
   - Reason: without the driver, or when VMware Tools does not run, ESXi cannot balloon the VM. ESXi then compresses and swaps sooner, and both cost more.
   - Go to → step 7.
7. Storage of the swap file (Datastore).
   - If step 2 found no swap-in, the swap file is not the cause.
   - If step 2 found swap-in, find the datastore of the swap file and read its latency. Reason: every swap-in is a read from the swap file, so a slow datastore makes each wait long.
   - The order of preference is: local SSD, then remote SSD, then the fastest storage that is left. Do not use a thin-provisioned LUN. See [`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md).
   - Go to → step 8.
8. Remote memory across NUMA nodes (VirtualMachine).
   - In esxtop, read N%L, the share of local memory. See [`vsphere/tools/esxtop/memory`](../../tools/esxtop/memory.md), section NUMA.
   - Reason: memory of another NUMA node is slower than local memory, and VM Memory Latency does not show this.
   - A VM is at risk when it has more vCPUs or more memory than one node. A VM is also at risk when CPU Hot Add is on. On virtual hardware 19 and older, CPU Hot Add hides the NUMA layout from the guest. See [`vsphere/technology/cpu/concepts/numa`](../cpu/concepts/numa.md) and [`vsphere/technology/cpu/concepts/virtual-numa`](../cpu/concepts/virtual-numa.md).
   - Go to → step 9.
9. vCenter events (VirtualMachine).
   - Search the events of the VM in the slow period for a change of its memory size, limit, shares or reservation.
   - Search for a move to another host, a power-on and a snapshot revert.
   - No event shows ballooning or swapping.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 10.
10. VM log and ESXi log (VirtualMachine, HostSystem).
   - Search the vmware.log of the VM for memory and VMware Tools lines.
   - Search the vmkernel.log of its host for `MemSchedAdmit`, a memory request that the host refused. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 11.
11. Broadcom KB articles (VirtualMachine).
   - Search for "ballooning swapping free memory limit" and "memory admission check failed". Add the ESXi build and the VMware Tools version.
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- Latency first: it is the memory wait from reclamation; ballooned, swapped and compressed memory are past reclamation, not a wait. On a tiered host, NVMe wait is the other memory wait, and Latency does not see it.
- The source of the wait next: swap-in and decompression say which reclamation the VM now pays for.
- A limit before shares: a limit causes the wait on a host with free memory.
- Host pressure after the VM settings: it explains why ESXi reclaimed from this VM.
- The balloon driver and the swap file after the pressure: they decide how much the reclamation hurts.
- NUMA last among the causes: it slows memory with no reclamation at all, and Latency does not show it.
- Events, log and KB last: they add what the counters do not show.

## Interpretation
- Swap out without swap in: past pressure, no wait yet.
- Latency with a flat Consumed near the limit: the limit is the cause.
- Swap without balloon, while other VMs balloon: the balloon driver does not run.
- Actions:
  - Put the VM swap file (vswp) on faster, lower-latency storage, such as host swap cache.
  - Raise memory shares or reservation to reduce swapping. In a resource pool, make sure the pool has enough for all its VMs.
  - Reduce assigned memory (right-size). Less to reclaim, lower risk.
  - Remove the VM limit.
  - Unswap the swapped pages. Not possible via API; possible with a manual command on the host, described in a third-party article, not in a vendor document.
  - Power-cycle the VM (power off, then on) in regular maintenance: power-off deletes the swap file and the future swap-in waits on those pages (vSphere 9.1 documentation, Delete Swap Files, p. 1876). A restart of the Guest OS keeps the VM running and its swap file. A page can be swapped out again later.

## Misconceptions
- "Balloon is in Latency" → Latency excludes balloon.
- "Latency is low, so memory is not the cause" → on a tiered host Latency does not count NVMe fetches; read NVMe wait first.
- "The host has free memory, so the VM cannot wait for memory" → a limit, or pages swapped or compressed in the past, cause a wait on a host with free memory ([`vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention`](../../object-types/cluster/concepts/cluster-utilization-vs-contention.md)).
- "The VM shows no ballooning, so the host did not reclaim from it" → without the balloon driver ESXi compresses and swaps instead.

## Metadata
```yaml
id: vsphere/technology/memory/vm-memory-slow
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
- VirtualMachine
internal_derive:
- vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/memory/metrics/virtual-motherboard/latency
- vsphere/technology/memory/concepts/swap-and-compression
- vsphere/technology/memory/metrics/virtual-motherboard/swap-in-rate
- vsphere/architecture/resource-controls
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/memory/concepts/memory-limit
- vsphere/technology/memory/resource-pool-memory-slow
- vsphere/technology/memory/concepts/ballooning
- vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices
- vsphere/technology/memory/configuration/host-level-swapping
- vsphere/tools/esxtop/memory
- vsphere/technology/cpu/concepts/numa
- vsphere/technology/cpu/concepts/virtual-numa
- vsphere/architecture/log-files
related:
- vsphere/technology/memory/metrics/virtual-motherboard/swapped
- vsphere/technology/memory/metrics/virtual-motherboard/compressed
- vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm
- sp5-framework/performance/performance-management
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'Memory > VM > Contention Metrics > Latency; Resource Management, Delete Swap Files (p. 1876); project/sources/technology-slow-flows.md > Memory: causes at the VM; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Interpretation'': the unswap command, from a third-party article not read (https://www.yellow-bricks.com/2016/06/02/memory-pages-swapped-can-unswap/); no vendor document found.'
- 'To check: Section ''Checks, in order'': the order of steps 6 to 8 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 8 (CPU Hot Add on virtual hardware 19 and older) and step 10 (`MemSchedAdmit`) come from search summaries of Broadcom KB 321931 and KB 318439, not read in full (https://knowledge.broadcom.com/external/article/321931, https://knowledge.broadcom.com/external/article/318439).'
status: draft
```

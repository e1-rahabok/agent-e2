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
1. Latency (VirtualMachine) ([`vsphere/technology/memory/metrics/virtual-motherboard/latency`](metrics/virtual-motherboard/latency.md)). It shows a VM waiting for reclaimed pages and excludes balloon. Row `VirtualMachine/Memory Wait`. It is unaware of memory tiering: on a tiered host it does not count NVMe fetches. Low on a host without tiering → stop. Low on a tiered host → read the VM's NVMe read bandwidth and NVMe wait ([`vsphere/object-types/cluster/cluster-performance`](../../object-types/cluster/cluster-performance.md), section NVMe wait formula) before stopping: NVMe wait above 0 → step 5. Low, but VM Memory Ballooned is above the first level of its row and the Guest OS pages: Latency excludes the balloon, so the VM can still hurt the guest → step 3. High → step 2.
2. Swap-in rate and decompression rate (VirtualMachine): the source of the wait ([`vsphere/technology/memory/metrics/virtual-motherboard/swap-in-rate`](metrics/virtual-motherboard/swap-in-rate.md)). → step 3.
3. Memory limit (VirtualMachine). Read the memory Limit of the VM. VM Memory Consumed is the memory the VM holds on the host; very high consumption can cause the latency of step 1. Consumed flat near a limit: the limit is the cause, also on a host with free memory ([`vsphere/technology/memory/concepts/memory-limit`](concepts/memory-limit.md), [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md)). After the limit is raised, swapped pages come back only when the guest touches them, so the wait ends slowly. No limit on the VM and Consumed still flat, or other VMs of the pool wait too: the limit of the pool or of a parent → [`vsphere/technology/memory/resource-pool-memory-slow`](resource-pool-memory-slow.md). → step 4.
4. Shares and reservation (VirtualMachine). Compared with the other VMs of the host; in a resource pool, whether the pool has enough for all its VMs. Shares act only when the host is short of memory. ESXi takes more from a VM that holds much idle memory, so a VM with low active memory loses its pages first. → step 5.
5. Host memory pressure (HostSystem). Swap out, compressed and ballooned memory on the other VMs of the host ([`vsphere/technology/memory/concepts/swap-and-compression`](concepts/swap-and-compression.md)). Swap out without swap in: past pressure, no wait yet. On a host with memory tiering, also the VM's NVMe read bandwidth: a fetch from NVMe is a wait that Latency may not count → [`vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host`](decision-tree/is-memory-tiering-slowing-host.md). Host State Soft or worse → [`vsphere/technology/memory/esxi-memory-slow`](esxi-memory-slow.md). Otherwise → step 6.
6. Balloon driver (VirtualMachine). VMware Tools installs it. Without it, or with Tools not running, ESXi cannot balloon the VM and goes to compression and swap sooner, which cost more ([`vsphere/technology/memory/concepts/ballooning`](concepts/ballooning.md), [`vsphere/object-types/vm/configuration/vmware-tools-and-paravirtual-devices`](../../object-types/vm/configuration/vmware-tools-and-paravirtual-devices.md)). A VM with no balloon and with swap, beside VMs that balloon: the missing driver is the cause. → step 7.
7. Storage of the swap file (Datastore). Every swap-in of step 2 is a read from the swap file, so a slow datastore makes it a long wait. The order of preference: local SSD, then remote SSD, then the fastest storage left; not a thin-provisioned LUN ([`vsphere/technology/memory/configuration/host-level-swapping`](configuration/host-level-swapping.md)). No swap-in in step 2 → not the cause. → step 8.
8. Remote memory across NUMA nodes (VirtualMachine). The VM reads memory of another NUMA node, which is slower than its own. VM Memory Latency does not show it. In esxtop, N%L is the share of local memory ([`vsphere/tools/esxtop/memory`](../../tools/esxtop/memory.md), section NUMA). A VM with more vCPU or memory than one node, or with CPU Hot Add on, which hides the NUMA layout from the guest on virtual hardware 19 and older, is at risk ([`vsphere/technology/cpu/concepts/numa`](../cpu/concepts/numa.md), [`vsphere/technology/cpu/concepts/virtual-numa`](../cpu/concepts/virtual-numa.md)). → step 9.
9. vCenter events (VirtualMachine). Search the events of the VM in the window for a change of its memory size, limit, shares or reservation, a move to another host, and a power-on or snapshot revert. The chance of a hit is low, because slowness does not typically cause an event. No event marks ballooning or swapping. → step 10.
10. VM log and ESXi log (VirtualMachine, HostSystem). Search the vmware.log of the VM for memory and VMware Tools lines, and the vmkernel.log of its host for `MemSchedAdmit`, a memory request that the host refused ([`vsphere/architecture/log-files`](../../architecture/log-files.md)). The chance of a hit is low, because slowness rarely leaves a log line. → step 11.
11. Broadcom KB articles (VirtualMachine). Search for "ballooning swapping free memory limit" and "memory admission check failed", with the ESXi build and the VMware Tools version. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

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

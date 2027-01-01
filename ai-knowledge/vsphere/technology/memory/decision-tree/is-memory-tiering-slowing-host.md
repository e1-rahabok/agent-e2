# Is memory tiering slowing this host?

## Question
- Is memory tiering slowing the VMs of this ESXi host, or about to?
- The answer is yes, at risk, or no, with the signal that decides it (active memory against DRAM, NVMe reads, NVMe read latency, reclamation) and the VMs it hits.
- An operational question, answered by a decision tree; not a health check. The mechanism and the thresholds: [`vsphere/technology/memory/concepts/memory-tiering`](../concepts/memory-tiering.md).

## Flow
```mermaid
flowchart TD
  S1[1. Tiering active: NVMe consumed above 0?] -->|no| E1[No: all pages in DRAM]
  S1 -->|yes| S2[2. Active memory vs DRAM]
  S2 --> S3[3. NVMe read bandwidth]
  S3 --> S4[4. NVMe read latency]
  S4 --> S5[5. NVMe wait of the VMs]
  S5 --> S6[6. Reclamation: balloon, compression, swap]
  S6 --> S7[7. Configuration: VM types, reservations, CPU headroom]
  S7 --> E7[Yes, at risk or no, with the signal and the VMs]
```

## Checks, in order
If a value is not given, name it, where a person reads it, and what it decides. Do not give a verdict that depends on it.
1. NVMe consumed (HostSystem): read `tier.consumed` per tier, or ask the VMware admin to run `memstats -r vmtier-stats` for the value per VM. 0 → no: tiering starts only when DRAM consumption passes about 80%, or the VMs are excluded from tiering. Above 0 → step 2.
2. Active memory as % of host DRAM (HostSystem): vCenter Active, or esxtop TCHD summed over the VMs. 50% or lower: green. 50-75%: at risk. Advise the VMware admin to test the workloads. Above 75%: significant loss expected. Keep this result to the end: it gives "at risk" also when the reads are low. → step 3.
3. NVMe read bandwidth (HostSystem): tier in rate, pages fetched back from NVMe when they become active. Leave out the time of a vMotion, which reads the pages from NVMe first. Above 200 MB/s → the latency of step 4 decides. A low host total can still hide one small VM that waits. → step 4.
4. NVMe read latency (HostSystem): `latency.read` of the NVMe tier, in ns, statistics level 3. Below 200 µs: good. 200-400 µs: potential issues. Above 400 µs: impact expected. High latency at almost no reads is a device waking from a power-saving state, and the VMs that read then waited. A past period needs VCF Operations or statistics level 3; otherwise read it while the problem lasts. → step 5.
5. NVMe wait of the VMs (VirtualMachine): calculate it for the VMs with the most reads ([`vsphere/object-types/cluster/cluster-performance`](../../../object-types/cluster/cluster-performance.md), section NVMe wait formula). Compare VM Memory Latency plus NVMe wait with the row `VirtualMachine/Memory Wait`. At the same read bandwidth, a VM with few vCPUs loses more than one with many. → step 6.
6. Reclamation (HostSystem, VirtualMachine): ballooned, compressed, swapped. On a tiered host, reclamation means one of: a VM excluded from tiering without a full memory reservation, a memory limit, or demand beyond DRAM + NVMe. Allocation must stay within DRAM + NVMe; an overcommit ratio above 1:1 against DRAM is what tiering is for. For a limit or one VM, open [`vsphere/technology/memory/vm-memory-slow`](../vm-memory-slow.md); for demand beyond both tiers, [`vsphere/technology/memory/esxi-memory-slow`](../esxi-memory-slow.md). Do not open the flow that opened this tree. → step 7.
7. Configuration (VirtualMachine, HostSystem, ClusterComputeResource):
   - VMs that should not be tiered: above 32 vCPUs and 512 GB (performance study), above 64 vCPUs and 512 GB (documentation); latency-sensitive VMs. If such a VM is tiered, advise the VMware admin to set `sched.mem.enableTiering` to FALSE with the VM powered off, and also to give it a full memory reservation. Both are needed (vSphere 9.1 documentation, pp. 1867, 1873). The cost is a power cycle and less DRAM for the other VMs.
   - Each full reservation shrinks the DRAM left for tiered VMs: the effective DRAM:NVMe ratio falls below 1:1.
   - CPU headroom: tiering costs CPU; a non-tiered host in the cluster above 75% CPU lowers its efficiency.
   - NVMe device: ask the VMware admin to run `esxcli nvme device log smart get` for the health and the wear. The device must be of the mixed-use class with at least 3 DWPD.
   - HA: before vSphere 9.1.1, admission control does not reserve DRAM separately; restarts need DRAM ([`vsphere/object-types/cluster/concepts/admission-control-and-cluster-state`](../../../object-types/cluster/concepts/admission-control-and-cluster-state.md)).

## Verdicts
- No: NVMe consumed is 0, or NVMe wait is green and active memory is at most 50% of DRAM.
- At risk: NVMe wait is green and active memory is above 50%.
- At risk now: active memory above 50% with rising NVMe reads → advise the VMware admin to move VMs to hosts with more DRAM, or to lower the DRAM:NVMe ratio.
- Yes: NVMe wait is not green. Read latency above 400 µs points to the device: read its class, its wear (step 7) and its write load (garbage collection). Below that, the number of reads is the reason.
- One VM with high NVMe wait → yes for that VM. Advise the VMware admin to turn tiering off for it (`sched.mem.enableTiering` FALSE, powered off) with a full reservation, or to move it to a host with spare DRAM.
- Balloon, compression or swap on a tiered host → the configuration is the reason, not the tiering. Advise the VMware admin to correct what step 6 found: the reservation, the limit or the allocation.

## Misconceptions
- "NVMe consumed is high, so the VMs are slow" → NVMe holds cold pages: saturation, not contention. Read active memory and NVMe reads.
- "Latency is below 200 µs, so tiering costs nothing" → each fetch still costs about 1,000x a DRAM access; many fetches slow the VM.

## Metadata
```yaml
id: vsphere/technology/memory/decision-tree/is-memory-tiering-slowing-host
retriever_guide: decision-tree
scope: vsphere
technology:
- memory
pillar:
- performance
- capacity
product:
- vsphere
- vcf-operations
object:
- HostSystem
- VirtualMachine
- ClusterComputeResource
internal_derive:
- vsphere/technology/memory/concepts/memory-tiering
- vsphere/object-types/cluster/cluster-performance
- vsphere/technology/memory/esxi-memory-slow
- vsphere/technology/memory/vm-memory-slow
- vsphere/object-types/cluster/concepts/admission-control-and-cluster-state
related:
- vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/models/cluster-consumption
source:
  document: Memory Tiering Performance, VMware Cloud Foundation 9.0 (performance study, July 2025); VMware vSphere 9.1 documentation (PDF built 2026-11-02)
  path: 'performance study > Using and monitoring Memory Tiering (pp. 34-39); vSphere Resource Management > Memory Tiering over NVMe (pp. 1844-1873); vSphere Availability > Memory Tiering and HA Admission Control'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'', step 4: whether VCF Operations exposes the NVMe tier read latency and read bandwidth per host and per VM, and their metric keys (candidate key: mem:NVMe|latency.read_latest).'
status: draft
```

# esxtop memory counters

## Summary lines (host)
![esxtop memory summary](images/esxtop-memory-summary-panel.png)

| Line | Meaning |
|---|---|
| MEM overcommit avg | 1, 5, 15-minute exponentially weighted averages. Ratio of total requested memory to managed memory, minus 1. Requested = VM configured memory (or limit) + user world memory + reserved overhead. Above 0 (ratio above 1): requested exceeds physical; fine with ballooning and sharing. For capacity, read configured VM memory alone. |
| PMEM | Physical memory. Total (from BIOS) = vmk + other + free. vmk: kernel code, data, heap, management. Other: VMs and non-VM user worlds. |
| VMKMEM | Managed (slightly below total; allocatable to VMs, user worlds, kernel), minfree (kept free for critical use; inside Free), reserved (group reservations + overhead reservations + minfree), unreserved (available for reservation), state (keep High). 5 states: high (no pressure), clear, soft, hard, low (under pressure). See [`vsphere/technology/memory/concepts/host-memory-states`](../../technology/memory/concepts/host-memory-states.md). |
| NUMA | Per node: total and free. Sum is slightly below total. Cluster-on-Die doubles the nodes. |
| PSHARE | shared (VM memory shared), common (machine memory common across worlds), saving (machine memory saved). shared = common + saving. |
| SWAP | Sum of VM swapped. rclmtgt: target MB to swap. |
| ZIP | Sum of VM zipped. |
| MEMCTL | Sum of VM ballooned. |

## Balloon
| Counter | Meaning |
|---|---|
| MCTL? | Y: a VM (kernel processes are not ballooned). |
| MCTLSZ (MB) | Current balloon size: memory the balloon holds now. Above 0 says the host reclaimed it at some point, not that it is reclaiming now; MCTLTGT and the host memory state show that. |
| MCTLTGT (MB) | Balloon target. Not 0: the VM can be ballooned. |
| MCTLMAX (MB) | Maximum reclaimable by ballooning. Depends on the Guest OS. |

- First warning level. Not contention. Starts only at about 99% host use, which is high when HA is enabled.

## Compression and swap
| Counter | Meaning |
|---|---|
| CACHESZ, CACHEUSD (MB) | Compression cache size and used. |
| ZIP/s (MB/s) | Compression rate. A capacity problem: the host is short of RAM. Unused pages zipped cause no contention. Keep at 0. |
| UNZIP/s (MB/s) | Decompression rate. A performance problem: the VM is waiting; VM memory contention is above 0. |
| SWCUR (MB) | Current swapped; usually inactive pages. |
| SWTGT (MB) | Expected swap size (estimate). |
| SWR/s, SWW/s (MB) | Swap read (back to memory) and swap write (to disk). |
| LLSWR/s, LLSWW/s (MB) | Same for host cache (LL = low latency). Attributed to the VMM group only, not shown per VM. LLSWW/s includes writes from DIMM and from disk. |

## NUMA
| Counter | Meaning |
|---|---|
| NHN | NUMA home node(s) of the vCPUs. One number (0, or 1) is one home node: the VM is one NUMA client, not split. A list of nodes (such as 0,1) means the vCPUs are split across nodes: a wide VM. With CPU Hot Add, NUMA is off: multiple home nodes, memory interleaved. The exception is `numa.allowHotadd` set to TRUE on virtual hardware 20 or later, which keeps the virtual NUMA layout. |
| NMIG | NUMA migrations of the VM: moves to another home node. Costly: pages are copied, and local memory can restart near 0%. Sources differ on the count: since power-on, or between two samples. Read several samples. A number that rises, or that is above 0 at each sample, shows moves now. The same number at each sample needs `sched-stats -t numa-migration` to decide ([`vsphere/technology/cpu/concepts/numa`](../../technology/cpu/concepts/numa.md), section Migration counters). |
| NRMEM (MB) | Remote memory. Ideally 0 or tiny. A VM whose memory is larger than one node's RAM always has remote memory, even with one home node. |
| NLMEM (MB) | Local memory: on the home nodes of the VM. |
| N%L | Local memory %: NLMEM / (NLMEM + NRMEM). It says where the memory is, not how often it is read. A wide VM counts all its home nodes as local. Below 100% is not ideal. Read two samples: the same NRMEM and N%L at both is steady placement (memory larger than the node), not a migration in progress; a migration shows N%L climbing. |
| GST_NDx (MB) | Guest memory on node x. |
| OVD_NDx (MB) | VMM overhead memory on node x. |

## Consumption
| Counter | Meaning |
|---|---|
| MEMSZ (MB) | Memory allocated to the VM. MEMSZ = GRANT + MCTLSZ + SWCUR + never touched. Where compressed pages go is unclear. |
| GRANT (MB) | Granted. Not Consumed. Consumed = GRANT - SHRDSVD. |
| CNSM | Consumed: memory the VM uses now, minus sharing savings and minus compression savings. |
| SZTGT (MB) | Machine memory the kernel aims to allocate. |
| TCHD (MB) | Touched: working set estimate. |
| TCHD_W | Touched by writes. Far below TCHD: mostly reads. |
| OVHD, OVHDMAX, OVHDUW (MB) | Current, maximum and user-world overhead. Negligible on modern hosts. |
| ZERO, SHRD, SHRDSVD, COWH (MB) | Zero pages, shared, saved by sharing (not in vSphere Client), copy-on-write hint. |
| %ACTV, %ACTVS, %ACTVF, %ACTVN | Active; slow average (longer, more accurate); fast average; predicted next fast value (internal). |
| MCMTTGT, CMTTGT, CMTCHRG, CMTPPS | Commit counters. Internal; not in vSphere Client or VCF Operations. |

## Allocation
| Counter | Meaning |
|---|---|
| AMIN | Reservation. 0 for most VMs. Leave kernel modules as they are. |
| AMAX | Limit. -1 = unlimited. |
| AMLMT | Limit; expect -1. Difference from AMAX unclear. |
| ASHRS | Shares. |
| AUNITS | Units. |

## Checkpoint
| Counter | Meaning |
|---|---|
| CPTRD (MB) | Data read from the checkpoint file (snapshot, suspend). Large values can slow the VM. |
| CPTTGT (MB) | Checkpoint target size. |

## Misconceptions
- "ZIP/s means VMs wait" → UNZIP/s does.
- "NMIG above 0 means the VM is moving now" → one reading does not say so. Compare several samples.

## Metadata
```yaml
id: vsphere/tools/esxtop/memory
retriever_guide: metric-meaning
scope: vsphere
technology:
- memory
pillar:
- performance
- capacity
product:
- vsphere
object:
- HostSystem
- VirtualMachine
metric_class: contention
internal_derive:
- vsphere/technology/memory/concepts/memory-layers
- vsphere/technology/memory/concepts/swap-and-compression
same_name: []
same_meaning: []
related:
- vsphere/tools/esxtop/overview
- vsphere/technology/memory/concepts/host-memory-states
- vsphere/technology/cpu/concepts/numa
images:
  - path: images/esxtop-memory-summary-panel.png
    product: [vsphere]
    object: [HostSystem]
    topic: 'esxtop memory'
    image_type: screenshot
source:
  document: Knowledge base; VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: Provider Objects > esxtop > Memory; vSphere Monitoring and Performance > esxtop Memory Panel (pp. 2155-2157); project/sources/NUMA-observability.md > 4. Observability Counters
corrections:
- 'Section ''Summary lines (host)'': the vSphere 9.1 documentation, esxtop Memory Panel (p. 2156), lists four memory states (high, soft, hard, low). ESXi has a fifth, clear, between high and soft: vsphere/technology/memory/concepts/host-memory-states.'
review_notes:
- 'To check: Section ''NUMA'': NMIG, cumulative since power-on or between two samples. The batch column is named Numa Rebalance Count Delta (https://www.virten.net/vmware/esxtop), which points to between two samples; no vendor document read says it. A live reading of two samples on a 9.1 host.'
- 'To check: Section ''NUMA'': how esxtop prints more than one home node in NHN; the vSphere 9.1 documentation (p. 2157) says only that a dash shows when the VM has no home node; a live esxtop reading of a wide VM.'
status: draft
```

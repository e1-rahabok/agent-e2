# NUMA on ESXi

## Activation
- ESX NUMA scheduling and memory placement are active by default only on systems with:
  - at least 4 total CPU cores,
  - at least 2 CPU cores per NUMA node.
- BIOS node interleaving:
  - interleaving deactivated: ESX detects the system as NUMA and applies NUMA optimizations,
  - interleaving activated: ESX does not detect the system as NUMA.
- Recommendation: in most cases, deactivate node interleaving. This leaves NUMA active. Performance Best Practices for vSphere 9.1 gives this as the best-performance setting (p. 21).

## VM categories
| Category | vCPU placement | Memory placement | Memory access |
|---|---|---|---|
| VM with vCPUs ≤ threads per physical NUMA node | All vCPUs in one NUMA node | Preferentially local to that node | Local, while the node has the memory. Lowest memory access latency. |
| "Wide" VM: vCPUs > threads per physical NUMA node | Two or more NUMA nodes | Preferentially local to those nodes | Some vCPUs may access remote memory. Higher average memory access latency. |

- vCPUs fit one node, memory does not: the VM stays one NUMA client with one home node, and new memory comes from that node until the node's memory is used; the rest lands on another node. That remote memory is steady: no rebalancing makes it local, because the home node cannot hold it. Typical cause: memory raised past one node's capacity. Fix by sizing the memory to fit one node, from what the guest needs, or by splitting the VM into NUMA clients that each fit a node ([`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md); for a VM with 8 or fewer vCPUs, [`vsphere/technology/cpu/concepts/virtual-numa`](virtual-numa.md), section VMs with 8 or fewer vCPUs).
- A VM with no more vCPUs than threads per NUMA node can have a slight performance advantage.
- Unit: threads, because a vCPU runs on one hardware thread and cannot run on two threads of a core. The core stays the unit of speed: two busy threads of one core each get 62.5% of it ([`vsphere/technology/cpu/concepts/hyper-threading`](hyper-threading.md)). It is the unit of every CPU check here (VM size, VM CPU slow step 3.3, VM slow step 5.3), so one VM gets one verdict. Broadcom's Performance Best Practices for vSphere 9.1 (pp. 29-30) counts cores per node and counts logical processors only when `numa.vcpu.preferHT` is set ([`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md)). Without that option a VM above the cores and within the threads of a node still lands on full cores with remote memory, or is split, because `numa.vcpu.maxPerMachineNode` defaults to the cores per node: read it as at risk, and check NHN, N%L and NRMEM. More than one home node in NHN proves the split.
- Wide VM latency increase can be reduced with vNUMA. See [`vsphere/technology/cpu/concepts/virtual-numa`](virtual-numa.md).

## L3 domain
- An L3 domain is an AMD EPYC CCD (or CCX) or an Intel Xeon compute tile.
- A VM with its vCPUs within one L3 domain and its memory within one node has no NUMA effect. A VM larger than one domain spans domains.
- Free threads can sit on different compute tiles.
- Many large VMs relative to an AMD EPYC CCD or an Intel Xeon compute tile add to the imbalance of a somewhat busy host.

## Scheduler mechanics
- Each VM gets a home node at power-on, chosen to balance CPU and memory load across nodes. Its vCPUs run only on that node; new memory comes from that node.
- Wide VMs are split into NUMA clients, each managed as a normal single-node client. ESXi measures inter-node latency at boot and places a wide VM's clients on nodes close to each other.
- Every 2 seconds (default) the rebalancer checks node loads. It can move a VM to a less loaded node, preferring a VM that already has memory there, or swap VMs between nodes to improve locality.
- After a move, ESXi migrates the VM's memory to the new home node page by page (4 KB), at a controlled rate. Memory is not moved if the VM stays only briefly.
- Until migration completes, the VM runs with remote memory: esxtop N%L (current percentage of the VM's memory that is local) below 100%, NRMEM (current remote memory) above 0, NHN the current home node (vSphere 9.1 documentation, esxtop memory panel, p. 2157). NMIG is the number of moves between two samples. See [`vsphere/tools/esxtop/memory`](../../../tools/esxtop/memory.md).
- N%L measures where the memory is, not how often the vCPUs use it. 90% local can still hurt when the busy pages are in the other 10%. For a wide VM, memory on any of its home nodes counts as local, so N%L at 100% does not prove that each vCPU reads its own node.
- A wide VM with no vNUMA layout: ESXi interleaves its memory over all its home nodes (`numa.mem.interleave`, default True), so each vCPU reads other nodes all the time.
- After a large workload change (many VMs started) placement settles within seconds to minutes.
- Page sharing is per node: each node keeps its own copy of a shared page, so shared pages never force remote access.
- A VM with manual CPU affinity or memory affinity is no longer managed by the NUMA scheduler: no rebalancing, no memory migration. NUMA node affinity (numa.nodeAffinity) keeps NUMA management but limits the nodes.
- Memory affinity without CPU affinity breaks automatic rebalancing.
- Action affinity: the scheduler places NUMA clients that communicate often on one node. That usually helps, but can overload some nodes while others idle, so VMs on the busy nodes show higher Ready and some VMs move back and forth. Setting the host advanced option /Numa/LocalityWeightActionAffinity to 0 turns it off; vMotion or power-cycle the VMs so placement is redone (Broadcom KB 314059, ESXi 7.x and 8.x). From vSphere 9.1 it is off by default (Broadcom KB 439993).
- Preallocated memory can stay remote with no move. ESXi can pin the memory of a VM at power-on before it chooses the home node. N%L is then 0% or very low from the power-on, and the migration counters stay at or near 0. It affects a VM with PCI passthrough (DirectPath I/O, SR-IOV), vGPU, Fault Tolerance or Latency Sensitivity High (Broadcom KB 326198). `numa.nodeAffinity` is the workaround. It needs a power-off.
- Action affinity can also cause a move every few seconds: ESXi 8.0.3 keeps pulling the vCPUs of a VM towards the worlds that poll a physical NIC (Broadcom KB 439993). The sign is localityMig that rises in step, with low CPU use in the guest.

## Migration counters
- NUMA migration has three meanings. Name the one you mean:
  - home node move: ESXi gives the VM another node on the same host, then copies its memory there. The layout that the guest sees does not change;
  - vNUMA rebuild: a power cycle can give the guest another NUMA layout. See [`vsphere/technology/cpu/concepts/virtual-numa`](virtual-numa.md);
  - vMotion: the VM and all its memory go to another host, where ESXi picks new home nodes. The layout that the guest sees does not change.
- Read the counters on the ESXi host, in its shell. VCF Operations and the vSphere Client do not show them.
- `sched-stats -t numa-clients`, one line for each NUMA client: homeNode, affinity, localMem, remoteMem, currLocal% (local memory now) and cummLocal% (local memory since power-on). Two lines for one VM mean that ESXi split the VM.
- `sched-stats -t numa-migration`, one line for each NUMA client. Take two readings and compare them:

| Counter | Reason for the move |
|---|---|
| balanceMig, loadMig | the CPU load of the nodes |
| localityMig | the memory of the VM, or a world that it talks to |
| pageMigRate | no move: the copy of memory pages to the home node |

- balanceMig and localityMig that rise at about the same pace: the load pushes the VM away and its memory pulls the VM back. The VM moves to and fro, and its memory is never all local.
- `sched-stats -t numa-pnode` shows the load and the free memory of each node. `sched-stats -t numa-global` shows the totals of the host.
- MIG/s in the esxtop CPU panel is another counter: it also counts moves between cores of one node. See [`vsphere/tools/esxtop/cpu`](../../../tools/esxtop/cpu.md).
- A busy node shows as CPU Ready with steady N%L. Remote memory shows as low N%L with no Ready. Both can be true at the same time.

## Virtual topology (ESXi 8.0 and later)
- ESXi 8.0 enhanced virtual topology:
  - selects optimal coresPerSocket values for VMs,
  - selects optimal virtual L3 sizes,
  - can expose NUMA for virtual devices, and a vNUMA topology, on a VM with CPU hot plug enabled.
- The enhanced virtual topology needs virtual hardware version 20 or later. On older virtual hardware, CPU Hot Add still gives the guest one NUMA node.
- Even on virtual hardware 20 and later, a VM with CPU hot plug gets one NUMA node by default; a vNUMA layout with hot plug needs a manual NUMA configuration ([`vsphere/technology/cpu/concepts/virtual-numa`](virtual-numa.md), section CPU Hot Add).

## Hardware locality (ESXi 9.1)
- NICs, NVMe drives and GPUs are usually associated with a specific NUMA node.
- To reduce data traffic across NUMA boundaries:
  - distribute devices across NUMA nodes,
  - place workloads on the NUMA node local to the devices they use.
- Find device locality:
  - Linux: `lspci -v`, look for the NUMA node output,
  - Windows Server, PowerShell: `Get-NetAdapterRss -Name <AdapterName>`, shows the closest NUMA node,
  - ESXi: `esxcli hardware pci list`, field NUMA Node of the device.

## Settings
- NUMA controls, sizing, snoop modes and processor-specific settings: see [`vsphere/technology/cpu/configuration/numa-settings`](../configuration/numa-settings.md).
- A wide VM waits for its siblings on a calm host too. The thread is the unit of a vCPU and of the limits of the size check.

## Misconceptions
- "A VM with more vCPUs than threads per node is as fast as one that fits" → wide VMs can access remote memory and have higher average memory latency.
- "Remote memory means the VM is wide, or ESXi keeps moving it between nodes" → a VM with one home node whose memory exceeds the node has steady remote memory. Steady NRMEM over samples is placement, not migration.
- "Pin the VM to its node with CPU and memory affinity to make memory local" → affinity takes the VM out of NUMA management (no rebalancing, no memory migration) and cannot make memory larger than the node local.
- "N%L is 100%, so NUMA is fine" → for a wide VM, N%L counts all its home nodes as local. Read the layout that the guest sees too.
- "CPU Ready is green, so NUMA is not the cause" → remote memory slows the vCPU while it runs. Ready, Co-stop and Memory Latency do not count it.
- "Within one NUMA node, so size is cleared" → a large VM within one node still sees Ready and Co-stop; spanning nodes makes it worse.

## Metadata
```yaml
id: vsphere/technology/cpu/concepts/numa
retriever_guide: how-it-works
scope: vsphere
technology:
- cpu
- memory
pillar:
- performance
product:
- vsphere
object:
- HostSystem
- VirtualMachine
- ClusterComputeResource
internal_derive: []
related:
- vsphere/technology/cpu/concepts/virtual-numa
- vsphere/technology/cpu/concepts/hyper-threading
- vsphere/technology/cpu/concepts/idle-and-unused-vcpus
- vsphere/technology/cpu/concepts/cpu-topology
source:
  document: Performance Best Practices for VMware vSphere 9.1 (revision 20260624); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number); Broadcom KB 314059; Broadcom KB 326198; Broadcom KB 439993; VMware vSphere Blog, balance and locality migration (https://blogs.vmware.com/vsphere/?p=3261)
  path: 'ESX CPU Considerations > Non-Uniform Memory Access (NUMA) (pp. 29-30); Hardware BIOS Settings > General BIOS Settings (p. 21). vSphere 9.1, vSphere Resource Management > Using NUMA Systems with ESX: How ESX NUMA Scheduling Works, Home Nodes and Initial Placement, Dynamic Load Balancing and Page Migration, Transparent Page Sharing Optimized for NUMA, Specifying NUMA Controls (pp. 1936-1942); Virtual Topology in ESX (pp. 1939-1940), hardware version 20 or later; by default a VM with CPU hotplug enforces a single NUMA node; vSphere Monitoring and Performance > resxtop and esxtop > Memory Panel, NHN, NRMEM, N%L (p. 2157). KB 314059 (NUMA nodes are heavily load imbalanced causing high contention for some virtual machines). Advanced Virtual NUMA Attributes (pp. 1945-1946): numa.vcpu.maxPerMachineNode, numa.mem.interleave. project/sources/NUMA-observability.md > 3. Migration Mechanics; project/sources/NUMA-observability.md > 4. Observability Counters'
corrections: []
review_notes:
- 'To check: Section ''Scheduler mechanics'': action affinity off by default from vSphere 9.1. Only the Japanese translation says it (https://knowledge.broadcom.com/external/article/456518, a translation of Broadcom KB 439993, https://knowledge.broadcom.com/external/article/439993), read as a search summary.'
- 'To check: Section ''Migration counters'': the reason behind each counter of sched-stats -t numa-migration. Broadcom KB 326198 (https://knowledge.broadcom.com/external/article/326198) shows the command and does not define the columns. The VMware vSphere Blog (https://blogs.vmware.com/vsphere/?p=3261) describes balance migration and locality migration, and KB 439993 reads localityMig; all three read only as search summaries. No document found defines loadMig or pageMigRate: their reasons here follow from their names. A live reading on a 9.1 host.'
- 'To check: Section ''Scheduler mechanics'', preallocated memory: which ESXi release fixes it. ESXi 6.5 Update 3 is named, but the page of Broadcom KB 326198 did not load and its search summary shows no fixed release. A power-on test of a passthrough VM on a 9.1 host.'
- 'To check: Section ''VM categories'': a VM whose vCPUs fit one node but whose memory exceeds it stays one NUMA client with steady remote memory; vSphere 9.1 Home Nodes and Initial Placement (p. 1938) says only that new memory comes from the home node. Needs a lab test on a 9.1 host (esxtop N%L, NRMEM).'
status: draft
```

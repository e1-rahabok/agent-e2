# Virtual NUMA (vNUMA)

## Definition
- vNUMA exposes the NUMA topology of the host to the guest OS.
- A NUMA-aware guest OS and applications can use the hardware NUMA architecture more efficiently.
- Benefit: can be significant for wide VMs. See [`vsphere/technology/cpu/concepts/numa`](numa.md).
- Size of the benefit depends on how far the guest OS and applications are NUMA-optimized.

## Requirements and defaults
- Requires virtual hardware version 8 or later.
- Default: vNUMA is active only for VMs with more than 8 vCPUs, because `numa.vcpu.min` is 9 when nobody sets it.
- vSphere 9.1, virtual hardware version 20 and later: set a manual layout in Edit Settings > VM Options > CPU Topology, field NUMA Nodes (the vNUMA Topology menu). The VM must be powered off.
- The Advanced Parameters tab accepts any attribute and does not validate it, so an accepted `numa.*` key is not proof that ESXi honors it. Use only the documented keys.

## Virtual NUMA controls
| Option | Default | Effect |
|---|---|---|
| `numa.vcpu.min` | 9 | The fewest vCPUs that get a vNUMA layout. A smaller VM is always UMA: one node. |
| `numa.vcpu.maxPerVirtualNode` | 8 | Number of virtual nodes = vCPU count divided by this value. |
| `numa.vcpu.coresPerNode` | 0 (ESXi chooses) | Size of a virtual node, written by the CPU Topology screen. Virtual hardware 20 only. |
| `numa.vcpu.followcorespersocket` | 0 | 1 ties the virtual node size to cores per socket again. |
| `numa.allowHotadd` | FALSE | TRUE allows a vNUMA layout with CPU Hot Add. |

- These options and defaults are in the vSphere 9.1 documentation, Virtual NUMA Controls (pp. 1940-1941).
- `numa.vcpu.coresPerNode` and `numa.vcpu.maxPerVirtualNode` with values that conflict: the VM does not power on.
- Do not compute the layout of an untouched VM from the default 8 of `numa.vcpu.maxPerVirtualNode`, because ESXi follows the host: a VM with 16 vCPUs gets one virtual node on a host with 16 cores per node (Performance Best Practices for vSphere 9.1, p. 57).
- `numa.autosize.vcpu.maxPerVirtualNode` and `numa.autosize.cookie` are other keys: ESXi writes them into the VM. The vSphere 9.1 documentation does not list them, so do not set them by hand. To set the vCPUs of a virtual node, the documented key is `numa.vcpu.maxPerVirtualNode`.

## VMs with 8 or fewer vCPUs
- A VM with 8 or fewer vCPUs sees one NUMA node by default, whatever the host has.
- One home node and all memory local: the missing vNUMA layout costs nothing, because every vCPU and every memory page is on the same physical node. No document states it in these words; it follows from how a layout is used.
- More than one home node: the VM is wide on a host with small NUMA nodes, and the guest does not see the split. Size the VM within one node. If it cannot be smaller, set `numa.vcpu.min` to the vCPU count of the VM: ESXi then builds and manages the layout (Performance Best Practices for vSphere 9.1, p. 58).
- Memory larger than one node: part of the memory is remote, and vNUMA does not react, because the layout does not consider the memory of the VM. Size the memory within one node first.
- Memory larger than one node that the guest really needs: Broadcom names the virtual NUMA controls for VMs with disproportionately large memory (vSphere 9.1 documentation, p. 1940). Example for 8 vCPUs: `numa.vcpu.min` = 8 and `numa.vcpu.maxPerVirtualNode` = 4 give two virtual nodes. Each virtual node is a NUMA client by default (p. 1945), so ESXi can place each half with its own memory. The effect on remote memory is an inference and no document gives the gain: test it on a copy of the VM and read NHN and N%L.

## Topology initialization
- The vNUMA topology is built at the first power-on from the NUMA topology of the host the VM starts on, and from the VM's vCPU count. The memory of the VM plays no part (vSphere 9.1 documentation, p. 1939): a VM with few vCPUs and more memory than one node gets one virtual node, and a part of its memory is remote.
- A change of the vCPU count rebuilds the topology.
- Power cycle with the same vCPU count: not settled. Two vSphere 9.1 documents say that the topology stays once it is initialized (Resource Management, p. 1939; Performance Best Practices, p. 57). `numa.autosize.once` = FALSE rebuilds it at every power-on, and TRUE keeps it. The documentation gives both values as the default of this option (pp. 1940, 1945). So do not state a default, and do not promise that a power cycle fixes the layout: count the NUMA nodes in the guest after the power-on.
- A restart of the guest OS does not rebuild the topology, because the VM stays powered on.
- vMotion does not rebuild the topology: the guest cannot take a NUMA change while it runs. A VM first powered on a host with large NUMA nodes keeps that layout after a move to a host with smaller nodes: ESXi spreads it over two physical nodes while the guest keeps placing threads and memory for one.
- To fit the layout to another host: power the VM off and on there and count the NUMA nodes in the guest. If the old layout is still there, set the NUMA Nodes by hand in CPU Topology.
- `VPXD_PersistVnuma` = True, a vCenter cluster advanced setting (Cluster > Configure > Advanced Settings), is reported to keep the topology across power cycles. No Broadcom document found names it.
- If a vNUMA VM moves to a host with a different NUMA topology, its vNUMA topology may no longer suit the host.
- The result can be reduced performance.
- Best results: clusters made entirely of hosts with matching NUMA architecture.

## corespersocket
- From vSphere 6.5, changing corespersocket no longer changes the vNUMA topology.
- corespersocket only changes how vCPUs are presented to the guest OS. This can matter for software licensing.
- vNUMA determines its topology from the underlying ESX host.
- Example in Performance Best Practices for vSphere 9.1 (p. 57):
  - host: dual socket, 16 cores per socket,
  - VM: four sockets, four cores per socket (16 vCPUs), corespersocket = 4.
  - Before vSphere 6.5: vNUMA created four NUMA nodes.
  - From vSphere 6.5: vNUMA creates one 16-vCPU node, because the VM fits in one physical NUMA node. The guest still sees four sockets with four cores each.
- Revert to the older behaviour: `numa.vcpu.followcorespersocket` = 1.
- ESXi 8.0 and later, virtual hardware version 20 and later: ESXi chooses the cores per socket at power-on and shows the value as 0. It stores its choice in `cpuid.coresPerSocket.cookie`, so that the VM keeps it through a vMotion. Do not change or remove that entry.
- Some corespersocket values still give sub-optimal guest topologies, and can reduce performance.

## Sizing
- Size wide VMs to fit within one physical NUMA node where possible. A VM that fits one node is presented to the guest as one node, a uniform (UMA) machine, even when it spans two L3 domains: for example 64 vCPUs in a 128-core node ([`sp5-framework/capacity/vm-size`](../../../../sp5-framework/capacity/vm-size.md), Example: AMD EPYC 9996 in NPS2).
- Memory must split evenly across the VM's virtual nodes, so configure it as a multiple of the number of virtual nodes. A VM spread over every node of an NPS4 host (4 nodes per socket) takes memory divisible by 4; over SNC3, by 3; over NPS2, by 2. An uneven split gives the guest unequal nodes and uneven memory latency.
- Memory per node: keep the VM's memory within the memory of the nodes it uses. A VM in one NPS2 node of an AMD EPYC 9996 has at most half of the socket's memory as local memory; above that ESXi fetches the rest from the other IOD's node.
- Example in Performance Best Practices for vSphere 9.1 (p. 57): a host with six cores per NUMA node suits VMs of no more than six vCPUs.
- If a VM must be larger than one node, size it to split evenly across as few physical NUMA nodes as possible.
- A VM vCPU count above the physical core count uses hyper-threads. This can create contention. See [`vsphere/technology/cpu/concepts/hyper-threading`](hyper-threading.md).

## CPU Hot Add
- Enabling CPU Hot Add (`vcpu.hotadd = TRUE`) deactivates vNUMA at power-on, whether or not a vCPU is ever added (vmware.log: "forcing UMA"). The guest sees one vNUMA node; hot-added vCPUs join it.
- A VM with 8 or fewer vCPUs has no vNUMA layout to lose, so turning CPU Hot Add off gives it none.
- Virtual hardware version 20 and later: `numa.allowHotadd = TRUE` allows vNUMA with CPU Hot Add; then set the NUMA Nodes by hand in CPU Topology (vSphere 9.1 documentation, p. 1940). Hot-added vCPUs can go to new virtual nodes. No document found gives a minimum vCPU count for it. Validated on Windows Server 2012 R2 to 2022; some Linux kernels panic when a CPU-only node is hot added (Broadcom KB 313375).
- See [`vsphere/technology/cpu/concepts/idle-and-unused-vcpus`](idle-and-unused-vcpus.md).
- A setting that allows adding a vCPU to a running VM turns off the virtual NUMA layout, so a large VM loses memory locality.

## Misconceptions
- "vMotion rebuilds the vNUMA layout for the new host" → it does not. The layout stays through the move.
- "A power cycle always gives the VM the layout of its new host" → the vSphere 9.1 documents say that the layout stays until the vCPU count changes, and disagree on the default of `numa.autosize.once`. Count the NUMA nodes in the guest after the power-on.
- "The VM has 8 vCPUs and no vNUMA, so NUMA makes it slow" → with one home node and N%L at 100%, all its memory is local and a layout adds nothing.
- "Turn CPU Hot Add off to give a small VM its vNUMA layout" → with 8 or fewer vCPUs there is no layout by default, with CPU Hot Add on or off.
- "corespersocket sets the NUMA layout" → from vSphere 6.5 it does not. It sets the guest socket presentation.
- "vNUMA is on for every VM" → by default it is on only for VMs with more than 8 vCPUs.

## Metadata
```yaml
id: vsphere/technology/cpu/concepts/virtual-numa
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
- VirtualMachine
internal_derive: []
related:
- vsphere/technology/cpu/concepts/numa
- vsphere/technology/cpu/concepts/idle-and-unused-vcpus
source:
  document: Knowledge base; Performance Best Practices for VMware vSphere 9.1 (revision 20260624); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number); vSphere 9.1 Resource Management, Virtual NUMA Controls and Using Virtual NUMA (Broadcom TechDocs, last updated 2026-11-09)
  path: Guest Operating System CPU Considerations > Virtual NUMA (vNUMA) (pp. 57-58); vSphere 9.1, vSphere Resource Management > Using NUMA Systems with ESX > Using Virtual NUMA (p. 1939), Virtual Topology in ESX (pp. 1939-1940), Virtual NUMA Controls (pp. 1940-1941), Advanced Virtual NUMA Attributes (pp. 1945-1946); vSphere Virtual Machine Administration > Configure the CPU Topology of a Virtual Machine (pp. 1027-1028). project/sources/NUMA-observability.md > 2. Virtual NUMA Configuration
corrections: []
review_notes:
- 'To check: Section ''Topology initialization'': whether a power cycle with the same vCPU count rebuilds the topology, and the default of numa.autosize.once. In the vSphere 9.1 documentation the Default column says FALSE on p. 1940, the description there and the table on p. 1945 say TRUE. Lab checks in Q-E2-216 (project/author-questions.md).'
- 'To check: Section ''Topology initialization'': the vCenter cluster advanced setting VPXD_PersistVnuma; not in the vSphere 9.1 documentation PDF; vSphere 9.1 Resource Management, Using Virtual NUMA (https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-1/vsphere-resource-management/using-numa-systems-with-esxi/using-virtual-numa.html).'
- 'To check: Section ''VMs with 8 or fewer vCPUs'': two virtual nodes for a VM whose memory is larger than one node lower its remote memory. Inferred from the vSphere 9.1 documentation (pp. 1940, 1945). Needs a lab test on a 9.1 host (esxtop NHN, N%L, NRMEM).'
- 'To check: Section ''CPU Hot Add'': whether numa.allowHotadd alone gives a layout or the NUMA Nodes must also be set by hand. Page 1028 of the vSphere 9.1 documentation names only the option, p. 1940 adds the manual configuration; Broadcom KB 313375 (https://knowledge.broadcom.com/external/article/313375) and KB 438023 (https://knowledge.broadcom.com/external/article/438023) were read only as search summaries. Lab check (a) in Q-E2-216.'
status: draft
```

# VM Network slow

## Symptom
- A VM loses packets, gets less bandwidth than it needs, or its network answers slowly; or the network row of VM Performance (%) is yellow or worse.
- Started from the network step of [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md).
- The VM KPI scores transmit drops; receive drops on a VMXNET3 ring are caused and fixed in the Guest OS driver, so they are the Guest OS owner's to fix ([`sp5-framework/concepts/realms-and-layers`](../../../sp5-framework/concepts/realms-and-layers.md), section Consumer and provider metric types).

## Flow
```mermaid
flowchart TD
  S1[1. Transmit drops, receive drops and throughput] -->|receive drops| S2[2. Reason from rxSummary]
  S1 -->|transmit drops| S6[6. Reason of the transmit drop]
  S1 -->|no drops| S7[7. Bandwidth limit: shaping and NetIOC]
  S2 --> S3[3. High packet rate VM?]
  S3 --> S4[4. vCPU that drains the ring]
  S4 --> S5[5. Ring size and RSS]
  S5 --> S10[10. vCenter events]
  S6 --> S7
  S7 --> S8[8. Physical adapter of the host]
  S8 --> S9[9. Latency without drops]
  S9 --> S10
  S10 --> S11[11. VM log and ESXi log]
  S11 --> S12[12. Broadcom KB articles]
  S8 -.->|errors, drops or a full vmnic| TE[ESXi Network slow]
  S9 -.->|TCP retransmits, clean counters| TC[Cluster Network slow]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
```

## Checks, in order
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Transmit drops, receive drops and throughput of each vNIC (VirtualMachine).
   - Read the transmit drops in VM Network Packets Dropped. The limit is the row `VirtualMachine/Network Dropped Tx`, which the KPI also uses.
   - Read the receive drops in VM Network Packets Dropped. They have no row. Reason: the KPI leaves them out, because they give too many false positives.
   - Read the data rate in VM Network Throughput. See [`vsphere/technology/network/metrics/virtual-motherboard/throughput`](metrics/virtual-motherboard/throughput.md).
   - If there are transmit drops, → step 6.
   - If there are receive drops, read the port statistics of the vNIC port. See [`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](metrics/virtual-motherboard/packets-dropped.md).
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/clientStats
   ```
   - If droppedRx is above 0 (example: 2,620), the receive drops are confirmed. → step 2.
   - If there are no transmit drops and no receive drops, and the VM is still slow, → step 7.
2. Reason, from the vmxnet3 receive queue summary (VirtualMachine).
   - Read the receive queue summary of the vNIC port.
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/vmxnet3/rxSummary
   ```
   - Compare "running out of buffers" with the drop count of step 1. If they match (example: 2,620), running out of buffers is the reason for the drops.
   - Read "# of times the 1st ring is full" (example: 354).
   - Read "1st ring size" and "2nd ring size" (example: 512 each).
   - Read the other reasons: fail to map, rx queue stopped, copy failures, large headers, MTU exceeded. If they are 0, they are not the reason.
   - Go to → step 3.
3. Consumption (VirtualMachine).
   - Find out if the VM is a network VM (firewall, router), or a VM that expects high packet rates. See [`vsphere/technology/network/metrics/virtual-motherboard/packets`](metrics/virtual-motherboard/packets.md).
   - Go to → step 4.
4. CPU (VirtualMachine).
   - Find the vCPU that drains the receive ring. Read the Guest OS CPU use of that vCPU, VM CPU Ready ([`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../cpu/metrics/virtual-motherboard/ready.md)) and VM CPU Co-stop ([`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../cpu/metrics/virtual-motherboard/co-stop.md)).
   - If that vCPU is busy, or if VM CPU Ready or VM CPU Co-stop holds it back, the ring stays full. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Receive drop, and Broadcom KB 312565.
   - If one vCPU is busy and the others are idle, the VM uses one receive queue. See the section Single receive queue of the same file.
   - Go to → step 5.
5. Configuration (VirtualMachine).
   - Read the size of the receive ring in the Guest OS driver.
   - Find out if the VM requests NetQ RSS. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).
   - Go to → step 10.
6. Reason of the transmit drop (HostSystem).
   - Run `pktcap-uw --capture Drop` on the host. It shows where the packet was dropped and the reason: a firewall rule, a VLAN mismatch, a checksum fault or the physical adapter. vCenter counts the drop and does not give the reason.
   - If a Distributed Firewall rule rejected the traffic, the drops of the VM increase and the network has no fault. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Drop by an NSX Distributed Firewall rule. If the rule works as intended, no action is necessary.
   - Too little CPU in the VM or in the host also drops packets on the way out.
   - Go to → step 7.
7. Bandwidth limit (VirtualMachine, DistributedVirtualPortgroup).
   - If the throughput stays flat at a round number and the physical adapter has room, look for a limit.
   - Read the traffic shaping of the port group. It caps the port group at its average and peak bandwidth. It applies to both directions on a distributed switch, and only to outbound traffic on a standard switch.
   - Read the Network I/O Control limit of the vNIC. It applies even when the adapter has spare capacity, for transmit only. See [`vsphere/technology/network/concepts/netioc`](concepts/netioc.md).
   - If both limits exist, the lower one applies. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - Go to → step 8.
8. Physical adapter of the host (HostSystem).
   - In esxtop, find the vmnic that carries the VM. See [`vsphere/tools/esxtop/network`](../../tools/esxtop/network.md).
   - If the vmnic is near its link speed, drops packets or counts errors, open the flow → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md).
   - If the vmnic is clean and has room, → step 9.
9. Latency without drops (VirtualMachine).
   - Read the type of the virtual adapter. VMXNET3 is the recommended type.
   - Read the interrupt coalescing setting. Interrupt coalescing saves CPU and adds latency, from hundreds of microseconds to a few milliseconds. Only a latency-sensitive workload notices this. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).
   - Read VM CPU Ready and VM CPU Co-stop. Each of them delays packets too.
   - Look for a second VM with the same MAC address on the same network. Two such VMs lose packets at random.
   - If the Guest OS has TCP retransmits and every vSphere counter is clean, a physical switch loses the packets. Open the flow → [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md).
   - Go to → step 10.
10. vCenter events (VirtualMachine).
   - Search the events of the VM in the slow period for a move to another host, and for a change of its port group or adapter.
   - Search for a duplicate MAC address, and for a change of a firewall rule.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 11.
11. VM log and ESXi log (VirtualMachine, HostSystem).
   - Search the vmkernel.log of the host for the port or the name of the VM. A line shows when a packet was dropped because it was longer than the MTU of the virtual adapter. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Search the vmware.log of the VM for changes of its network adapter.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 12.
12. Broadcom KB articles (VirtualMachine).
   - Search for "vmxnet3 out of buffers". Add the ESXi build and the VMware Tools version.
   - VMXNET3 can lose packets in very high bursts when the buffers run out (Broadcom KB 324556, legacy 2039495).
   - Compare the build with Broadcom KB 414976 before you look for a few drops. Reason: a counter fault reports small drops on distributed switch ports that did not happen.
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

## Order rationale
- The three metrics together first: the direction of the drop picks the branch, because receive and transmit drops have different causes and owners.
- Receive drops: the reason before any change, because only rxSummary tells a full ring from the other causes. Packet rate and CPU before ring size: a larger ring absorbs a burst; when the vCPU that drains it is starved, a larger ring only delays the drops (Broadcom KB 312565).
- Transmit drops: the reason, then the limits, then the physical adapter, in the order the packet meets them.
- Latency without drops last among the causes, because it is what is left when no counter moves.
- Events, log and KB last: they add what the counters do not show.

## Interpretation
- Drops = running out of buffers and ring full, while the vCPU that drains the ring is not starved: the receive ring is too small for the bursts. A ring of 2K instead of 512 is a field suggestion.
- Network VMs (firewalls, routers) or VMs expecting high packet rates: check whether the VM requests NetQ RSS.
- Drops while the vCPU that drains the ring is busy in the guest, or in Ready or Co-stop: a CPU problem, not a ring size problem (Broadcom KB 312565).
- VMXNET3 can lose packets in very high bursts when buffers run out (Broadcom KB 324556, legacy 2039495).
- Transmit drops with a firewall rule as the reason: the policy works. No network fault.
- Throughput flat at a round number and an idle vmnic: shaping or a Network I/O Control limit.
- No drops, retransmits in the guest: a physical switch.

## Single receive queue
- A VMXNET3 adapter with one receive queue has all its receive interrupts processed by one vCPU. That vCPU can saturate while the VM's other vCPUs idle, and the ring fills because it is not drained (Broadcom KB 440347).
- Symptoms of a single receive queue: running out of buffers and # of times the 1st ring is full rise in rxSummary; moving the VM to another host does not help (Broadcom KB 440347).
- Raising the VMXNET3 receive rings to their maximum does not stop drops caused by a single receive queue: a larger ring absorbs a burst, it does not drain faster (Broadcom KB 440347).
- The fix is Receive Side Scaling (RSS) in the Guest OS, with several receive queues spread over the vCPUs. Windows: VMXNET3 adapter Properties, Advanced tab, Maximum Number of RSS queues. Linux: the vmxnet3 driver parameter `num_rqs` (Broadcom KB 440347).
- The number of receive queues a VM can use is capped by its vCPU count: a 4-vCPU VM uses at most 4 (Broadcom KB 440347).
- Check the active queues on the host: `vsish -e ls /net/portsets/<switch>/ports/<port>/vmxnet3/rxqueues/` lists one directory per queue (Broadcom KB 440347).
- Guest RSS spreads receive work over vCPUs inside the VM. Host-side RSS on the physical NIC is a separate setting ([`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md)).

## Misconceptions
- "vSphere shows the drop reason" → only vsish shows it.
- "The largest receive ring fixes every receive drop" → with one receive queue, one vCPU drains the ring; turn on RSS in the guest instead.
- "Configure more receive queues than vCPUs for headroom" → the queues a VM can use are capped by its vCPU count.
- "Receive drops on the vNIC are the network team's problem" → a full VMXNET3 ring is caused and fixed in the Guest OS driver.
- "A larger receive ring stops the drops of a VM with high CPU Ready" → the ring fills because the vCPU does not drain it; a larger ring only delays the drops. Check VM CPU Ready and Co-stop and the Guest OS CPU of the vCPU that handles receive.
- "The VM drops packets, so the network is broken" → a firewall rule that rejects traffic counts as a drop.
- "No drops, so the network is not the cause" → a bandwidth limit, or a loss inside a physical switch, leaves the drop counters at 0.

## Metadata
```yaml
id: vsphere/technology/network/vm-network-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- network
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
- HostSystem
internal_derive:
- vsphere/technology/network/metrics/virtual-motherboard/packets-dropped
- vsphere/technology/network/concepts/packet-drop-accounting
- vsphere/technology/network/metrics/virtual-motherboard/packets
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/technology/cpu/metrics/virtual-motherboard/co-stop
- vsphere/technology/network/configuration/rss-and-interrupt-coalescing
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/network/metrics/virtual-motherboard/throughput
- vsphere/technology/network/concepts/netioc
- vsphere/architecture/resource-controls
- vsphere/tools/esxtop/network
- vsphere/technology/network/esxi-network-slow
- vsphere/technology/network/cluster-network-slow
- vsphere/architecture/log-files
related:
- vsphere/technology/network/metrics/host/packets-dropped
- sp5-framework/performance/performance-management
source:
  document: Knowledge base; Broadcom KB 440347 (Mitigating VMXNET3 adapter packet drops due to single receive queue, all ESXi versions); Broadcom KB 312565 (dropped receive packets at the virtual switch port, all ESXi versions); Broadcom KB 324556 (legacy 2039495); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB 414976 (small packet drops reported incorrectly for a distributed switch port)
  path: 'Network > ESXi > Contention Metrics > Dropped Packet > vsish; section Single receive queue from Broadcom KB 440347; vSphere 9.1 documentation, Network Adapter Basics, VMXNET 3 multiqueue (RSS in Windows) (p. 981); project/sources/technology-slow-flows.md > Network: causes at the VM; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 6 to 9 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 11 (the MTU line) and step 12 (the counter fault) come from search summaries of Broadcom KB 317479 and KB 414976, not read in full (https://knowledge.broadcom.com/external/article/317479, https://knowledge.broadcom.com/external/article/414976).'
status: draft
```

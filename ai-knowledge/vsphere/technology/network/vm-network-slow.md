# VM Network slow

## Symptom
- A VM loses packets, gets less bandwidth than it needs, or its network answers slowly; or the network row of VM Performance (%) is yellow or worse.
- Started from the network step of [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md).
- The VM KPI scores transmit drops; receive drops on a VMXNET3 ring are caused and fixed in the Guest OS driver, so they are the Guest OS owner's to fix ([`sp5-framework/concepts/realms-and-layers`](../../../sp5-framework/concepts/realms-and-layers.md), section Consumer and provider metric types).

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 Transmit drops, receive drops and throughput"]
  end
  subgraph Receive["2. Receive drops"]
    S21["2.1 Reason from rxSummary"]
    S22["2.2 Consumption: high packet rate VM"]
    S23["2.3 CPU: the vCPU that drains the ring"]
    S24["2.4 Configuration: ring size and RSS"]
  end
  subgraph Path["3. Bandwidth and path"]
    S31["3.1 Bandwidth limit: shaping and NetIOC"]
    S32["3.2 Physical adapter of the host"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S31 ~~~ S32
  S11 -->|receive drops| Receive
  S11 -->|transmit drops| S111["1.1.1 Reason of the transmit drop"]
  S11 -->|transmit drops, or no drops| Path
  S32 -->|errors, drops or a full vmnic| TE["ESXi Network slow"]
  S32 -->|clean, with room| S321["3.2.1 Latency without drops"]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 3.2.1 follows 3.2 only.

### 1. Problem

1.1 Drops and throughput of each vNIC (VirtualMachine).
   - Read the transmit drops in VM Network Packets Dropped. The limit is the row `VirtualMachine/Network Dropped Tx`, which the KPI also uses.
   - Read the receive drops in VM Network Packets Dropped. They have no row. Reason: the KPI leaves them out, because they give too many false positives.
   - Read the data rate in VM Network Throughput. See [`vsphere/technology/network/metrics/virtual-motherboard/throughput`](metrics/virtual-motherboard/throughput.md).
   - If there are transmit drops, → step 1.1.1 and → phase 3.
   - If there are receive drops, read the port statistics of the vNIC port. See [`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](metrics/virtual-motherboard/packets-dropped.md).
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/clientStats
   ```
   - If droppedRx is above 0 (example: 2,620), the receive drops are confirmed. → phase 2.
   - If there are no transmit drops and no receive drops, and the VM is still slow, → phase 3.

1.1.1 Reason of the transmit drop (HostSystem).
   - Do this step only when Drops and throughput of each vNIC shows transmit drops.
   - Run `pktcap-uw --capture Drop` on the host. It shows where the packet was dropped and the reason: a firewall rule, a VLAN mismatch, a checksum fault or the physical adapter. vCenter counts the drop and does not give the reason.
   - If a Distributed Firewall rule rejected the traffic, the drops of the VM increase and the network has no fault. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Drop by an NSX Distributed Firewall rule. If the rule works as intended, no action is necessary.
   - Too little CPU in the VM or in the host also drops packets on the way out.

### 2. Receive drops
Do this phase only when Drops and throughput of each vNIC shows receive drops. Do all the steps, also when one of them finds a cause.

2.1 Reason, from the vmxnet3 receive queue summary (VirtualMachine).
   - Read the receive queue summary of the vNIC port.
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/vmxnet3/rxSummary
   ```
   - Compare "running out of buffers" with the drop count of step 1.1. If they match (example: 2,620), running out of buffers is the reason for the drops.
   - Read "# of times the 1st ring is full" (example: 354).
   - Read "1st ring size" and "2nd ring size" (example: 512 each).
   - Read the other reasons: fail to map, rx queue stopped, copy failures, large headers, MTU exceeded. If they are 0, they are not the reason.

2.2 Consumption (VirtualMachine).
   - Find out if the VM is a network VM (firewall, router), or a VM that expects high packet rates. See [`vsphere/technology/network/metrics/virtual-motherboard/packets`](metrics/virtual-motherboard/packets.md).

2.3 CPU (VirtualMachine).
   - Find the vCPU that drains the receive ring. Read the Guest OS CPU use of that vCPU, VM CPU Ready ([`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../cpu/metrics/virtual-motherboard/ready.md)) and VM CPU Co-stop ([`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../cpu/metrics/virtual-motherboard/co-stop.md)).
   - If that vCPU is busy, or if VM CPU Ready or VM CPU Co-stop holds it back, the ring stays full. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Receive drop, and Broadcom KB 312565.
   - If one vCPU is busy and the others are idle, the VM uses one receive queue. See the section Single receive queue of the same file.

2.4 Configuration (VirtualMachine).
   - Read the size of the receive ring in the Guest OS driver.
   - Find out if the VM requests NetQ RSS. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).

### 3. Bandwidth and path
Do this phase only when Drops and throughput of each vNIC shows transmit drops, or no drops at all on a VM that is still slow. Do all the steps, also when one of them finds a cause.

3.1 Bandwidth limit (VirtualMachine, DistributedVirtualPortgroup).
   - If the throughput stays flat at a round number and the physical adapter has room, look for a limit.
   - Read the traffic shaping of the port group. It caps the port group at its average and peak bandwidth. It applies to both directions on a distributed switch, and only to outbound traffic on a standard switch.
   - Read the Network I/O Control limit of the vNIC. It applies even when the adapter has spare capacity, for transmit only. See [`vsphere/technology/network/concepts/netioc`](concepts/netioc.md).
   - If both limits exist, the lower one applies. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).

3.2 Physical adapter of the host (HostSystem).
   - In esxtop, find the vmnic that carries the VM. See [`vsphere/tools/esxtop/network`](../../tools/esxtop/network.md).
   - If the vmnic is near its link speed, drops packets or counts errors, open the flow → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md).
   - If the vmnic is clean and has room, → step 3.2.1.

3.2.1 Latency without drops (VirtualMachine).
   - Do this step only when Physical adapter of the host is clean and has room.
   - Read the type of the virtual adapter. VMXNET3 is the recommended type.
   - Read the interrupt coalescing setting. Interrupt coalescing saves CPU and adds latency, from hundreds of microseconds to a few milliseconds. Only a latency-sensitive workload notices this. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).
   - Read VM CPU Ready and VM CPU Co-stop. Each of them delays packets too.
   - Look for a second VM with the same MAC address on the same network. Two such VMs lose packets at random.
   - If the Guest OS has TCP retransmits and every vSphere counter is clean, a physical switch loses the packets. Open the flow [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md).

Return to the parent flow: [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md), the VM slow flow. Continue there at Known bugs, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- The three metrics together first: the direction of the drop picks the branch, because receive and transmit drops have different causes and owners.
- The steps of one phase do not depend on each other. A person who does one step at a time follows the numbers.
- Receive drops: the reason before any change, because only rxSummary tells a full ring from the other causes. Packet rate and CPU before ring size: a larger ring absorbs a burst; when the vCPU that drains it is starved, a larger ring only delays the drops (Broadcom KB 312565).
- Transmit drops: the reason, the limits and the physical adapter, in the order the packet meets them.
- Latency without drops follows a clean physical adapter, because it is what is left when no counter moves.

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
- 'To check: Section ''Checks'': the order of steps 1.1.1, 3.1, 3.2 and 3.2.1 is Claude''s judgment; no source gives an order.'
status: draft
```

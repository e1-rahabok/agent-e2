# VM Network slow

## Symptom
- A VM loses packets, gets less bandwidth than it needs, or its network answers slowly; or the network row of VM Performance (%) is yellow or worse.
- Started from the network step of [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md), or from step 3.2 of [`vsphere/object-types/distributed-port-group/port-group-slow`](../../object-types/distributed-port-group/port-group-slow.md).
- The VM KPI scores transmit drops; receive drops on a VMXNET3 ring are caused and fixed in the Guest OS driver, so they are the Guest OS owner's to fix ([`sp5-framework/concepts/realms-and-layers`](../../../sp5-framework/concepts/realms-and-layers.md), section Consumer and provider metric types).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Transmit drops, receive drops and throughput"]
    S111["1.1.1 Cause of the transmit drop"]
    S112["1.1.2 Am I alone?"]
  end
  subgraph Receive["2. Receive drops"]
    S21["2.1 Cause from rxSummary"]
    S22["2.2 Consumption: high packet rate VM"]
    S23["2.3 CPU: the vCPU that drains the ring"]
    S24["2.4 Configuration: ring size and RSS"]
  end
  subgraph Path["3. Bandwidth and path"]
    S31["3.1 Bandwidth limit: shaping and NetIOC"]
    S32["3.2 Physical adapter of the host"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S31 ~~~ S32
  S11 -->|transmit drops| S111
  S11 -->|transmit or receive drops| S112
  S11 -->|no drops| Path
  S112 -->|VMs of the host drop too| TE(["Next object: ESXi Network slow"])
  S112 -->|only VMs of the port group drop too| TP(["Next object: Port group is slow"])
  S112 -->|own cause: receive drops| Receive
  S112 -->|own cause: transmit drops| Path
  S32 -->|errors, drops or a full vmnic| TE
  S32 -->|clean, with room| S321["3.2.1 Latency without drops"]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  class TE,TP detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Steps 1.1.1 and 1.1.2 follow 1.1 only, and step 3.2.1 follows 3.2 only.

### 1. Problem

1.1 Drops and throughput of each vNIC (VirtualMachine).
   - Read the transmit drops and the receive drops apart.
   - Read the transmit drops in VM Network Packets Dropped. The limit is the row `VirtualMachine/Network Dropped Tx`, which the KPI also uses.
   - Read the receive drops in VM Network Packets Dropped. They have no row.
   - Read the data rate in VM Network Throughput. See [`vsphere/technology/network/metrics/virtual-motherboard/throughput`](metrics/virtual-motherboard/throughput.md).
   - If there are receive drops, read the port statistics of the vNIC port. See [`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](metrics/virtual-motherboard/packets-dropped.md).
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/clientStats
   ```
   - If droppedRx is above 0 (example: 2,620), the receive drops are confirmed.
   - If there are transmit drops, → step 1.1.1. If there are transmit drops, or receive drops are confirmed, → step 1.1.2.
   - If there are no transmit drops and no receive drops, and the VM is still slow, → phase 3.

1.1.1 Cause of the transmit drop (HostSystem).
   - Do this step only when Drops and throughput of each vNIC shows transmit drops.
   - Run `pktcap-uw --capture Drop` on the host. It shows where the packet was dropped and the reason: a firewall rule, a VLAN mismatch, a checksum fault or the physical adapter. vCenter counts the drop and does not give the reason.
   - If a Distributed Firewall rule rejected the traffic, the drops of the VM increase and the network has no fault. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Drop by an NSX Distributed Firewall rule. If the rule works as intended, no action is necessary.
   - Too little CPU in the VM or in the host also drops packets on the way out.

1.1.2 Am I alone? (VirtualMachine).
   - Do this step only when Drops and throughput of each vNIC shows transmit drops, or receive drops that droppedRx confirms.
   - Read the same drops on the other VMs of the same ESXi host, over the same period. Read the transmit drops of the VMs in VM Network Packets Dropped (row `VirtualMachine/Network Dropped Tx`). Receive drops have no row: use the test of step 1.1, droppedRx above 0.
   - Read them also on the other VMs of the port group of the vNIC that drops, on every host. A VM with vNICs on several port groups is read once for each of them.
   - Leave out a VM only when it has no drops and its throughput is low: it is idle.
   - If VMs of the host drop too, and at least one is outside the port group of this vNIC, → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md), the ESXi Network slow flow.
   - If only VMs of the port group drop too, → [`vsphere/object-types/distributed-port-group/port-group-slow`](../../object-types/distributed-port-group/port-group-slow.md), the Port group slow flow.
   - If the host's flow or the port group's flow opened this flow, use its result and do not open it again.
   - Look for the cause in this VM when it is alone, when no other VM drops, when it is clearly worse than the others, or when the parent's flow found no cause. Receive drops lead to → phase 2. Transmit drops lead to → phase 3.
   - A VM that is alone does not clear the host or the port group: a limit or a rule of the port group can hit one VM.

### 2. Receive drops
Do this phase only when Am I alone? finds the cause of the receive drops in this VM. Do all the steps, also when one of them finds a cause.

2.1 Cause, from the vmxnet3 receive queue summary (VirtualMachine).
   - Read the receive queue summary of the vNIC port.
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/vmxnet3/rxSummary
   ```
   - Compare "running out of buffers" with the drop count of step 1.1. If they match (example: 2,620), running out of buffers is the reason for the drops.
   - Read "# of times the 1st ring is full" (example: 354).
   - Read "1st ring size" and "2nd ring size" (example: 512 each).
   - Read the other reasons: fail to map, rx queue stopped, copy failures, large headers, MTU exceeded. If they are 0, they are not the reason.
   - Do this step before you change anything.

2.2 Consumption (VirtualMachine).
   - Find out if the VM is a network VM (firewall, router), or a VM that expects high packet rates. See [`vsphere/technology/network/metrics/virtual-motherboard/packets`](metrics/virtual-motherboard/packets.md).

2.3 CPU (VirtualMachine).
   - Find the vCPU that drains the receive ring. Read the Guest OS CPU use of that vCPU, VM CPU Ready ([`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../cpu/metrics/virtual-motherboard/ready.md)) and VM CPU Co-stop ([`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../cpu/metrics/virtual-motherboard/co-stop.md)).
   - If that vCPU is busy, or if VM CPU Ready or VM CPU Co-stop holds it back, the ring stays full. The cause is the CPU, and a larger ring only delays the drops. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Receive drop, and Broadcom KB 312565.
   - If one vCPU is busy and the others are idle, the VM uses one receive queue. Turn on Receive Side Scaling (RSS) in the Guest OS. A larger ring or another host does not help. See the section Single receive queue of the same file.

2.4 Configuration (VirtualMachine).
   - Read the size of the receive ring in the Guest OS driver.
   - If the ring gets full and the vCPU that drains it is neither busy nor held back, the ring is too small for the bursts. A ring of 2K in place of 512 is a field suggestion.
   - For a network VM or a VM with high packet rates, find out if the VM requests NetQ RSS. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).

### 3. Bandwidth and path
Do this phase only when Am I alone? finds the cause of the transmit drops in this VM, or when Drops and throughput of each vNIC shows no drops at all on a VM that is still slow. Do all the steps, also when one of them finds a cause.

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
  document: Knowledge base; Broadcom KB 440347 (Mitigating VMXNET3 adapter packet drops due to single receive queue, all ESXi versions); Broadcom KB 312565 (dropped receive packets at the virtual switch port, all ESXi versions); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB 414976 (small packet drops reported incorrectly for a distributed switch port)
  path: 'Network > ESXi > Contention Metrics > Dropped Packet > vsish; project/sources/technology-slow-flows.md > Network: causes at the VM; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 1.1.1, 3.1, 3.2 and 3.2.1 is Claude''s judgment; no source gives an order.'
status: draft
```

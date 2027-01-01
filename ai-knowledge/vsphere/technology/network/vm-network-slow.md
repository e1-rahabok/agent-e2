# VM Network slow

## Symptom
- A VM loses packets, gets less bandwidth than it needs, or its network answers slowly; or the network row of VM Performance (%) is yellow or worse.
- Started from the network step of [`vsphere/object-types/vm/vm-slow`](../../object-types/vm/vm-slow.md), or from step 2.8 of [`vsphere/object-types/distributed-port-group/port-group-slow`](../../object-types/distributed-port-group/port-group-slow.md).
- The VM KPI scores transmit drops; receive drops on a VMXNET3 ring are caused and fixed in the Guest OS driver, so they are the Guest OS owner's to fix ([`sp5-framework/concepts/realms-and-layers`](../../../sp5-framework/concepts/realms-and-layers.md), section Consumer and provider metric types).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Transmit drops, receive drops and throughput"]
    S111["1.1.1 Cause of the transmit drop"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Receive["3. Receive drops"]
    S31["3.1 Cause from rxSummary"]
    S32["3.2 Consumption: high packet rate VM"]
    S33["3.3 CPU: the vCPU that drains the ring"]
    S34["3.4 Configuration: ring size and RSS"]
  end
  subgraph Path["4. Bandwidth and path"]
    S41["4.1 Bandwidth limit: shaping and NetIOC"]
    S42["4.2 Physical adapter of the host"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S41 ~~~ S42
  S11 -->|transmit drops| S111
  S11 -->|transmit or receive drops| Alone
  S11 -->|no drops| Path
  S21 -->|VMs of the host drop too| TE(["Next object: ESXi Network slow"])
  S21 -->|only VMs of the port group drop too| TP(["Next object: Port group is slow"])
  S21 -->|own cause: receive drops| Receive
  S21 -->|own cause: transmit drops| Path
  S42 -->|errors, drops or a full vmnic| TE
  S42 -->|clean, with room| S421["4.2.1 Latency without drops"]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  class TE,TP detail
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. Step 1.1.1 follows 1.1 only, and step 4.2.1 follows 4.2 only. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Problem

1.1 Drops and throughput of each vNIC (VirtualMachine).
   - Read the transmit drops and the receive drops apart.
   - Read the transmit drops in VM Network Packets Dropped. The limit is the row `VirtualMachine/Network Dropped Tx`, which the KPI also uses.
   - Read the receive drops in VM Network Packets Dropped. They have no row.
   - Read the data rate in VM Network Throughput. See [`vsphere/technology/network/metrics/virtual-motherboard/throughput`](metrics/virtual-motherboard/throughput.md).
   - If there are receive drops, ask the VMware admin for the port statistics of the vNIC port. See [`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](metrics/virtual-motherboard/packets-dropped.md).
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/clientStats
   ```
   - If droppedRx is above 0 (example: 2,620), the receive drops are confirmed.
   - If there are transmit drops, → step 1.1.1. If there are transmit drops, or receive drops are confirmed, → phase 2.
   - If there are no transmit drops and no receive drops, and the VM is still slow, → phase 4.

1.1.1 Cause of the transmit drop (HostSystem).
   - Do this step only when Drops and throughput of each vNIC shows transmit drops.
   - Ask the VMware admin to run `pktcap-uw --capture Drop` on the host. It shows where the packet was dropped and the reason: a firewall rule, a VLAN mismatch, a checksum fault or the physical adapter. That reason is the cause. vCenter counts the drop and does not give the reason.
   - If a Distributed Firewall rule rejected the traffic, the drops of the VM increase and the network has no fault. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Drop by an NSX Distributed Firewall rule. If the rule works as intended, no action is necessary.
   - Read VM CPU Ready, VM CPU Co-stop and the CPU utilization of the host. If one of them is not green in the slow period, too little CPU is a possible cause: it also drops packets on the way out.

### 2. Am I alone?
Do this phase only when Drops and throughput of each vNIC (step 1.1) finds transmit drops, or receive drops that droppedRx confirms.

2.1 Am I alone? (VirtualMachine).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - Read the same drops on the other VMs of the same ESXi host, over the same period. Read the transmit drops of the VMs in VM Network Packets Dropped (row `VirtualMachine/Network Dropped Tx`). Receive drops have no row: use the test of step 1.1, droppedRx above 0.
   - Read them also on the other VMs of the port group of the vNIC that drops, on every host. A VM with vNICs on several port groups is read once for each of them.
   - A group, most VMs, or an outlier: if VMs of the host drop too, and at least one is outside the port group of this vNIC, → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md), the ESXi Network slow flow. If only VMs of the port group drop too, → [`vsphere/object-types/distributed-port-group/port-group-slow`](../../object-types/distributed-port-group/port-group-slow.md), the Port group slow flow.
   - A group with a setting in common (shaping, NetIOC, ring size) and no shared host or port group: read that setting on the affected VMs too.
   - Own cause: receive drops lead to → phase 3. Transmit drops lead to → phase 4.

### 3. Receive drops
Do this phase only when Am I alone? finds the cause of the receive drops in this VM. Do all the steps, also when one of them finds a cause.

3.1 Cause, from the vmxnet3 receive queue summary (VirtualMachine).
   - Ask the VMware admin for the receive queue summary of the vNIC port.
   ```text
   vsish -e get /net/portsets/DvsPortset-0/ports/<port>/vmxnet3/rxSummary
   ```
   - Compare "running out of buffers" with the drop count of step 1.1. If they match (example: 2,620), running out of buffers is the reason for the drops.
   - Read "# of times the 1st ring is full" (example: 354). If it increases, the ring fills: read steps 3.3 and 3.4 for the reason.
   - Read "1st ring size" and "2nd ring size" (example: 512 each).
   - Read the other reasons: fail to map, rx queue stopped, copy failures, large headers, MTU exceeded. If one is above 0, it is a reason for the drops. If they are 0, they are not the reason.
   - Advise that nobody changes a setting before this reading, because a change alters the counters.

3.2 Consumption (VirtualMachine).
   - Read the packet rate of the VM, and compare it with the same hours before. No source gives a limit. See [`vsphere/technology/network/metrics/virtual-motherboard/packets`](metrics/virtual-motherboard/packets.md).
   - If it rose when the drops started, the load is a possible cause. Ask the owner if the VM is a network VM (firewall, router), or a VM that expects high packet rates. For such a VM, read `ethernetX.pNicFeatures` in step 3.4.

3.3 CPU (VirtualMachine).
   - Read which vCPU drains the receive ring. Read the Guest OS CPU use of that vCPU, VM CPU Ready ([`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../cpu/metrics/virtual-motherboard/ready.md)) and VM CPU Co-stop ([`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../cpu/metrics/virtual-motherboard/co-stop.md)).
   - If that vCPU is busy, or if VM CPU Ready or VM CPU Co-stop holds it back, the ring stays full. The cause is the CPU, and a larger ring only delays the drops. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Receive drop, and Broadcom KB 312565.
   - If one vCPU is busy and the others are idle, the VM uses one receive queue. Advise the admin of the Guest OS to turn on Receive Side Scaling (RSS). Do not recommend a larger ring or another host for this. See the section Single receive queue of the same file.
   - If that vCPU is neither busy nor held back, the CPU is not the cause.

3.4 Configuration (VirtualMachine).
   - Read the size of the receive ring in the Guest OS driver.
   - If the ring gets full and the vCPU that drains it is neither busy nor held back, the ring is too small for the bursts. Advise the admin of the Guest OS to enlarge it. A ring of 2K in place of 512 is a field suggestion.
   - For a network VM or a VM with high packet rates, read `ethernetX.pNicFeatures` in the VMX file. If it is not "4", the VM does not request NetQ RSS, so its packets are not spread over several CPUs. This is a possible cause only when the VM drops packets at a high packet rate. Advise the VMware admin to confirm that RSS is active on the physical adapter, and then to add the setting. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).

### 4. Bandwidth and path
Do this phase only when Am I alone? finds the cause of the transmit drops in this VM, or when Drops and throughput of each vNIC shows no drops at all on a VM that is still slow. Do all the steps, also when one of them finds a cause.

4.1 Bandwidth limit (VirtualMachine, DistributedVirtualPortgroup).
   - If the throughput stays flat at a round number and the physical adapter has room, a limit is a possible cause. Read the two limits below.
   - Read the traffic shaping of the port group. It caps the port group at its average and peak bandwidth. It applies to both directions on a distributed switch, and only to outbound traffic on a standard switch.
   - Read the Network I/O Control limit of the vNIC. It applies even when the adapter has spare capacity, for transmit only. See [`vsphere/technology/network/concepts/netioc`](concepts/netioc.md).
   - If both limits exist, the lower one applies. If the throughput is flat at it, that limit is the cause. Advise the VMware admin to raise it. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - If there is no limit, this step is not the cause. If the average throughput stays below the limit, a short burst can still reach it: say that it is open, and ask the VMware admin for a live reading in esxtop.

4.2 Physical adapter of the host (HostSystem).
   - Read in esxtop which vmnic carries the VM. See [`vsphere/tools/esxtop/network`](../../tools/esxtop/network.md).
   - If the vmnic is near its link speed, drops packets or counts errors, open the flow → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md).
   - If the vmnic is clean and has room, → step 4.2.1.

4.2.1 Latency without drops (VirtualMachine).
   - Do this step only when Physical adapter of the host is clean and has room.
   - Read the type of the virtual adapter. If it is not VMXNET3, advise the VMware admin to use VMXNET3, the recommended type.
   - Read the interrupt coalescing setting. Interrupt coalescing saves CPU and adds latency, from hundreds of microseconds to a few milliseconds. It is a possible cause only for a latency-sensitive workload. For such a VM, advise the VMware admin to test with coalescing off, which raises the CPU use. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).
   - Read VM CPU Ready and VM CPU Co-stop. If one of them is not green, it delays packets too, and the CPU is a possible cause.
   - Compare the MAC address of the VM with the MAC addresses of the other VMs on the same network. If two VMs have the same address, they lose packets at random. Advise the VMware admin to give one of them another address.
   - If the Guest OS has TCP retransmits and every vSphere counter is clean, a physical switch loses the packets. Ask the network team for its discard counters, and open the flow [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md).

Return to the parent flow: [`vsphere/object-types/vm/vm-slow`](../../object-types/vm/vm-slow.md), the VM slow flow. Continue there at VMware Tools, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- vsphere/object-types/vm/vm-slow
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
- 'To check: Section ''Checks'': the order of steps 1.1.1, 4.1, 4.2 and 4.2.1 is Claude''s judgment; no source gives an order.'
status: draft
```

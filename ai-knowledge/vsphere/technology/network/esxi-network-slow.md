# ESXi Network slow

## Symptom
- The physical adapters of one host drop packets or report errors, one of them runs near its link speed, or the network row of ESXi Performance (%) is yellow or worse.
- Started from the Network slow step of [`vsphere/object-types/esxi/esxi-slow`](../../object-types/esxi/esxi-slow.md), or from step 3.2 of [`vsphere/technology/network/vm-network-slow`](vm-network-slow.md).
- The bad packets of its physical network are the one reading that belongs to the host in the definition of a performing host ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). The VMs of the host are read in the other flows.
- The flow covers what the host owns: its adapters, their team and their driver. A drop inside a physical switch is in no counter of the host.

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 Dropped packets, error packets and throughput of each vmnic"]
  end
  subgraph Link["2. Errors and drops"]
    S21["2.1 Which counter: cable, ring or driver"]
    S22["2.2 Link speed and duplex"]
    S23["2.3 Receive ring and queues"]
  end
  subgraph Load["3. Load and hardware"]
    S31["3.1 Who fills the vmnic"]
    S32["3.2 Balance of the team"]
    S33["3.3 Host CPU for network work"]
    S34["3.4 Driver, firmware and slot"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34
  S11 -->|errors or drops| Link
  S11 -->|errors, drops, or near link speed| Load
  S32 -->|several hosts| TC["Cluster Network slow"]
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together.

### 1. Problem

1.1 Drops, errors and throughput of each vmnic (HostSystem).
   - Read ESXi Network Packets Dropped ([`vsphere/technology/network/metrics/host/packets-dropped`](metrics/host/packets-dropped.md)) and ESXi Network Error Packets and Unknown Protocol Frames ([`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md)). The limit is the row `HostSystem/ESXi Bad Network Packets`.
   - Read ESXi Network Throughput and Packets for each vmnic and each direction. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](metrics/host/throughput.md). Reason: the total of the team hides one full adapter.
   - If there are errors or drops, → phase 2 and → phase 3.
   - If there are no errors or drops, and a vmnic is near its link speed, → phase 3.
   - If there are no errors or drops, and no vmnic is near its link speed, stop: the host is not the cause.

### 2. Errors and drops
Do this phase only when Drops, errors and throughput of each vmnic shows errors or drops. Do all the steps, also when one of them finds a cause.

2.1 Which counter (HostSystem).
   - Run `esxcli network nic stats get -n <vmnic>` two times and compare the results. Reason: the counters add up since the last boot. See [`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md), section Detail with esxcli.
   - If the CRC errors increase, the cause is the cable, the transceiver or the port. Tell the hardware team or the network team.
   - If the missed, FIFO or over errors increase, the adapter cannot hand over the packets fast enough.
   - If there are drops and no errors, run `pktcap-uw --capture Drop`. It shows where in the host the packet was dropped and the reason. Examples: a firewall rule, a VLAN mismatch, a checksum fault.

2.2 Link speed and duplex (HostSystem).
   - Run `esxcli network nic list`. It shows the speed that each link negotiated.
   - If the speed of an adapter is below the speed of its port, this is a cause.
   - If the speed or the duplex of an adapter is different from its team or from the switch port, this is a cause.

2.3 Receive ring and queues (HostSystem).
   - If the missed or FIFO errors increase, compare the current receive ring with the maximum of the adapter.
   - A larger ring absorbs a burst. It does not add capacity. Confirm the size with the hardware vendor.
   - If one receive queue has discards and the other queues are quiet, there are two possible causes: bursts of one flow, or receive side scaling that is off. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).

### 3. Load and hardware
Do this phase only when Drops, errors and throughput of each vmnic shows errors, drops or a vmnic near its link speed. Do all the steps, also when one of them finds a cause.

3.1 Who fills the vmnic (HostSystem, VirtualMachine).
   - In esxtop, find the ports that use the vmnic. See [`vsphere/tools/esxtop/network`](../../tools/esxtop/network.md). VMs, vMotion, vSAN, NFS, iSCSI and backup share the adapter.
   - If one VM or one traffic type uses most of the adapter, read the Network I/O Control shares. The shares decide how the traffic divides a full adapter, for transmit only. See [`vsphere/technology/network/concepts/netioc`](concepts/netioc.md).
   - The part that one VM can get changes with the traffic of the others. See [`vsphere/technology/network/concepts/network-characteristics`](concepts/network-characteristics.md), section No fixed upper limit.

3.2 Balance of the team (HostSystem).
   - Read the load of each uplink and the teaming policy. See [`vsphere/technology/network/concepts/nic-teaming`](concepts/nic-teaming.md).
   - If one uplink is full and the others are idle, examine the teaming policy. Only Route based on physical NIC load looks at the load. With this policy, the distributed switch tests the uplinks every 30 seconds. It moves the busiest port off an uplink whose load is above 75 percent. With the other policies, a port stays on its uplink.
   - If the policy is IP hash, make sure that the physical switch has a matching EtherChannel. Without it, packets are lost.
   - If all the uplinks are full, the host needs less traffic or more bandwidth.
   - If other hosts of the cluster have the same problem, open the flow → [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md).

3.3 Host CPU for network work (HostSystem).
   - Read ESXi CPU Core Utilization. See [`vsphere/technology/cpu/metrics/host/core-utilization`](../cpu/metrics/host/core-utilization.md).
   - Reason: the host uses CPU to process packets. A host that is short of CPU drops or delays packets while the link has room.
   - If much broadcast or multicast traffic goes to several VMs, it adds to the CPU work. SplitRx mode spreads that work. See [`vsphere/technology/network/configuration/splitrx-mode`](configuration/splitrx-mode.md).

3.4 Driver, firmware and slot (HostSystem).
   - Read the driver and the firmware of the adapter as a pair. Compare the pair with the compatibility guide and with the peers in the cluster. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../object-types/esxi/configuration/esxi-configuration-review.md).
   - Find the slot of the adapter. A slot with too little bandwidth, or on another NUMA node than the busy VMs, lowers the maximum throughput.

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at What the affected VMs share, and the children, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- Drops, errors and throughput together first: they split a faulty link from a full one.
- The steps of one phase do not depend on each other. A person who does one step at a time follows the numbers.
- The counter before any change: a cable, a ring and a driver need different fixes.
- The link and the ring before the traffic: a link at the wrong speed makes normal traffic look like too much.
- Who fills the adapter, then how the team spreads it, then the CPU that moves it.
- Driver, firmware and slot last among the causes, because they need maintenance.

## Interpretation
- CRC errors: the cable, the transceiver or the switch port.
- Missed or FIFO errors at high packet rate: the ring or the receive queues.
- Drops with room on the wire and a busy host CPU: the host CPU.
- One full uplink beside idle ones: the teaming policy, or one large flow.
- Everything clean and the VMs still lose packets: the drop is in the VM's port or in the physical switch.

## Misconceptions
- "The team has room, so no uplink is full" → the average hides one full uplink. Read each vmnic.
- "The counters show errors, so the problem is now" → they add up since the last boot. Read them twice.
- "No drops on the host, so the network is clean" → a drop inside the physical switch is counted only there.
- "A larger ring fixes every receive drop" → it absorbs a burst. It does not repair a cable or add CPU.

## Metadata
```yaml
id: vsphere/technology/network/esxi-network-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- network
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- HostSystem
internal_derive:
- vsphere/object-types/esxi/esxi-slow
- vsphere/technology/network/vm-network-slow
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/host/errors
- vsphere/technology/network/metrics/host/throughput
- vsphere/technology/network/concepts/network-characteristics
- vsphere/technology/network/configuration/rss-and-interrupt-coalescing
- vsphere/tools/esxtop/network
- vsphere/technology/network/concepts/netioc
- vsphere/technology/network/concepts/nic-teaming
- vsphere/technology/network/cluster-network-slow
- vsphere/technology/cpu/metrics/host/core-utilization
- vsphere/technology/network/configuration/splitrx-mode
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/architecture/log-files
related:
- vsphere/technology/network/concepts/packet-drop-accounting
- vsphere/object-types/esxi/esxi-alerts
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB articles listed in the source note
  path: 'project/sources/technology-slow-flows.md > Network: causes at the ESXi host; project/sources/technology-slow-flows.md > Events; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.3 and 3.1 to 3.4 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks'', step 2.3 (discards on one queue) comes from a search summary of Broadcom KB 436088, not read in full (https://knowledge.broadcom.com/external/article/436088).'
status: draft
```

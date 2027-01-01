# ESXi Network slow

## Symptom
- The physical adapters of one host drop packets or report errors, one of them runs near its link speed, or the network row of ESXi Performance (%) is yellow or worse.
- Started from the Network slow step of [`vsphere/object-types/esxi/esxi-slow`](../../object-types/esxi/esxi-slow.md), or from step 2.1 or step 4.2 of [`vsphere/technology/network/vm-network-slow`](vm-network-slow.md), or from step 1.2 of [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md).
- The bad packets of its physical network are the one reading that belongs to the host in the definition of a performing host ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). The VMs of the host are read in the other flows.
- The flow covers what the host owns: its adapters, their team and their driver. A drop inside a physical switch is in no counter of the host.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Dropped packets, error packets and throughput of each vmnic"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Link["3. Errors and drops"]
    S31["3.1 Which counter: cable, ring or driver"]
    S32["3.2 Link speed and duplex"]
    S33["3.3 Receive ring and queues"]
  end
  subgraph Load["4. Load and hardware"]
    S41["4.1 Who fills the vmnic"]
    S42["4.2 Balance of the team"]
    S43["4.3 Host CPU for network work"]
    S44["4.4 Driver, firmware and slot"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|vmnic errors or drops, or VMs drop| Alone
  S11 -->|near link speed| Load
  S21 -->|own cause: vmnic errors or drops| Link
  S21 -->|own cause: errors, drops or VMs that drop| Load
  S21 -->|other hosts of the cluster show it too| TC(["Next object: Cluster Network slow"])
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
  class TC detail
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Problem

1.1 Drops, errors and throughput of each vmnic (HostSystem).
   - Read ESXi Network Packets Dropped ([`vsphere/technology/network/metrics/host/packets-dropped`](metrics/host/packets-dropped.md)) and ESXi Network Error Packets and Unknown Protocol Frames ([`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md)). The limit is the row `HostSystem/ESXi Bad Network Packets`.
   - Read ESXi Network Throughput and Packets for each vmnic and each direction. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](metrics/host/throughput.md).
   - Read the transmit drops (row `VirtualMachine/Network Dropped Tx`) and the receive drops (droppedRx above 0) of the VMs of the host in VM Network Packets Dropped. Several VMs that drop with clean vmnics point to the host CPU or to the ports of the VMs.
   - If there are errors or drops on a vmnic, or several VMs of the host drop, → phase 2.
   - If there are no errors or drops on a vmnic, no VMs drop, and a vmnic is near its link speed, → phase 4.
   - If there are no errors or drops, no VMs drop, and no vmnic is near its link speed, stop: the host is not the cause. If the VMs still lose packets, the drop is in the port of the VM or in a physical switch.

### 2. Am I alone?
Do this phase only when Drops, errors and throughput of each vmnic (step 1.1) finds errors or drops on a vmnic, or several VMs of the host drop.

2.1 Am I alone? (HostSystem).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - Read the row `HostSystem/ESXi Bad Network Packets` and the drops of the VMs on the other hosts of the cluster, over the same period.
   - A group, most hosts, or an outlier: → [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md), the Cluster Network slow flow.
   - A group with a setting in common (team policy, link speed, driver and firmware) and no cluster flow to open: read that setting on the affected hosts too.
   - Own cause: errors or drops on a vmnic lead to → phase 3 and → phase 4. VMs that drop with clean vmnics lead to → phase 4.

### 3. Errors and drops
Do this phase only when Am I alone? finds the cause of the errors or drops in this host. Do all the steps, also when one of them finds a cause.

3.1 Which counter (HostSystem).
   - Ask the VMware admin to run `esxcli network nic stats get -n <vmnic>` two times, and compare the results. The counters are totals: only an increase between the two is a fault of now. See [`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md), section Detail with esxcli.
   - Advise that nobody restarts the host before this reading: a restart resets the counters.
   - If the CRC errors increase, the cause is the cable, the transceiver or the port. Advise the hardware team or the network team to test each one.
   - If the missed, FIFO or over errors increase, the adapter cannot hand over the packets fast enough. Read step 3.3.
   - If there are drops and no errors, ask the VMware admin to run `pktcap-uw --capture Drop`. It shows where in the host the packet was dropped and the reason, such as a firewall rule, a VLAN mismatch or a checksum fault. That reason is the cause.

3.2 Link speed and duplex (HostSystem).
   - Ask the VMware admin to run `esxcli network nic list`. It shows the speed that each link negotiated.
   - If the speed of an adapter is below the speed of its port, this is a cause.
   - If the speed or the duplex of an adapter is different from its team or from the switch port, this is a cause.
   - For both, advise the network team to correct the port, the cable or the speed setting. If speed and duplex match everywhere, this step is not the cause.

3.3 Receive ring and queues (HostSystem).
   - If the missed or FIFO errors increase, compare the current receive ring with the maximum of the adapter.
   - If the current ring is below the maximum, advise the VMware admin to confirm a larger size with the hardware vendor. A larger ring absorbs a burst. It does not add capacity.
   - If one receive queue has discards and the other queues are quiet, there are two possible causes: bursts of one flow, or receive side scaling that is off. Ask the VMware admin for the driver parameters of the adapter: they show if it is off. See [`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md).

### 4. Load and hardware
Do this phase only when Am I alone? finds the cause in this host, or when Drops, errors and throughput of each vmnic shows a vmnic near its link speed and no errors, no drops and no VMs that drop. Do all the steps, also when one of them finds a cause.

4.1 Who fills the vmnic (HostSystem, VirtualMachine).
   - Read in esxtop which ports use the vmnic. See [`vsphere/tools/esxtop/network`](../../tools/esxtop/network.md). VMs, vMotion, vSAN, NFS, iSCSI and backup share the adapter.
   - If one VM or one traffic type uses most of a full adapter, it is a possible cause: name it. Read the Network I/O Control shares, and advise the VMware admin to correct them when an important traffic type has too few. The shares decide how the traffic divides a full adapter, for transmit only. See [`vsphere/technology/network/concepts/netioc`](concepts/netioc.md).
   - Do not report a fixed maximum for one VM: the part that it can get changes with the traffic of the others. See [`vsphere/technology/network/concepts/network-characteristics`](concepts/network-characteristics.md), section No fixed upper limit.

4.2 Balance of the team (HostSystem).
   - Read the load of each uplink and the teaming policy. See [`vsphere/technology/network/concepts/nic-teaming`](concepts/nic-teaming.md).
   - If one uplink is full and the others are idle, the teaming policy is a possible cause. Advise the VMware admin to use Route based on physical NIC load on a distributed switch, unless one large flow fills the uplink. Only Route based on physical NIC load looks at the load. With this policy, the distributed switch tests the uplinks every 30 seconds. It moves the busiest port off an uplink whose load is above 75 percent. With the other policies, a port stays on its uplink. One large flow also fills one uplink.
   - If the policy is Route based on IP hash, or the port group uses a link aggregation group, do not advise a change of the policy alone. The ports of the physical switch form an EtherChannel, and a mix of the two disrupts the network. Advise the VMware admin and the network team to change both sides in the same planned window.
   - If the policy is IP hash, ask the network team if the physical switch has a matching EtherChannel. Without it, packets are lost.
   - If all the uplinks are full, the load is the cause. Advise the VMware admin to move VMs with much traffic to another host, or to add uplinks.
   - If no uplink is full, the balance of the team is not the cause.

4.3 Host CPU for network work (HostSystem).
   - Read ESXi CPU Core Utilization. See [`vsphere/technology/cpu/metrics/host/core-utilization`](../cpu/metrics/host/core-utilization.md).
   - If there are drops, the link has room and the host CPU is busy, the host CPU is the cause. Advise the VMware admin to move VMs to a host with free CPU.
   - If several VMs receive much broadcast or multicast traffic, it adds to the CPU work. Read the SplitRx mode, which spreads that work. If it is off, advise the VMware admin to turn it on. See [`vsphere/technology/network/configuration/splitrx-mode`](configuration/splitrx-mode.md).
   - If the host CPU is not busy, read Peak Core Usage before you clear it: one full core can drop packets while the average of the host is low. If no core is full, the host CPU is not the cause. See [`vsphere/technology/cpu/metrics/host/peak-core-usage`](../cpu/metrics/host/peak-core-usage.md).

4.4 Driver, firmware and slot (HostSystem).
   - Read the driver and the firmware of the adapter as a pair. Compare the pair with the compatibility guide and with the peers in the cluster. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../object-types/esxi/configuration/esxi-configuration-review.md).
   - If the pair is not in the guide, report it as a gap to close, and advise the VMware admin to install the pair that the guide lists. If this host has a pair that its peers without drops do not have, the pair is a possible cause.
   - Read the bandwidth and the NUMA node of the slot of the adapter. If the slot has too little bandwidth, or is on another NUMA node than the busy VMs, the maximum throughput is lower: a possible cause when the traffic is near it.

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at What the affected VMs share, and the children, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- 'To check: Section ''Checks'': the order of steps 3.1 to 3.3 and 4.1 to 4.4 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks'', step 3.3 (discards on one queue) comes from a search summary of Broadcom KB 436088, not read in full (https://knowledge.broadcom.com/external/article/436088).'
status: draft
```

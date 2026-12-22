# ESXi Network slow

## Symptom
- The physical adapters of one host drop packets or report errors, one of them runs near its link speed, or the network row of ESXi Performance (%) is yellow or worse.
- Started from the Network slow step of [`vsphere/object-types/esxi/esxi-slow`](../../object-types/esxi/esxi-slow.md), or from step 8 of [`vsphere/technology/network/vm-network-slow`](vm-network-slow.md).
- The flow covers what the host owns: its adapters, their team and their driver. A drop inside a physical switch is in no counter of the host.

## Flow
```mermaid
flowchart TD
  S1[1. Dropped packets, error packets and throughput of each vmnic] -->|clean, no vmnic near its speed| E1[Stop: the host is not the cause]
  S1 -->|errors or drops| S2[2. Which counter: cable, ring or driver]
  S1 -->|near link speed| S5
  S2 --> S3[3. Link speed and duplex]
  S3 --> S4[4. Receive ring and queues]
  S4 --> S5[5. Who fills the vmnic]
  S5 --> S6[6. Balance of the team]
  S6 --> S7[7. Host CPU for network work]
  S7 --> S8[8. Driver, firmware and slot]
  S8 --> S9[9. vCenter events]
  S9 --> S10[10. Log]
  S10 --> S11[11. Broadcom KB articles]
  S6 -.->|several hosts| TC[Cluster Network slow]
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
```

## Checks, in order
1. Dropped packets, error packets and throughput of each vmnic (HostSystem). Read ESXi Network Packets Dropped ([`vsphere/technology/network/metrics/host/packets-dropped`](metrics/host/packets-dropped.md)) and ESXi Network Error Packets and Unknown Protocol Frames ([`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md)), row `HostSystem/ESXi Bad Network Packets`. Read ESXi Network Throughput and Packets for each vmnic and each direction against its link speed ([`vsphere/technology/network/metrics/host/throughput`](metrics/host/throughput.md)): the total of the team hides one full adapter. All clean and no vmnic near its speed → stop: the host is not the cause. Errors or drops → step 2. Only a vmnic near its speed → step 5.
2. Which counter (HostSystem). `esxcli network nic stats get -n <vmnic>`, read twice, because the counters add up since the last boot. CRC errors: the cable, the transceiver or the port. Missed, FIFO or over errors: the adapter cannot hand over packets fast enough ([`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md), section Detail with esxcli). Drops with no error: `pktcap-uw --capture Drop` prints where in the host the packet was dropped and the reason, such as a firewall rule, a VLAN mismatch or a checksum fault. CRC errors → the hardware or network team, then → step 3. Otherwise → step 3.
3. Link speed and duplex (HostSystem). `esxcli network nic list` shows the speed that each link negotiated. An adapter that came up below the speed of its port, or that differs from its team or from the switch port, is a cause. → step 4.
4. Receive ring and queues (HostSystem). Missed or FIFO errors that rise: compare the current ring with the maximum of the adapter. Discards on one receive queue while the others are quiet: bursts of one flow, or receive side scaling that is off ([`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md)). A larger ring absorbs a burst; it does not add capacity. Confirm the size with the hardware vendor. → step 5.
5. Who fills the vmnic (HostSystem, VirtualMachine). VMs, vMotion, vSAN, NFS, iSCSI and backup share the adapter. esxtop shows which port uses which vmnic ([`vsphere/tools/esxtop/network`](../../tools/esxtop/network.md)). One VM or one traffic type takes most of it: Network I/O Control shares decide who gets what when the adapter is full, for transmit only ([`vsphere/technology/network/concepts/netioc`](concepts/netioc.md)). The part that one VM can get changes with the traffic of the others ([`vsphere/technology/network/concepts/network-characteristics`](concepts/network-characteristics.md), section No fixed upper limit). → step 6.
6. Balance of the team (HostSystem). One uplink full while the others idle. Only Route based on physical NIC load looks at the load: the distributed switch tests the uplinks every 30 seconds, and moves the busiest port off an uplink whose load exceeds 75 percent. With the other policies a port stays on its uplink. IP hash needs a matching EtherChannel on the physical switch, or packets go missing ([`vsphere/technology/network/concepts/nic-teaming`](concepts/nic-teaming.md)). All uplinks full: the host needs less traffic or more bandwidth. Other hosts of the cluster show the same → [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md). → step 7.
7. Host CPU for network work (HostSystem). Packet handling uses CPU of the host. A host short of CPU drops or delays packets with room left on the wire: read ESXi CPU Core Utilization ([`vsphere/technology/cpu/metrics/host/core-utilization`](../cpu/metrics/host/core-utilization.md)). Much broadcast or multicast to several VMs adds to it; SplitRx mode spreads that work ([`vsphere/technology/network/configuration/splitrx-mode`](configuration/splitrx-mode.md)). → step 8.
8. Driver, firmware and slot (HostSystem). The driver and the firmware of the adapter as a pair, against the compatibility guide and against the peers in the cluster ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../object-types/esxi/configuration/esxi-configuration-review.md)). A slot with too little bandwidth, or on another NUMA node than the busy VMs, lowers the ceiling. → step 9.
9. vCenter events (HostSystem). Search the events of the host in the window for a link that went down or up, lost uplink redundancy, an adapter taken out because its link was unstable, and a change of the switch or the team. The chance of a hit is low, because slowness does not typically cause an event. → step 10.
10. Log (HostSystem). Search vobd.log for `vmnic.linkstate`, and vmkernel.log for the vmnic name with "link", "stuck" or "reset" ([`vsphere/architecture/log-files`](../../architecture/log-files.md)). The chance of a hit is low, because slowness rarely leaves a log line. → step 11.
11. Broadcom KB articles (HostSystem). Search for "receive discards" and "vmnic flapping", with the adapter model, the driver and the firmware versions. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

## Order rationale
- Drops, errors and throughput together first: they split a faulty link from a full one.
- The counter before any change: a cable, a ring and a driver need different fixes.
- The link and the ring before the traffic: a link at the wrong speed makes normal traffic look like too much.
- Who fills the adapter, then how the team spreads it, then the CPU that moves it.
- Driver, firmware and slot last among the causes, because they need maintenance.
- Events, log and KB last.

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
- 'To check: Section ''Checks, in order'': the order of steps 2 to 8 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 4 (discards on one queue) and steps 9 and 10 (link events and log words) come from search summaries of Broadcom KB 436088, KB 415206, KB 324499 and KB 387420, not read in full (https://knowledge.broadcom.com/external/article/436088, https://knowledge.broadcom.com/external/article/324499).'
status: draft
```

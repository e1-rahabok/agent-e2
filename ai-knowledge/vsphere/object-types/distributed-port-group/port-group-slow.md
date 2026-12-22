# Port group is slow

## Symptom
- The VMs of one distributed port group show dropped packets, slow transfers or timeouts, while the VMs of other port groups on the same hosts are fine. A port group has no performance score yet ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes), so a complaint, the dropped packets alert ([`vsphere/object-types/distributed-port-group/distributed-port-group-alerts`](distributed-port-group-alerts.md)) or a VM network row starts this flow.
- Dropped packets are the only network contention signal vSphere keeps for VM traffic: no network latency counter and no retransmit counter exist for a VM or a port ([`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md)).
- A port group spans the hosts of its VMs, and a VM can have vNICs on several port groups: VMs and port groups are many to many.
- A port group can be slow with the uplinks idle: traffic shaping on the port group and a limit on a vNIC cap the bandwidth at any load. The two controls and the lower one that wins are in [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
- Several port groups of one distributed switch are slow at the same time → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../distributed-switch/distributed-switch-slow.md). Step 3 here also compares the sibling port groups.
- All the VMs of one host are slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. Transmit drops per port]
    S2[2. Receive drops per port]
    S3[3. Drops per link aggregation group]
    S4[4. Packet rate]
    S5[5. Throughput of the top VMs]
    S6[6. vmnic dropped packets]
    S7[7. vmnic throughput]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 --> S8[8. Active alerts]
  S8 --> S9[9. Technology flows and the neighbours]
  S9 -.-> H1[Receive drops flow]
  S9 -.-> H2[ESXi host flow]
  S9 -.-> H3[Distributed switch flow]
  S9 -.-> H4[VM flow]
  S9 --> S10[10. Traffic shaping]
  S10 --> S11[11. Network I/O Control limits of the vNICs]
  S11 --> S12[12. Teaming policy]
  S12 --> S13[13. MTU and jumbo frames]
  S13 --> S14[14. Security policy]
  S14 --> S15[15. vmnic drivers and firmware]
  S15 --> S16[16. Events and tasks of known impact]
  S16 --> S17[17. Catch-all events and tasks]
  S17 --> S18[18. Log]
  S18 --> S19[19. Known bug]
  S19 --> END[Stop: the cause is outside the port group, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vnic-rx-drops.md" "vNIC receive drops" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
Steps 1 to 7 are independent: read them in any order, then read every result before step 8. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. Transmit drops per port (DistributedVirtualPortgroup). Read Distributed Switch Packets Dropped (switch, port and LAG). Dropped packets per distributed port, transmit, as a share of the packets of the same scope ([`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md)). The counters are statistics level 3 and read through the API: no history at the default level. The switch total hides one port, so read per port and per vNIC. Each component counts its own drops ([`vsphere/technology/network/concepts/packet-drop-accounting`](../../technology/network/concepts/packet-drop-accounting.md)). → step 8.
2. Receive drops per port (DistributedVirtualPortgroup). Read Distributed Switch Packets Dropped (switch, port and LAG). Dropped packets per distributed port, receive, as a share of the packets of the same scope. Receive drops at one vNIC with the ring full are caused and fixed in the Guest OS: step 9 hands them off. → step 8.
3. Drops per link aggregation group (DistributedVirtualPortgroup). Read Distributed Switch Packets Dropped (switch, port and LAG). Dropped packets per link aggregation group, transmit and receive, as a share of the packets of the same scope. → step 8.
4. Packet rate (DistributedVirtualPortgroup). Read Distributed Switch Packets (switch, port and LAG). The packet rate of the port group ([`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md)), with the other port groups of the same switch in the same window: a sibling with high load is the villain and this port group the victim. → step 8.
5. Throughput of the top VMs (VirtualMachine). Read VM Network Throughput. The VMs with the highest throughput on the port group in the window ([`vsphere/technology/network/metrics/virtual-motherboard/throughput`](../../technology/network/metrics/virtual-motherboard/throughput.md)): one villain VM can leave the others a fraction of the link ([`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network). The network has no fixed upper limit per workload ([`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit). → step 8.
6. vmnic dropped packets (HostSystem). Read ESXi Network Packets Dropped. The dropped packets of each vmnic, per host that runs the VMs ([`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md)). Row `HostSystem/ESXi Bad Network Packets`. → step 8.
7. vmnic throughput (HostSystem). Read ESXi Network Throughput and Packets. The throughput of each vmnic against the link speed ([`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md)). Usage is receive plus transmit, so it can pass the link speed with full duplex. With every teaming algorithm except IP hash, a vNIC never gets more than one uplink's speed ([`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md)). → step 8.
8. Active alerts (DistributedVirtualPortgroup). The vCenter alarms and the VCF Operations alerts on the port group, its switch, its hosts and its VMs in the window. The platform has already drawn a conclusion; read it before the settings. → step 9.
9. Technology flows (DistributedVirtualPortgroup). Receive drops at one vNIC with the ring full → [`vsphere/technology/network/vnic-rx-drops`](../../technology/network/vnic-rx-drops.md). One host only slow: the host or its uplinks are the cause → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md). Several port groups of the switch slow in the same window → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../distributed-switch/distributed-switch-slow.md). Before the hand-off to a child, look for what the slow VMs share. One VM stands out in step 5 → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). → step 10.
10. Traffic shaping (DistributedVirtualPortgroup). Average bandwidth, peak bandwidth and burst size, in both directions on a distributed switch. Throughput flat at the shaping average, with spare uplink capacity, points here. → step 11.
11. Network I/O Control version 3 (VirtualMachine). Each vNIC has shares, a reservation and a limit, and it controls transmit traffic only ([`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md)). The lower of the vNIC limit and the shaping average wins: a 200 Mbps limit under a 100 Mbps average gives 100 Mbps. Network I/O Control is off when Network Offloads compatibility is on. → step 12.
12. Teaming policy (DistributedVirtualPortgroup). The teaming policy of the port group and whether the uplinks are balanced ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 13.
13. MTU (DistributedVirtualPortgroup, HostSystem). MTU and jumbo frames end to end ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 14.
14. Security policy (DistributedVirtualPortgroup). Promiscuous Mode, MAC Address Changes and Forged Transmits ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 15.
15. vmnic drivers and firmware (HostSystem). The drivers and firmware of the vmnics of the hosts against the compatibility guide. A frame dropped by a congested top-of-rack switch is counted only in that switch: ask the network team. → step 16.
16. Events and tasks of known impact (DistributedVirtualPortgroup). Link down, an uplink failover, and a change of the port group or its policies. Each has a documented impact; read it against the time of the slowness. → step 17.
17. Catch-all events and tasks (DistributedVirtualPortgroup). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a switch upgrade, a port group reconfiguration. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 18.
18. Log (DistributedVirtualPortgroup). Search the vmkernel log of the hosts that run the VMs for link, driver and uplink lines in the window. A port group has no log of its own. The chance of a hit is low because slowness rarely leaves a log line. → step 19.
19. Known bug (DistributedVirtualPortgroup). Search Broadcom knowledge base articles for known bugs of the vmnic driver, the firmware and the ESXi build, with the symptom words. Nothing found in any step → the cause is outside the port group: the physical network. Say so.

## Order rationale
- The drops, the packet rate, the load of the VMs and the uplinks are the problem steps. Each reads one metric and the steps are independent.
- Alerts first among the causes, then the technology flows and the look for what the slow VMs share, before the hand-off to a child.
- Throttles come first among the settings: a limit explains throughput flat at a round number with spare uplinks. Teaming, MTU, security policy and the vmnic drivers follow.
- Catch-all events, the log and the knowledge base come last, the same for every object.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Drops at one vNIC, receive ring full | The Guest OS does not drain the ring | The vNIC receive drops flow. |
| Drops on the VMs of one host only | The host, its vmnic or its driver | The ESXi host flow. |
| One VM with throughput far above the others | A villain VM | The VM flow; set shares or a limit by policy. |
| Throughput flat at a round number, uplinks idle | Traffic shaping average or a vNIC limit | Raise the value, or remove the shaping. |
| vmnic transmit drops, throughput near the link speed | The uplink is full | Add uplinks or move traffic; check the teaming policy. |
| No vSphere counter drops, VMs still slow | A drop in the physical switch, or a path with a smaller MTU | The network team. |

## Misconceptions
- "The uplinks are idle, so the port group is not slow" → a traffic shaping average or a vNIC limit caps the bandwidth at any uplink load.
- "No dropped packets at the switch, so no VM drops packets" → the switch total hides one port; read per port and per vNIC.
- "Every received drop on a port group is a network fault" → a full receive ring in the VM is a Guest OS problem.
- "A team of four uplinks is one fast pipe" → except with IP hash, one vNIC uses one uplink at a time.

## Metadata
```yaml
id: vsphere/object-types/distributed-port-group/port-group-slow
retriever_guide: troubleshooting
up_front: 'The uplinks are idle, so the port group is not slow'
scope: vsphere
technology:
- network
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- DistributedVirtualPortgroup
steps:
- step: 1
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
  then: {done: 8}
- step: 2
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
  then: {done: 8}
- step: 3
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same group}
  then: {done: 8}
- step: 4
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets (switch, port and LAG)
  test: {compare: the sibling port groups of the switch}
  then: {done: 8}
- step: 5
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Network Throughput
  test: {compare: the other VMs on the port group}
  then: {done: 8}
- step: 6
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
  then: {done: 8}
- step: 7
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Throughput and Packets
  test: {compare: the link speed of the vmnic}
  then: {done: 8}
- step: 8
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the port group, its switch, its hosts and its VMs in the window
  object: DistributedVirtualPortgroup
  then: {otherwise: 9}
- step: 9
  phase: cause
  kind: handoff
  flow: vsphere/technology/network/vnic-rx-drops
  relationship: pg-esxi
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: pg-esxi}
  - {flow: vsphere/object-types/distributed-switch/distributed-switch-slow, relationship: pg-dvs}
  - {flow: vsphere/object-types/vm/troubleshooting/vm-slow, relationship: pg-vm}
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping
  expected: Disabled
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: setting
  object: VirtualMachine
  path: vNIC Network I/O Control shares, reservation and limit
  expected: Unlimited
  then: {otherwise: 12}
- step: 12
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Teaming and failover policy
  compare: the other port groups of the switch and the load of the uplinks
  then: {otherwise: 13}
- step: 13
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: MTU of the switch, the VMkernel adapters and the physical network
  compare: the MTU end to end
  then: {otherwise: 14}
- step: 14
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Security
  compare: the other port groups of the switch
  then: {otherwise: 15}
- step: 15
  phase: cause
  kind: setting
  object: HostSystem
  path: vmnic driver and firmware versions of each host
  compare: the compatibility guide and the other hosts
  then: {otherwise: 16}
- step: 16
  phase: cause
  kind: event
  object: DistributedVirtualPortgroup
  window: the slow window
  search: link down, uplink failover, port group or policy change
  then: {otherwise: 17}
- step: 17
  phase: closing
  kind: event
  object: DistributedVirtualPortgroup
  window: the slow window
  search: a change after a vCenter or ESXi update, a switch upgrade, a port group reconfiguration
  then: {otherwise: 18}
- step: 18
  phase: closing
  kind: log
  file: the vmkernel log of the hosts that run the VMs
  object: DistributedVirtualPortgroup
  keywords: link, driver and uplink lines, in the window
  unlikely: true
  then: {otherwise: 19}
- step: 19
  phase: closing
  kind: known-bug
  terms: vmnic driver, firmware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/architecture/object-relationships
- vsphere/architecture/provider-consumer
- vsphere/architecture/resource-controls
- vsphere/object-types/distributed-port-group/distributed-port-group-alerts
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/network/vnic-rx-drops
- vsphere/technology/network/concepts/network-characteristics
- vsphere/technology/network/concepts/netioc
- vsphere/technology/network/concepts/nic-teaming
- vsphere/technology/network/concepts/packet-drop-accounting
- vsphere/technology/network/metrics/distributed-switch/packets-dropped
- vsphere/technology/network/metrics/distributed-switch/packets
- vsphere/technology/network/metrics/virtual-motherboard/throughput
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/host/throughput
- vsphere/technology/network/configuration/network-configuration-review
- sp5-framework/performance/noisy-neighbour
- sp5-framework/performance/performance-level-1
- vsphere/object-types/distributed-switch/distributed-switch-slow
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: step 4 and the first misconception say that traffic shaping or a vNIC limit caps the bandwidth at any uplink load, and that throughput flat at a round number points to it. The cap and the lower value that wins are in resource-controls; the flat line is a reading with no vendor page. Traffic shaping (average, peak, burst, both directions, applied per port): vSphere 7.0 page https://docs.vmware.com/en/VMware-vSphere/7.0/com.vmware.vsphere.networking.doc/GUID-964F5A21-0B53-468A-8A05-B71AA91F8A31.html and the Broadcom API page https://developer.broadcom.com/xapis/vsan-management-api/latest/vim.dvs.DistributedVirtualPort.TrafficShapingPolicy.html. Internet only, to check against 9.1 (the shaping applies per port, not as a pool for the whole port group).'
- 'To check: step 3 reads sibling port groups of the same distributed switch as victims and villains, from the Level 1 arrow of the switch to the port group. The reading of drops with low load as a second victim has no vendor page. The hand-off to the distributed switch flow uses the arrow from the port group to the switch.'
- 'To check: the diagram of the author names Network I/O Control and ESXi Drivers and Firmware as loose boxes with no arrows. Steps 4 and 6 place them; no vendor page was used for where they sit in the order.'
- 'To check: the log file names of the closing log step (vmware.log, vmkernel, hostd, vobd, vpxd and the HA agent log) and the log sources of each object, against Broadcom TechDocs, section vSphere log files. No Agent E2 file names them yet; they are the usual files and have not been verified from a vendor page.'
status: draft
```

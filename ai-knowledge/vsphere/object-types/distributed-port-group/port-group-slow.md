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
  S1[1. Breadth: one VM, one host or all hosts] -->|one VM| E1[VM flow]
  S1 -->|one host| E2[ESXi host flow]
  S1 -->|all hosts| S2[2. Where the packets drop]
  S2 -.->|receive drops at one vNIC| T2[vNIC receive drops]
  S2 --> S3[3. The VMs that drive the load]
  S3 -.->|several port groups of the switch| E3d[Distributed switch flow]
  S3 --> S4[4. Throttles: traffic shaping and Network I/O Control]
  S4 --> S5[5. Uplinks and the physical network]
  S5 --> S6[6. Configuration: teaming, MTU, drivers and firmware]
  S6 --> S7[7. Known bug and log]
  S7 --> E7[Cause and action]
  click E1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
  click E2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click E3d "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  click T2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vnic-rx-drops.md" "vNIC receive drops" _blank
```

## Checks, in order
1. Breadth (DistributedVirtualPortgroup, VirtualMachine). Are the VMs of the port group slow in the same window, on every host that runs them? One VM → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). One host only → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), because the host or its uplinks are the cause. Every host → step 2.
2. Where the packets drop (DistributedVirtualPortgroup, VirtualMachine). Dropped packets per distributed port and per link aggregation group, transmit and receive, as a share of the packets of the same scope ([`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md), [`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md)). The counters are statistics level 3 and read through the API: no history at the default level. The switch total hides one port, so read per port and per vNIC. Each component counts its own drops ([`vsphere/technology/network/concepts/packet-drop-accounting`](../../technology/network/concepts/packet-drop-accounting.md)). Receive drops at one vNIC with the ring full are caused and fixed in the Guest OS → [`vsphere/technology/network/vnic-rx-drops`](../../technology/network/vnic-rx-drops.md). Transmit drops, or drops at many ports → step 3.
3. Load (DistributedVirtualPortgroup, VirtualMachine). The VMs with the highest throughput and packet rate on the port group in the window ([`vsphere/technology/network/metrics/virtual-motherboard/throughput`](../../technology/network/metrics/virtual-motherboard/throughput.md)): one villain VM can leave the others a fraction of the link ([`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network), and the network has no fixed upper limit per workload: the limit of each VM changes with the host, with the traffic of the other VMs and with the vMotion and storage traffic that share the uplinks ([`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit). The other port groups of the same distributed switch share its uplinks too: read their dropped packets and throughput in the same window ([`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md)). A sibling port group with high throughput is the villain and this port group the victim; a sibling with drops and low load is a second victim of the same uplinks, so the cause is below the port group, in step 5. Several port groups of the switch slow in the same window → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../distributed-switch/distributed-switch-slow.md). A VM that stands out → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md). → step 4.
4. Throttles (DistributedVirtualPortgroup, VirtualMachine). Traffic shaping on the port group: average bandwidth, peak bandwidth and burst size, in both directions on a distributed switch. Network I/O Control version 3 on the switch: each vNIC has shares, a reservation and a limit, and it controls transmit traffic only ([`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md)). The lower of the vNIC limit and the shaping average wins: a 200 Mbps limit under a 100 Mbps average gives 100 Mbps. Network I/O Control is off when Network Offloads compatibility is on. Throughput flat at the shaping average or at a vNIC limit, with spare uplink capacity, points here. → step 5.
5. Uplinks and the physical network (HostSystem). Per host that runs the VMs: vmnic dropped packets and throughput against the link speed; usage is receive plus transmit, so it can pass the link speed with full duplex ([`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md), [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md)). With every teaming algorithm except IP hash, a vNIC never gets more than one uplink's speed, and a team of four 10 GbE uplinks is four 10 Gb/s pipes ([`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md)). A frame dropped by a congested top-of-rack switch is counted only in that switch: ask the network team. → step 6.
6. Configuration (DistributedVirtualPortgroup, HostSystem). The teaming policy of the port group and whether the uplinks are balanced; MTU and jumbo frames end to end; security policy; the vmnic drivers and firmware of the hosts against the compatibility guide ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 7.
7. Known bug and log (DistributedVirtualPortgroup, HostSystem). The vCenter events of the window for the port group and the ESXi log of the hosts for link and driver lines. The chance of a hit is low because slowness rarely leaves a log line. Then Broadcom KB articles for the vmnic driver, firmware and ESXi build.

## Order rationale
- Breadth first: one VM or one host is not a port group problem, and the port group has no score to tell the two apart.
- Where the packets drop before load: a Guest OS receive ring has another owner than the uplinks.
- Load before throttles: a villain VM explains drops across the port group at once; a throttle explains a flat throughput line.
- Uplinks after the VMs: a drop in the physical switch shows in no vSphere counter.
- Configuration, then known bug and log: a setting that differs between hosts is cheaper to find than a bug.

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
  kind: handoff
  flow: vsphere/object-types/vm/troubleshooting/vm-slow
  relationship: pg-vm
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
    relationship: pg-esxi
  then: {every host: 2}
- step: 2
  kind: handoff
  flow: vsphere/technology/network/vnic-rx-drops
  relationship: pg-vm
  then: {otherwise: 3}
- step: 3
  kind: handoff
  flow: vsphere/object-types/vm/troubleshooting/vm-slow
  relationship: pg-vm
  handoffs:
  - flow: vsphere/object-types/distributed-switch/distributed-switch-slow
    relationship: pg-dvs
  then: {otherwise: 4}
- step: 4
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping; vNIC Network I/O Control limit
  expected: Disabled and unlimited
  then: {otherwise: 5}
- step: 5
  kind: setting
  object: HostSystem
  path: vmnic dropped packets and throughput against the link speed, on each host of the VMs
  compare: the link speed and the other hosts
  then: {otherwise: 6}
- step: 6
  kind: setting
  object: DistributedVirtualPortgroup
  path: Teaming policy, MTU, vmnic drivers and firmware
  compare: the compatibility guide and the other hosts
  then: {otherwise: 7}
- step: 7
  kind: event
  object: DistributedVirtualPortgroup
  window: the slow window
  search: link down, driver and firmware lines, port group changes
  then: {nothing found: end}
internal_derive:
- vsphere/architecture/object-relationships
- vsphere/architecture/provider-consumer
- vsphere/architecture/resource-controls
- vsphere/object-types/distributed-port-group/distributed-port-group-alerts
- vsphere/object-types/distributed-switch/distributed-switch-slow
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
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: step 4 and the first misconception say that traffic shaping or a vNIC limit caps the bandwidth at any uplink load, and that throughput flat at a round number points to it. The cap and the lower value that wins are in resource-controls; the flat line is a reading with no vendor page. Traffic shaping (average, peak, burst, both directions, applied per port): vSphere 7.0 page https://docs.vmware.com/en/VMware-vSphere/7.0/com.vmware.vsphere.networking.doc/GUID-964F5A21-0B53-468A-8A05-B71AA91F8A31.html and the Broadcom API page https://developer.broadcom.com/xapis/vsan-management-api/latest/vim.dvs.DistributedVirtualPort.TrafficShapingPolicy.html. Internet only, to check against 9.1 (the shaping applies per port, not as a pool for the whole port group).'
- 'To check: step 3 reads sibling port groups of the same distributed switch as victims and villains, from the Level 1 arrow of the switch to the port group. The reading of drops with low load as a second victim has no vendor page. The hand-off to the distributed switch flow uses the arrow from the port group to the switch.'
- 'To check: the diagram of the author names Network I/O Control and ESXi Drivers and Firmware as loose boxes with no arrows. Steps 4 and 6 place them; no vendor page was used for where they sit in the order.'
status: draft
```

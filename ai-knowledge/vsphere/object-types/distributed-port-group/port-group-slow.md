# Port group is slow

## Symptom
- The VMs of one distributed port group show dropped packets, slow transfers or timeouts, while the VMs of other port groups on the same hosts are fine. A port group has no performance score yet ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes), so a complaint, the dropped packets alert ([`vsphere/object-types/distributed-port-group/distributed-port-group-alerts`](distributed-port-group-alerts.md)) or a VM network row starts this flow.
- Dropped packets are the only network contention signal vSphere keeps for VM traffic: no network latency counter and no retransmit counter exist for a VM or a port ([`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md)).
- A port group spans the hosts of its VMs, and a VM can have vNICs on several port groups: VMs and port groups are many to many.
- A port group can be slow with the uplinks idle: traffic shaping on the port group and a limit on a vNIC cap the bandwidth at any load. The two controls and the lower one that wins are in [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
- Several port groups of one distributed switch are slow at the same time → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../distributed-switch/distributed-switch-slow.md).
- All the VMs of one host are slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).

## Flow
```mermaid
flowchart TD
  S1[1. Active alerts]
  subgraph Problem
    S2[2. Transmit drops per port]
    S3[3. Receive drops per port]
    S4[4. Drops per link aggregation group]
    S5[5. Packet rate]
    S6[6. Throughput of the top VMs]
    S7[7. vmnic dropped packets]
    S8[8. vmnic throughput]
  end
  S1 --> S2
  S1 --> S3
  S1 --> S4
  S1 --> S5
  S1 --> S6
  S1 --> S7
  S1 --> S8
  S2 & S3 & S4 & S5 & S6 & S7 & S8 --> S9[9. Technology flows and the neighbours]
  S9 --> H1[VM Network slow]
  S9 --> H2[ESXi host is slow]
  S9 --> H3[Distributed switch is slow]
  S9 --> H4[Users say the VM is slow]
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
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/troubleshooting/vm-slow.md" "Users say the VM is slow" _blank
```

## Checks, in order
Step 1 comes first. Do steps 2 to 8 in any order, because no step depends on another. Read all their results before you start step 9. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`.

1. Active alerts (DistributedVirtualPortgroup).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the port group, its switch, its hosts and its VMs.
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
   - Go to → step 2, → step 3, → step 4, → step 5, → step 6, → step 7 and → step 8.
2. Transmit drops per port (DistributedVirtualPortgroup).
   - Read the transmit drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope. See [`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md).
   - These counters are at statistics level 3 and are read through the API. At the default level there is no history.
   - Read the drops for each port and for each vNIC. Reason: the total of the switch hides one port.
   - Each component counts its own drops. See [`vsphere/technology/network/concepts/packet-drop-accounting`](../../technology/network/concepts/packet-drop-accounting.md).
   - After steps 2 to 8, go to → step 9.
3. Receive drops per port (DistributedVirtualPortgroup).
   - Read the receive drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.
   - If one vNIC has receive drops and its ring is full, the cause and the fix are in the Guest OS. Step 9 opens the flow for this case.
   - After steps 2 to 8, go to → step 9.
4. Drops per link aggregation group (DistributedVirtualPortgroup).
   - Read the transmit and receive drops of each link aggregation group in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.
   - After steps 2 to 8, go to → step 9.
5. Packet rate (DistributedVirtualPortgroup).
   - Read the packet rate of the port group in Distributed Switch Packets (switch, port and LAG). See [`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md).
   - Compare the packet rate in the slow period with the same hours of the days before.
   - After steps 2 to 8, go to → step 9.
6. Throughput of the top VMs (VirtualMachine).
   - Read VM Network Throughput. Find the VMs with the highest throughput on the port group in the slow period. See [`vsphere/technology/network/metrics/virtual-motherboard/throughput`](../../technology/network/metrics/virtual-motherboard/throughput.md).
   - Reason: one VM with very high traffic (a villain VM) can leave the other VMs a fraction of the link. See [`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network.
   - The network has no fixed upper limit for each workload. See [`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit.
   - After steps 2 to 8, go to → step 9.
7. vmnic dropped packets (HostSystem).
   - Read ESXi Network Packets Dropped for each vmnic, on each host that runs the VMs. See [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md). The limit is the row `HostSystem/ESXi Bad Network Packets`.
   - After steps 2 to 8, go to → step 9.
8. vmnic throughput (HostSystem).
   - Read ESXi Network Throughput and Packets for each vmnic. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md).
   - Usage is receive plus transmit, so it can be above the link speed on a full duplex link.
   - With every teaming algorithm except IP hash, a vNIC never gets more than the speed of one uplink. See [`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md).
   - After steps 2 to 8, go to → step 9.
9. Technology flows (DistributedVirtualPortgroup).
   - If one vNIC has receive drops and its ring is full, open the flow → [`vsphere/technology/network/vm-network-slow`](../../technology/network/vm-network-slow.md).
   - If only one host is slow, the host or its uplinks are the cause. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - If several port groups of the switch are slow in the same period, open the flow → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../distributed-switch/distributed-switch-slow.md).
   - Before you open the flow of one VM, find what the slow VMs share.
   - If one VM is much higher than the others in step 6, open the flow → [`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md).
   - Go to → step 10.
10. Traffic shaping (DistributedVirtualPortgroup).
   - Read the average bandwidth, the peak bandwidth and the burst size of the port group. A distributed switch has these settings for both directions.
   - If the throughput stays flat at the average bandwidth and the uplinks have spare capacity, traffic shaping is the probable cause.
   - Go to → step 11.
11. Network I/O Control version 3 (VirtualMachine).
   - Read the shares, the reservation and the limit of each vNIC. Network I/O Control controls only transmit traffic. See [`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md).
   - Compare the limit of the vNIC with the average bandwidth of the traffic shaping. The lower one applies. Example: a 200 Mbps limit with a 100 Mbps average gives 100 Mbps.
   - Read the Network Offloads compatibility setting. If it is on, Network I/O Control is off.
   - Go to → step 12.
12. Teaming policy (DistributedVirtualPortgroup).
   - Read the teaming policy of the port group. Find out if the uplinks are balanced. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - Go to → step 13.
13. MTU (DistributedVirtualPortgroup, HostSystem).
   - Read the MTU and the jumbo frame settings from end to end. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - Go to → step 14.
14. Security policy (DistributedVirtualPortgroup).
   - Read Promiscuous Mode, MAC Address Changes and Forged Transmits. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - Go to → step 15.
15. vmnic drivers and firmware (HostSystem).
   - Read the versions of the drivers and firmware of the vmnics on the hosts. Compare them with the compatibility guide.
   - Ask the network team for the drop counters of the top-of-rack switch. Reason: when that switch is congested and drops a frame, only that switch counts the drop.
   - Go to → step 16.
16. Events and tasks of known impact (DistributedVirtualPortgroup).
   - Search the events and tasks for a link that went down, an uplink failover, and a change of the port group or its policies.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance.
   - Go to → step 17.
17. Catch-all events and tasks (DistributedVirtualPortgroup).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a switch upgrade, a reconfiguration of the port group.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.
   - Go to → step 18.
18. Log (DistributedVirtualPortgroup).
   - A port group has no log of its own. Search the vmkernel log of the hosts that run the VMs for link, driver and uplink lines in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 19.
19. Known bug (DistributedVirtualPortgroup).
   - Search the Broadcom knowledge base for known bugs of the vmnic driver, the firmware and the ESXi build. Add the words of the complaint.
   - If no step found a cause, say that the cause is outside the port group: the physical network.

## Order rationale
- The active alerts come first: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
- The drops, the packet rate, the load of the VMs and the uplinks are the problem steps. Each reads one metric and the steps are independent.
- After the problem steps, the technology flows and the look for what the slow VMs share, before the hand-off to a child.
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
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the port group, its switch, its hosts and its VMs in the window
  object: DistributedVirtualPortgroup
  then: {transmit-drops: 2, receive-drops: 3, lag-drops: 4, packet-rate: 5, vm-throughput: 6, vmnic-drops: 7, vmnic-throughput: 8}
- step: 2
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
  then: {done: 9}
- step: 3
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
  then: {done: 9}
- step: 4
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same group}
  then: {done: 9}
- step: 5
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets (switch, port and LAG)
  test: {compare: the packet rate of this port group in the slow window against the same hours of the days before}
  then: {done: 9}
- step: 6
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Network Throughput
  test: {compare: the other VMs on the port group}
  then: {done: 9}
- step: 7
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
  then: {done: 9}
- step: 8
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Throughput and Packets
  test: {compare: the link speed of the vmnic}
  then: {done: 9}
- step: 9
  phase: cause
  kind: handoff
  flow: vsphere/technology/network/vm-network-slow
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
  compare: the teaming policy of the switch and the load of the uplinks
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
  compare: the security policy of the switch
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
- vsphere/technology/network/vm-network-slow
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
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: steps 10 and 11 and the first misconception say that traffic shaping or a vNIC limit caps the bandwidth at any uplink load, and that throughput flat at a round number points to it. The cap and the lower value that wins are in resource-controls; the flat line is a reading with no vendor page. Traffic shaping (average, peak, burst, both directions, applied per port): vSphere 7.0 page https://docs.vmware.com/en/VMware-vSphere/7.0/com.vmware.vsphere.networking.doc/GUID-964F5A21-0B53-468A-8A05-B71AA91F8A31.html and the Broadcom API page https://developer.broadcom.com/xapis/vsan-management-api/latest/vim.dvs.DistributedVirtualPort.TrafficShapingPolicy.html. Internet only, to check against 9.1 (the shaping applies per port, not as a pool for the whole port group).'
- 'To check: the reading of drops with low load as a second victim has no vendor page. The hand-off to the distributed switch flow uses the arrow from the port group to the switch.'
- 'To check: the diagram of the author names Network I/O Control and ESXi Drivers and Firmware as loose boxes with no arrows. Steps 11 and 15 place them; no vendor page was used for where they sit in the order.'
status: draft
```

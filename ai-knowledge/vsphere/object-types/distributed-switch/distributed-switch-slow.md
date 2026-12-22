# Distributed switch is slow

## Symptom
- The VMs of several port groups of one distributed switch show dropped packets, slow transfers or timeouts in the same window, or every port group of the switch does.
- A distributed switch has no performance score and no chart in the vSphere Client ([`sp5-framework/performance/performance-level-1`](../../../sp5-framework/performance/performance-level-1.md), section Boxes). Its packet counters exist at statistics level 3 and only through the API, at three scopes: the switch, each distributed port and each link aggregation group ([`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md)).
- Dropped packets are the only network contention signal vSphere keeps for VM traffic ([`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md)).
- A switch spans the hosts that joined it, and its port groups share the uplinks of those hosts. The switch holds the settings that every port group inherits: Network I/O Control, the version, the link aggregation groups, the MTU.
- One port group slow, the other port groups of the switch fine → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md).
- All the VMs of one host are slow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. Dropped packets of the switch]
    S2[2. Drops per port]
    S3[3. Drops per link aggregation group]
    S4[4. Multicast and broadcast share]
    S5[5. Throughput per port group]
    S6[6. Packet rate per port group]
    S7[7. vmnic dropped packets per host]
    S8[8. vmnic throughput per host]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 --> S9[9. Active alerts]
  S9 --> S10[10. Technology flows and the neighbours]
  S10 -.-> H1[Port group flow]
  S10 -.-> H2[ESXi host flow]
  S10 --> S11[11. Network I/O Control]
  S11 --> S12[12. Traffic shaping on the port groups]
  S12 --> S13[13. Version of the switch]
  S13 --> S14[14. MTU and jumbo frames]
  S14 --> S15[15. Link aggregation groups and LACP]
  S15 --> S16[16. Security policy of the port groups]
  S16 --> S17[17. Unused port groups]
  S17 --> S18[18. Events and tasks of known impact]
  S18 --> S19[19. Catch-all events and tasks]
  S19 --> S20[20. Log]
  S20 --> S21[21. Known bug]
  S21 --> END[Stop: the cause is outside the switch, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
```

## Checks, in order
Steps 1 to 8 are independent: read them in any order, then read every result before step 9. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. Dropped packets of the switch (VmwareDistributedVirtualSwitch). Read Distributed Switch Packets Dropped (switch, port and LAG). Dropped packets of the switch as a whole, as a share of its packets ([`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md)). The switch total can hide one port that drops a lot. → step 9.
2. Drops per port (VmwareDistributedVirtualSwitch). Read Distributed Switch Packets Dropped (switch, port and LAG). Dropped packets per distributed port, transmit and receive, as a share of the packets of the same scope. Drops that count only on the VMs of one host are a host problem. → step 9.
3. Drops per link aggregation group (VmwareDistributedVirtualSwitch). Read Distributed Switch Packets Dropped (switch, port and LAG). Dropped packets per link aggregation group, as a share of the packets of the same scope. → step 9.
4. Multicast and broadcast share (VmwareDistributedVirtualSwitch). Read Distributed Switch Packets (switch, port and LAG). The multicast and broadcast share of the packets ([`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md)): a high share explains receive drops and wasted CPU on every VM of the broadcast domain. → step 9.
5. Throughput per port group (VmwareDistributedVirtualSwitch). Read VM Network Throughput. Throughput per port group, from the distributed ports of its VMs, in the same window. A port group that carries most of the load is the villain, and the port groups that drop while it runs are the victims ([`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network). What a port group gets depends on the traffic of the others on the same uplinks, including the vMotion, vSAN and storage traffic of the hosts ([`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit). → step 9.
6. Packet rate per port group (VmwareDistributedVirtualSwitch). Read Distributed Switch Packets (switch, port and LAG). The packet rate per port group in the same window. → step 9.
7. vmnic dropped packets per host (HostSystem). Read ESXi Network Packets Dropped. The dropped packets of each vmnic, per host of the switch ([`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md)). Row `HostSystem/ESXi Bad Network Packets`. → step 9.
8. vmnic throughput per host (HostSystem). Read ESXi Network Throughput and Packets. The throughput of each vmnic against the link speed ([`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md)). Where the switch has link aggregation groups, the counters of each group show whether the traffic spreads over its uplinks ([`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md)). → step 9.
9. Active alerts (VmwareDistributedVirtualSwitch). The vCenter alarms and the VCF Operations alerts on the switch, its port groups and its hosts in the window. The platform has already drawn a conclusion; read it before the settings. → step 10.
10. Technology flows (VmwareDistributedVirtualSwitch). One port group stands out → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md). The VMs of one host only, or one host whose vmnic drops or runs full while the others do not → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md). Several port groups, or every port group: read what they share, the uplinks, in the steps below. → step 11.
11. Network I/O Control (VmwareDistributedVirtualSwitch). Version 3 allocates bandwidth at the level of the whole switch, with shares, a reservation and a limit per traffic type or per vNIC, and controls transmit traffic only ([`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md)). Check that it is on and at version 3: a switch upgraded from an older version may not have moved to version 3. Total reservations are limited to 75% of the capacity of the physical adapter. Limits are enforced even when the switch is not saturated, so throughput flat at a limit with spare uplink capacity points here. Shares of the traffic types that leave too little for the VM traffic point here as well. → step 12.
12. Traffic shaping (DistributedVirtualPortgroup). Traffic shaping on the port groups caps the bandwidth in both directions on a distributed switch ([`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md)). → step 13.
13. Version of the switch (VmwareDistributedVirtualSwitch). The version against the version of the hosts and of the vCenter ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 14.
14. MTU (VmwareDistributedVirtualSwitch). MTU and jumbo frames on the switch and end to end ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 15.
15. Link aggregation groups (VmwareDistributedVirtualSwitch). The groups and the LACP timeout ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). A setting that differs between the hosts of the switch is a finding. → step 16.
16. Security policy (DistributedVirtualPortgroup). Forged Transmits, Promiscuous Mode and MAC Address Changes on Reject ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 17.
17. Unused port groups (DistributedVirtualPortgroup). Port groups with no VM or adapter on them ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). → step 18.
18. Events and tasks of known impact (VmwareDistributedVirtualSwitch). A configuration push, a LACP flap, and an uplink loss. Each has a documented impact; read it against the time of the slowness. → step 19.
19. Catch-all events and tasks (VmwareDistributedVirtualSwitch). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a switch upgrade, a distributed port group created or removed. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 20.
20. Log (VmwareDistributedVirtualSwitch). Search the vCenter Server log for the configuration pushes of the switch and the vmkernel log of its hosts for link, LACP and driver lines in the window. A switch has no log of its own. The chance of a hit is low because slowness rarely leaves a log line. → step 21.
21. Known bug (VmwareDistributedVirtualSwitch). Search Broadcom knowledge base articles for known bugs of the switch version, the vmnic driver, the firmware and the ESXi build, with the symptom words. Nothing found in any step → the cause is outside the switch: the physical network. Say so.

## Order rationale
- The drops, the load of the port groups and the uplinks are the problem steps. Each reads one metric and the steps are independent.
- Alerts first among the causes, then the technology flows and the look for what the port groups share.
- Switch controls come first among the settings: Network I/O Control and traffic shaping explain throughput flat at a round number. The version, MTU, link aggregation groups, security policy and unused port groups follow.
- Catch-all events, the log and the knowledge base come last, the same for every object.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| One port group carries most of the throughput, the others drop | A villain port group | The port group flow; set shares or a limit by policy. |
| Throughput flat at a limit, uplinks with spare capacity | A Network I/O Control limit or a traffic shaping average | Raise the value, or remove it. |
| Network I/O Control off, or an older version, with non-VM traffic on the same uplinks | Mass vMotion or storage traffic takes the bandwidth | Turn on version 3 and set shares per traffic type. |
| High multicast or broadcast share, receive drops on many VMs | A noisy broadcast domain | Find the sender; review the VLAN design with the network team. |
| One host's vmnic drops or runs full | The host, its vmnic or its driver | The ESXi host flow. |
| Traffic not spread over the uplinks of a link aggregation group | A hash or an LACP problem | Check the group settings and the physical switch. |
| No vSphere counter drops, VMs still slow | A drop in the physical switch, or a path with a smaller MTU | The network team. |

## Misconceptions
- "The distributed switch has no chart, so it cannot be the cause" → its counters exist at statistics level 3 through the API, and its settings reach every port group.
- "The switch total shows no drops, so no port drops" → read per distributed port and per link aggregation group.
- "Network I/O Control limits the receive traffic too" → it controls transmit traffic only.
- "A switch upgraded to a new version uses Network I/O Control version 3" → an upgraded switch may stay on the older version.

## Metadata
```yaml
id: vsphere/object-types/distributed-switch/distributed-switch-slow
retriever_guide: troubleshooting
up_front: 'The distributed switch has no chart, so it cannot be the cause'
scope: vsphere
technology:
- network
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- VmwareDistributedVirtualSwitch
steps:
- step: 1
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the switch}
  then: {done: 9}
- step: 2
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
  then: {done: 9}
- step: 3
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same group}
  then: {done: 9}
- step: 4
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets (switch, port and LAG)
  test: {compare: the unicast packets of the switch}
  then: {done: 9}
- step: 5
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: VM Network Throughput
  test: {compare: the other port groups of the switch}
  then: {done: 9}
- step: 6
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets (switch, port and LAG)
  test: {compare: the other port groups of the switch}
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
  kind: alarm
  alarm: Alerts and alarms of the switch, its port groups and its hosts in the window
  object: VmwareDistributedVirtualSwitch
  then: {otherwise: 10}
- step: 10
  phase: cause
  kind: handoff
  flow: vsphere/object-types/distributed-port-group/port-group-slow
  relationship: dvs-pg
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: dvs-esxi}
  then: {otherwise: 11}
- step: 11
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Network I/O Control state, version, shares, reservations and limits
  expected: On, at version 3
  then: {otherwise: 12}
- step: 12
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping
  expected: Disabled
  then: {otherwise: 13}
- step: 13
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Switch version
  compare: the version of the hosts and of the vCenter
  then: {otherwise: 14}
- step: 14
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: MTU of the switch
  compare: the MTU end to end
  then: {otherwise: 15}
- step: 15
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: LAG configuration and LACP timeout
  compare: the other hosts of the switch
  then: {otherwise: 16}
- step: 16
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Security
  expected: Reject
  then: {otherwise: 17}
- step: 17
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port groups with no connected port
  expected: None
  then: {otherwise: 18}
- step: 18
  phase: cause
  kind: event
  object: VmwareDistributedVirtualSwitch
  window: the slow window
  search: configuration push, LACP flap, uplink loss
  then: {otherwise: 19}
- step: 19
  phase: closing
  kind: event
  object: VmwareDistributedVirtualSwitch
  window: the slow window
  search: a change after a vCenter or ESXi update, a switch upgrade, a distributed port group created or removed
  then: {otherwise: 20}
- step: 20
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the switch and the vmkernel log of its hosts
  object: VmwareDistributedVirtualSwitch
  keywords: distributed switch name, link, LACP and driver lines, in the window
  unlikely: true
  then: {otherwise: 21}
- step: 21
  phase: closing
  kind: known-bug
  terms: switch version, vmnic driver, firmware, ESXi build
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/object-types/distributed-switch/distributed-switch-alerts
- vsphere/object-types/esxi/esxi-alerts
- vsphere/technology/network/metrics/distributed-switch/packets-dropped
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/object-types/esxi/esxi-slow
- vsphere/technology/network/metrics/distributed-switch/packets
- vsphere/technology/network/concepts/netioc
- vsphere/technology/network/concepts/network-characteristics
- vsphere/technology/network/concepts/nic-teaming
- vsphere/technology/network/configuration/network-configuration-review
- vsphere/architecture/resource-controls
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/host/throughput
- sp5-framework/performance/noisy-neighbour
- sp5-framework/performance/performance-level-1
related:
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: step 5 reads the throughput of a port group from the distributed ports of its VMs, because vCenter keeps no counters on the port group. The reading of villains and victims comes from the Level 1 arrow of the switch to the port group; no vendor page was used.'
- 'To check: step 11 lists the review of the network configuration; the order of the checks has no vendor page.'
- 'To check: the log file names of the closing log step (vmware.log, vmkernel, hostd, vobd, vpxd and the HA agent log) and the log sources of each object, against Broadcom TechDocs, section vSphere log files. No Agent E2 file names them yet; they are the usual files and have not been verified from a vendor page.'
status: draft
```

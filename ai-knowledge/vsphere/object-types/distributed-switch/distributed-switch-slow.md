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
  subgraph Entry["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Problem["2. Problem"]
    S21["2.1 Dropped packets of the switch"]
    S22["2.2 Drops per port"]
    S23["2.3 Drops per link aggregation group"]
    S24["2.4 Multicast and broadcast share"]
    S25["2.5 Throughput per port group"]
    S26["2.6 Packet rate per port group"]
    S27["2.7 vmnic dropped packets per host"]
    S28["2.8 vmnic throughput per host"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Technology flows and the neighbours"]
    S32["3.2 Network I/O Control"]
    S33["3.3 Traffic shaping on the port groups"]
    S34["3.4 Version of the switch"]
    S35["3.5 MTU and jumbo frames"]
    S36["3.6 Link aggregation groups and LACP"]
    S37["3.7 Security policy of the port groups"]
    S38["3.8 Unused port groups"]
    S39["3.9 Events and tasks of known impact"]
  end
  subgraph Closing["4. Closing"]
    S41["4.1 Catch-all events and tasks"]
    S42["4.2 Log"]
    S43["4.3 Known bug"]
  end
  S21 ~~~ S24 ~~~ S27
  S22 ~~~ S25 ~~~ S28
  S23 ~~~ S26
  S31 ~~~ S34 ~~~ S37
  S32 ~~~ S35 ~~~ S38
  S33 ~~~ S36 ~~~ S39
  S11 ~~~ S21
  S27 ~~~ S31
  S28 ~~~ S32
  S37 ~~~ S41
  S38 ~~~ S42
  S39 ~~~ S43
  S31 -->|one port group| TA["Port group is slow"]
  S31 -->|one host| TB["ESXi host is slow"]
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`.

### 1. Alerts

1.1 Active alerts (VmwareDistributedVirtualSwitch).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the switch, its port groups and its hosts.
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.

### 2. Problem
Do this phase in every case.

2.1 Dropped packets of the switch (VmwareDistributedVirtualSwitch).
   - Read the dropped packets of the whole switch in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the switch. See [`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md).
   - The total of the switch can hide one port that drops many packets.

2.2 Drops per port (VmwareDistributedVirtualSwitch).
   - Read the transmit and receive drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.
   - If only the VMs of one host have drops, the problem is in that host.

2.3 Drops per link aggregation group (VmwareDistributedVirtualSwitch).
   - Read the drops of each link aggregation group in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.

2.4 Multicast and broadcast share (VmwareDistributedVirtualSwitch).
   - Read the packets in Distributed Switch Packets (switch, port and LAG). Calculate the share of the multicast and broadcast packets. See [`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md).
   - If the share is high, it explains receive drops and wasted CPU on every VM of the broadcast domain.

2.5 Throughput per port group (VmwareDistributedVirtualSwitch).
   - Read VM Network Throughput. Add the throughput of the distributed ports of the VMs, for each port group, in the slow period.
   - If one port group carries most of the load, that port group is the villain. The port groups that drop packets at the same time are the victims. See [`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network.
   - The throughput that a port group gets depends on the other traffic on the same uplinks. Include the vMotion, vSAN and storage traffic of the hosts. See [`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit.

2.6 Packet rate per port group (VmwareDistributedVirtualSwitch).
   - Read the packet rate of each port group in Distributed Switch Packets (switch, port and LAG), in the slow period.

2.7 vmnic dropped packets per host (HostSystem).
   - Read ESXi Network Packets Dropped for each vmnic, on each host of the switch. See [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md). The limit is the row `HostSystem/ESXi Bad Network Packets`.

2.8 vmnic throughput per host (HostSystem).
   - Read ESXi Network Throughput and Packets for each vmnic. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md).
   - If the switch has link aggregation groups, read the counters of each group. They show if the traffic spreads over the uplinks of the group. See [`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md).

### 3. Cause
Do this phase in every case. Read the results of phase 2 first.

3.1 Technology flows (VmwareDistributedVirtualSwitch).
   - If one port group is much worse than the others, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md).
   - If only the VMs of one host are slow, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - If the vmnic of one host drops packets or is full and the vmnics of the other hosts are not, open the same ESXi flow.
   - If several port groups or all port groups are slow, look for the cause in the switch and its uplinks. Reason: these port groups share the uplinks.

3.2 Network I/O Control (VmwareDistributedVirtualSwitch).
   - Make sure that Network I/O Control is on and at version 3. Reason: a switch that was upgraded from an older version can still be below version 3.
   - Read the shares, the reservation and the limit of each traffic type and each vNIC. Version 3 allocates the bandwidth for the whole switch and controls only transmit traffic. See [`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md).
   - The total of the reservations can be at most 75% of the capacity of the physical adapter.
   - If the throughput stays flat at a limit and the uplinks have spare capacity, the limit is the probable cause. Reason: a limit applies even when the switch is not saturated.
   - If the shares of the other traffic types leave too little for the VM traffic, the shares are the probable cause.

3.3 Traffic shaping (DistributedVirtualPortgroup).
   - Read the traffic shaping settings of the port groups. On a distributed switch, traffic shaping caps the bandwidth in both directions. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).

3.4 Version of the switch (VmwareDistributedVirtualSwitch).
   - Read the version of the switch. Compare it with the versions of the hosts and of the vCenter. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).

3.5 MTU (VmwareDistributedVirtualSwitch).
   - Read the MTU and the jumbo frame settings on the switch and from end to end. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).

3.6 Link aggregation groups (VmwareDistributedVirtualSwitch).
   - Read the link aggregation groups and the LACP timeout. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If a setting is different between the hosts of the switch, report the difference as a finding.

3.7 Security policy (DistributedVirtualPortgroup).
   - Make sure that Forged Transmits, Promiscuous Mode and MAC Address Changes are set to Reject. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).

3.8 Unused port groups (DistributedVirtualPortgroup).
   - Find the port groups that have no VM and no adapter. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).

3.9 Events and tasks of known impact (VmwareDistributedVirtualSwitch).
   - Search the events and tasks of the switch for a configuration push, a LACP flap and the loss of an uplink.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance.

### 4. Closing
Do this phase in every case.

4.1 Catch-all events and tasks (VmwareDistributedVirtualSwitch).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a switch upgrade, a distributed port group that was created or removed.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.

4.2 Log (VmwareDistributedVirtualSwitch).
   - A switch has no log of its own. Search the vCenter Server log for the configuration pushes of the switch in the slow period.
   - Search the vmkernel log of the hosts of the switch for link, LACP and driver lines in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.

4.3 Known bug (VmwareDistributedVirtualSwitch).
   - Search the Broadcom knowledge base for known bugs of the switch version, the vmnic driver, the firmware and the ESXi build. Add the words of the complaint.
   - If no step found a cause, say that the cause is outside the switch: the physical network.

## Order rationale
- The active alerts come first: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
- The drops, the load of the port groups and the uplinks are the problem steps. Each reads one metric and the steps are independent.
- After the problem steps, the technology flows and the look for what the port groups share.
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
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the switch, its port groups and its hosts in the window
  object: VmwareDistributedVirtualSwitch
- step: '2.1'
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the switch}
- step: '2.2'
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
- step: '2.3'
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same group}
- step: '2.4'
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets (switch, port and LAG)
  test: {compare: the unicast packets of the switch}
- step: '2.5'
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: VM Network Throughput
  test: {compare: the other port groups of the switch}
- step: '2.6'
  phase: problem
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets (switch, port and LAG)
  test: {compare: the other port groups of the switch}
- step: '2.7'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
- step: '2.8'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Throughput and Packets
  test: {compare: the link speed of the vmnic}
- step: '3.1'
  phase: cause
  kind: handoff
  flow: vsphere/object-types/distributed-port-group/port-group-slow
  relationship: dvs-pg
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: dvs-esxi}
- step: '3.2'
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Network I/O Control state, version, shares, reservations and limits
  expected: On, at version 3
- step: '3.3'
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping
  expected: Disabled
- step: '3.4'
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Switch version
  compare: the version of the hosts and of the vCenter
- step: '3.5'
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: MTU of the switch
  compare: the MTU end to end
- step: '3.6'
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: LAG configuration and LACP timeout
  compare: the other hosts of the switch
- step: '3.7'
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Security
  expected: Reject
- step: '3.8'
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port groups with no connected port
  expected: None
- step: '3.9'
  phase: cause
  kind: event
  object: VmwareDistributedVirtualSwitch
  window: the slow window
  search: configuration push, LACP flap, uplink loss
- step: '4.1'
  phase: closing
  kind: event
  object: VmwareDistributedVirtualSwitch
  window: the slow window
  search: a change after a vCenter or ESXi update, a switch upgrade, a distributed port group created or removed
- step: '4.2'
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the switch and the vmkernel log of its hosts
  object: VmwareDistributedVirtualSwitch
  keywords: distributed switch name, link, LACP and driver lines, in the window
  unlikely: true
- step: '4.3'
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
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: step 2.5 reads the throughput of a port group from the distributed ports of its VMs, because vCenter keeps no counters on the port group. The reading of villains and victims comes from the Level 1 arrow of the switch to the port group; no vendor page was used.'
- 'To check: step 3.2 lists the review of the network configuration; the order of the checks has no vendor page.'
status: draft
```

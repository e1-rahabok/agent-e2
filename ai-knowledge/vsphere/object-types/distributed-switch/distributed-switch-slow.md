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
  S1[1. Breadth: one port group, one host or several] -->|one port group| E1[Port group flow]
  S1 -->|one host| E2[ESXi host flow]
  S1 -->|several port groups| S2[2. Where the packets drop]
  S2 --> S3[3. The sibling port groups]
  S3 -->|a port group stands out| E1
  S3 --> S4[4. Switch controls: Network I/O Control and traffic shaping]
  S4 --> S5[5. Uplinks and hosts]
  S5 -->|one host stands out| E2
  S5 --> S6[6. Configuration of the switch]
  S6 --> S7[7. Known bug and log]
  S7 --> E7[Cause and action]
  click E1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click E2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
```

## Checks, in order
1. Breadth (VmwareDistributedVirtualSwitch, DistributedVirtualPortgroup). Which port groups of the switch are slow in the window, and on which hosts? One port group → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md). The VMs of one host only → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md). Several port groups, or every port group → step 2.
2. Where the packets drop (VmwareDistributedVirtualSwitch). Dropped packets of the switch as a whole, then per distributed port and per link aggregation group, transmit and receive, as a share of the packets of the same scope ([`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md)). The switch total can hide one port that drops a lot. Also read the multicast and broadcast share of the packets ([`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md)): a high share explains receive drops and wasted CPU on every VM of the broadcast domain. Drops that count only on the VMs of one host are a host problem. → step 3.
3. The sibling port groups (VmwareDistributedVirtualSwitch, DistributedVirtualPortgroup). Throughput and packet rate per port group, from the distributed ports of its VMs, in the same window. A port group that carries most of the load is the villain, and the port groups that drop while it runs are the victims ([`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network). The network has no fixed upper limit per workload: what a port group gets depends on the traffic of the others on the same uplinks, including the vMotion, vSAN and storage traffic of the hosts ([`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit). A port group that stands out → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md). → step 4.
4. Switch controls (VmwareDistributedVirtualSwitch). Network I/O Control version 3 allocates bandwidth at the level of the whole switch, with shares, a reservation and a limit per traffic type or per vNIC, and controls transmit traffic only ([`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md)). Check that it is on and at version 3: a switch upgraded from an older version may not have moved to version 3. Total reservations are limited to 75% of the capacity of the physical adapter. Limits are enforced even when the switch is not saturated, so throughput flat at a limit with spare uplink capacity points here. Shares of the traffic types that leave too little for the VM traffic point here as well. Traffic shaping on the port groups caps the bandwidth in both directions on a distributed switch ([`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md)). → step 5.
5. Uplinks and hosts (HostSystem). Per host of the switch: vmnic dropped packets and throughput against the link speed ([`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md), [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md)). Where the switch has link aggregation groups, the counters of each group show whether the traffic spreads over its uplinks ([`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md)). One host whose vmnic drops or runs full while the others do not → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md). A frame dropped by a congested top-of-rack switch is counted only in that switch: ask the network team. → step 6.
6. Configuration of the switch (VmwareDistributedVirtualSwitch). The version of the switch; Network I/O Control and its shares; MTU and jumbo frames on the switch and end to end; the link aggregation groups and the LACP timeout; the security policy of the port groups (Forged Transmits, Promiscuous Mode and MAC Address Changes on Reject); unused port groups ([`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md)). A setting that differs between the hosts of the switch is a finding. → step 7.
7. Known bug and log (VmwareDistributedVirtualSwitch, HostSystem). The vCenter events of the window for the switch and the ESXi log of its hosts for link, LACP and driver lines. The chance of a hit is low because slowness rarely leaves a log line. Then Broadcom KB articles for the switch version, the vmnic driver, the firmware and the ESXi build.

## Order rationale
- Breadth first: one port group or one host is not a switch problem, and the switch has no score to tell them apart.
- Drops before load: the scope of the drops (switch, port, link aggregation group) tells which of the next steps fits.
- Sibling port groups before the controls: a villain port group explains drops on its neighbours at once; a control explains a flat line.
- Controls before the hosts: a setting on the switch reaches every host of it, and costs one look.
- Configuration, then known bug and log: a setting that differs between the hosts is cheaper to find than a bug.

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
  kind: handoff
  flow: vsphere/object-types/distributed-port-group/port-group-slow
  relationship: dvs-pg
  handoffs:
  - flow: vsphere/object-types/esxi/esxi-slow
    relationship: dvs-esxi
  then: {several port groups: 2}
- step: 2
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Dropped packets and multicast and broadcast share, per switch, distributed port and link aggregation group
  compare: the packets of the same scope
  then: {otherwise: 3}
- step: 3
  kind: handoff
  flow: vsphere/object-types/distributed-port-group/port-group-slow
  relationship: dvs-pg
  then: {otherwise: 4}
- step: 4
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Network I/O Control version and shares, reservation and limit; port group traffic shaping
  expected: Version 3 on, no limit below the need
  then: {otherwise: 5}
- step: 5
  kind: handoff
  flow: vsphere/object-types/esxi/esxi-slow
  relationship: dvs-esxi
  then: {otherwise: 6}
- step: 6
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Version, MTU, link aggregation groups and LACP timeout, security policy
  compare: the other hosts of the switch and the physical switch
  then: {otherwise: 7}
- step: 7
  kind: event
  object: VmwareDistributedVirtualSwitch
  window: the slow window
  search: link down, LACP, driver and firmware lines, switch changes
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
- 'To check: step 3 reads the throughput of a port group from the distributed ports of its VMs, because vCenter keeps no counters on the port group. The reading of villains and victims comes from the Level 1 arrow of the switch to the port group; no vendor page was used.'
- 'To check: step 6 lists the review of the network configuration; the order of the checks has no vendor page.'
status: draft
```

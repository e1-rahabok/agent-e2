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
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Metrics["2. Metrics"]
    S21["2.1 Dropped packets of the switch"]
    S22["2.2 Drops per port"]
    S23["2.3 Drops per link aggregation group"]
    S24["2.4 Multicast and broadcast share"]
    S25["2.5 Throughput per port group"]
    S26["2.6 Packet rate per port group"]
    S27["2.7 vmnic dropped packets per host"]
    S28["2.8 vmnic throughput per host"]
    S29["2.9 Technology flows and the neighbours"]
  end
  subgraph Config["3. Configuration"]
    S31["3.1 Network I/O Control"]
    S32["3.2 Traffic shaping on the port groups"]
    S33["3.3 MTU and jumbo frames"]
    S34["3.4 Link aggregation groups and LACP"]
  end
  subgraph Events["4. Events, logs and known bugs"]
    S41["4.1 Events and tasks of known impact"]
    S42["4.2 Catch-all events and tasks"]
    S43["4.3 Log"]
    S44["4.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27 ~~~ S28 ~~~ S29 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S29 -->|one port group| TA(["Next object: Port group is slow"])
  S29 -->|one host| TB(["Next object: ESXi host is slow"])
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  class TA,TB detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Alerts

1.1 Active alerts (VmwareDistributedVirtualSwitch).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the switch, its port groups and its hosts.
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the switch.

### 2. Metrics
Do this phase in every case.

2.1 Dropped packets of the switch (VmwareDistributedVirtualSwitch).
   - Read the dropped packets of the whole switch in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the switch. See [`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md).
   - These counters are at statistics level 3 and are read through the API. If there is no history for the slow period, this is no finding. Advise the VMware admin to raise the level and to read them in the next slow period.
   - If the share is above 0, the switch drops packets. Do step 2.2 also when the share is 0, because the total can hide one port that drops many packets.

2.2 Drops per port (VmwareDistributedVirtualSwitch).
   - Read the transmit and receive drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.
   - Add the drops of the ports of each port group, to see which port groups drop.
   - If only the VMs of one host have drops, that host is the probable cause. Use step 2.9.
   - If one port group has most of the drops, use step 2.9 for that port group. If several port groups have drops, the switch or its uplinks are a possible cause.
   - If no port has drops, drops on the switch are not the cause.

2.3 Drops per link aggregation group (VmwareDistributedVirtualSwitch).
   - Read the drops of each link aggregation group in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.
   - If a group has drops, its uplinks are a possible cause. Use the result of steps 2.8 and 3.4. If the switch has no link aggregation group, this step does not apply.

2.4 Multicast and broadcast share (VmwareDistributedVirtualSwitch).
   - Read the packets in Distributed Switch Packets (switch, port and LAG). Calculate the share of the multicast and broadcast packets. See [`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md).
   - If the share is high, it explains receive drops and wasted CPU on every VM of the broadcast domain. Read the transmitted multicast and broadcast packets of the VMs. The VM with the most is a possible sender. The sender can also be a physical device, or a VM on another switch, so the reading is no proof. Report the VM, and advise the network team to find the sender in the VLAN and to review the VLAN design.
   - If the share is low, multicast and broadcast are not the cause. No source gives a limit for the share. Most traffic is unicast, so compare it with the same hours of the days before.

2.5 Throughput per port group (VmwareDistributedVirtualSwitch).
   - Read VM Network Throughput. Add the throughput of the distributed ports of the VMs, for each port group, in the slow period.
   - If one port group carries most of the load, that port group is the villain. The port groups that drop packets at the same time are the victims. See [`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network.
   - The throughput that a port group gets depends on the other traffic on the same uplinks. Include the vMotion, vSAN and storage traffic of the hosts. See [`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit.

2.6 Packet rate per port group (VmwareDistributedVirtualSwitch).
   - Read the packet rate of each port group in Distributed Switch Packets (switch, port and LAG), in the slow period.
   - Compare it with the same hours of the days before. If one port group is clearly higher, its load is a possible cause. Use step 2.9 for it.

2.7 vmnic dropped packets per host (HostSystem).
   - Read ESXi Network Packets Dropped for each vmnic, on each host of the switch. See [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md). The limit is the row `HostSystem/ESXi Bad Network Packets`.
   - If one host is above the limit, use step 2.9. If all the hosts are, the physical network is a possible cause. Ask the network team for the drop counters of the top-of-rack switch.

2.8 vmnic throughput per host (HostSystem).
   - Read ESXi Network Throughput and Packets for each vmnic. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md).
   - If the throughput of a vmnic is near the link speed, the uplink is full and is a possible cause. Advise the VMware admin to add uplinks or to move traffic.
   - If the switch has link aggregation groups, read the counters of each group. If the traffic does not spread over the uplinks of the group, a hash or an LACP problem is a possible cause: compare the settings of the group with the settings of the physical switch. See [`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md).

2.9 Technology flows (VmwareDistributedVirtualSwitch).
   - If one port group is much worse than the others, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](../distributed-port-group/port-group-slow.md).
   - If one port group carries most of the throughput and the others drop packets, open the same flow for it, and advise the VMware admin to set shares or a limit for it by policy.
   - If only the VMs of one host are slow, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - If the vmnic of one host drops packets or is full and the vmnics of the other hosts are not, open the same ESXi flow.
   - If several port groups or all port groups are slow, the cause is in the switch or its uplinks. The Configuration steps read their settings.

### 3. Configuration
Do this phase in every case. Read the results of section 2 first.

3.1 Network I/O Control (VmwareDistributedVirtualSwitch).
   - Read the state and the version of Network I/O Control. The expected state is on, at version 3.
   - If it is off or at an older version, other traffic uses the same uplinks as the VMs, and an uplink is full, mass vMotion or storage traffic is a possible cause. Advise the VMware admin to turn on version 3, and to set shares for each traffic type.
   - Read the shares, the reservation and the limit of each traffic type and each vNIC. Version 3 allocates the bandwidth for the whole switch and controls only transmit traffic. See [`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md).
   - If the throughput stays flat at a round number and the uplinks have spare capacity, compare that number with the limits. If a limit is equal to it, the limit is the probable cause. Advise the VMware admin to raise it, or to remove it.
   - If an uplink is full and the shares of the other traffic types leave too little for the VM traffic, the shares are the probable cause. Advise the VMware admin to raise the shares of the VM traffic.

3.2 Traffic shaping (DistributedVirtualPortgroup).
   - Read the traffic shaping settings of the port groups. On a distributed switch, traffic shaping caps the bandwidth in both directions. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - If the throughput stays flat at a round number, the uplinks have spare capacity and the average bandwidth is that number, advise the VMware admin to raise the average, or to remove the shaping.
   - If traffic shaping is off on all the port groups, it is not the cause.

3.3 MTU (VmwareDistributedVirtualSwitch).
   - Read the MTU and the jumbo frame settings on the switch and from end to end. For the traffic of a VM, the path starts at the MTU inside the Guest OS: read that too. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If no hop has an MTU smaller than the MTU of the sender, the MTU is not the cause. The sender is the Guest OS or a VMkernel port.
   - If one hop has a smaller MTU than the sender, it is a possible cause: that hop drops the large packets. Advise the network team to raise the physical path first, and then the VMware admin to raise the virtual switch.
   - To prove the path of a VM, ask the admin of the Guest OS to send a full-size ping that must not be fragmented, from the VM to the server it talks to. The payload is the MTU of the Guest OS minus 28 bytes. If a small ping passes and the full-size ping fails, a hop on the path of the VM has a smaller MTU.
   - To prove the path of a VMkernel port, ask the VMware admin for the test in [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md), section MTU test with vmkping. It tests only the VMkernel port. It proves nothing about the traffic of a VM, which can use another VLAN and another uplink.

3.4 Link aggregation groups (VmwareDistributedVirtualSwitch).
   - Read the link aggregation groups and the LACP timeout. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If a setting is different between the hosts of the switch, or from the physical switch, it is a possible cause. Advise the VMware admin and the network team to make the settings the same.
   - If all the settings are the same, the link aggregation group is not the cause.

### 4. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps.

4.1 Events and tasks of known impact (VmwareDistributedVirtualSwitch).
   - Search the events and tasks of the switch for a configuration push, a LACP flap and the loss of an uplink.
   - Compare the time of each event or task with the slow period. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If one is at the start of the slow period, it is a possible cause. Report it with its time and its documented remediation.

4.2 Catch-all events and tasks (VmwareDistributedVirtualSwitch).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a switch upgrade, a distributed port group that was created or removed.
   - If there is a change, report it and its time, for the VMware admin to interpret. Do not recommend a remediation for it.
   - If there is none, report that no change was found.

4.3 Log (VmwareDistributedVirtualSwitch).
   - A switch has no log of its own. Search the vCenter Server log for the configuration pushes of the switch in the slow period.
   - Search the vmkernel log of the hosts of the switch for link, LACP and driver lines in the slow period.
   - If there is an entry, report it and its time. If there is none, the log does not rule out a cause.

4.4 Known bug (VmwareDistributedVirtualSwitch).
   - Search the Broadcom knowledge base for known bugs of the switch version, the vmnic driver, the firmware and the ESXi build. Add the words of the complaint.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If no step found a cause, say that the cause is outside the switch: the physical network. If no vSphere counter shows drops and the VMs are still slow, a drop in the physical switch, or a path with a smaller MTU, is a possible cause. Ask the network team for the drop counters and the MTU of the path.

## Metadata
```yaml
id: vsphere/object-types/distributed-switch/distributed-switch-slow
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
- step: '2.9'
  phase: problem
  kind: handoff
  flow: vsphere/object-types/distributed-port-group/port-group-slow
  relationship: dvs-pg
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: dvs-esxi}
- step: '3.1'
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Network I/O Control state, version, shares, reservations and limits
  expected: On, at version 3
- step: '3.2'
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping
  expected: Disabled
- step: '3.3'
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: MTU of the switch
  compare: the MTU end to end
- step: '3.4'
  phase: cause
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: LAG configuration and LACP timeout
  compare: the other hosts of the switch
- step: '4.1'
  phase: cause
  kind: event
  object: VmwareDistributedVirtualSwitch
  window: the slow window
  search: configuration push, LACP flap, uplink loss
- step: '4.2'
  phase: closing
  kind: event
  object: VmwareDistributedVirtualSwitch
  window: the slow window
  search: a change after a vCenter or ESXi update, a switch upgrade, a distributed port group created or removed
- step: '4.3'
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the switch and the vmkernel log of its hosts
  object: VmwareDistributedVirtualSwitch
  keywords: distributed switch name, link, LACP and driver lines, in the window
  unlikely: true
- step: '4.4'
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
- vsphere/object-types/distributed-switch/distributed-switch-performance-health-check
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: step 2.5 reads the throughput of a port group from the distributed ports of its VMs, because vCenter keeps no counters on the port group. The reading of villains and victims comes from the Level 1 arrow of the switch to the port group; no vendor page was used.'
- 'To check: step 3.2 lists the review of the network configuration; the order of the checks has no vendor page.'
status: draft
```

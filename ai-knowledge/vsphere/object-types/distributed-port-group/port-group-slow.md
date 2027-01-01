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
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Metrics["2. Metrics"]
    S21["2.1 Transmit drops per port"]
    S22["2.2 Receive drops per port"]
    S23["2.3 Drops per link aggregation group"]
    S24["2.4 Packet rate"]
    S25["2.5 Throughput of the top VMs"]
    S26["2.6 vmnic dropped packets"]
    S27["2.7 vmnic throughput"]
    S28["2.8 Technology flows and the neighbours"]
  end
  subgraph Scope["3. Scope"]
    S31["3.1 Am I alone?"]
  end
  subgraph Config["4. Configuration"]
    S41["4.1 Traffic shaping"]
    S42["4.2 Network I/O Control limits of the vNICs"]
    S43["4.3 Teaming policy"]
    S44["4.4 MTU and jumbo frames"]
    S45["4.5 vmnic drivers and firmware"]
  end
  subgraph Events["5. Events, logs and known bugs"]
    S51["5.1 Events and tasks of known impact"]
    S52["5.2 Catch-all events and tasks"]
    S53["5.3 Log"]
    S54["5.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26 ~~~ S27 ~~~ S28 ~~~ S31 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44 ~~~ S45 ~~~ S51 ~~~ S52 ~~~ S53 ~~~ S54
  S31 -->|several port groups of the switch drop| TC(["Next object: Distributed switch is slow"])
  S28 -->|receive drops, ring full| TA(["Next object: VM Network slow"])
  S28 -->|one host| TB(["Next object: ESXi host is slow"])
  S28 -->|one VM much higher| TD(["Next object: Users say the VM is slow"])
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  click TD "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/vm/vm-slow.md" "Users say the VM is slow" _blank
  class TA,TB,TC,TD detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. The limits of the metrics are the `kpi` rows of `catalog/thresholds-performance`. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Alerts

1.1 Active alerts (DistributedVirtualPortgroup).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the port group, its switch, its hosts and its VMs.
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the port group.

### 2. Metrics
Do this phase in every case.

2.1 Transmit drops per port (DistributedVirtualPortgroup).
   - Read the transmit drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope. See [`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md).
   - These counters are at statistics level 3 and are read through the API. If there is no history for the slow period, this is no finding. Advise the VMware admin to raise the level and to read them in the next slow period.
   - If a port has drops, it is a possible cause: do step 3.1. If no port has drops, transmit drops are not the cause.
   - Read the drops of each vNIC too, because each component counts its own drops. See [`vsphere/technology/network/concepts/packet-drop-accounting`](../../technology/network/concepts/packet-drop-accounting.md).

2.2 Receive drops per port (DistributedVirtualPortgroup).
   - Read the receive drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.
   - If one vNIC has receive drops and its ring is full, the cause and the fix are in the Guest OS. Use step 2.8.
   - If many ports have receive drops, they share a cause: do step 3.1.

2.3 Drops per link aggregation group (DistributedVirtualPortgroup).
   - Read the transmit and receive drops of each link aggregation group in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same scope.
   - If a group has drops, its uplinks are a possible cause. Use the result of steps 2.6 and 2.7. If the port group uses no link aggregation group, this step does not apply.

2.4 Packet rate (DistributedVirtualPortgroup).
   - Read the packet rate of the port group in Distributed Switch Packets (switch, port and LAG). See [`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md).
   - Compare the packet rate in the slow period with the same hours of the days before.
   - If the rate is clearly higher, the load is a possible cause: read the top VMs in step 2.5. If it is the same, a higher load is not the cause. No source gives a limit for the packet rate.

2.5 Throughput of the top VMs (VirtualMachine).
   - Read VM Network Throughput. List the VMs with the highest throughput on the port group in the slow period. See [`vsphere/technology/network/metrics/virtual-motherboard/throughput`](../../technology/network/metrics/virtual-motherboard/throughput.md).
   - See [`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network.
   - If one VM is far above the others, it is a possible villain. Use step 2.8. Do not name a throughput limit for one workload, because the network has none. See [`vsphere/technology/network/concepts/network-characteristics`](../../technology/network/concepts/network-characteristics.md), section No fixed upper limit.

2.6 vmnic dropped packets (HostSystem).
   - Read ESXi Network Packets Dropped for each vmnic, on each host that runs the VMs. See [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md). The limit is the row `HostSystem/ESXi Bad Network Packets`.
   - If the vmnics of one host are above the limit, that host or its uplinks are a possible cause: use step 2.8. If the vmnics of all the hosts are, the physical network is a possible cause. Ask the network team for the drop counters of the top-of-rack switch.

2.7 vmnic throughput (HostSystem).
   - Read ESXi Network Throughput and Packets for each vmnic. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md).
   - Compare each direction alone with the link speed. Usage is receive plus transmit, so it can be above the link speed.
   - If a vmnic has transmit drops and its throughput is near the link speed, the uplink is full. Advise the VMware admin to add uplinks or move traffic. Read the teaming policy too (step 4.3).
   - If one vNIC stays at the speed of one uplink, the teaming is the limit: with every algorithm except IP hash, a vNIC uses one uplink. See [`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md).

2.8 Technology flows (DistributedVirtualPortgroup).
   - If one vNIC has receive drops and its ring is full, open the flow → [`vsphere/technology/network/vm-network-slow`](../../technology/network/vm-network-slow.md).
   - If only one host is slow, the host or its uplinks are the cause. Open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - Before you open the flow of one VM, read the host and the resource pool of each slow VM. If most of them have the same one, open the flow of that object first.
   - If one VM is much higher than the others in step 2.5, open the flow → [`vsphere/object-types/vm/vm-slow`](../vm/vm-slow.md). Advise the VMware admin to set shares or a limit for it by policy.

### 3. Scope
Do this phase in every case. Read the results of section 2 first.

3.1 Am I alone? (DistributedVirtualPortgroup).
   - Do this step only when step 2.1, 2.2 or 2.3 shows drops.
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../sp5-framework/performance/am-i-alone.md).
   - Read the same drops on the other port groups of the same distributed switch, over the same period, in Distributed Switch Packets Dropped (switch, port and LAG).
   - A group, most port groups, or an outlier: → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../distributed-switch/distributed-switch-slow.md), the Distributed switch is slow flow.
   - Own cause: the Configuration steps read the settings of this port group. The steps below still run in every case: this step chooses only the hand-off.

### 4. Configuration
Do this phase in every case.

4.1 Traffic shaping (DistributedVirtualPortgroup).
   - Read the average bandwidth, the peak bandwidth and the burst size of the port group. A distributed switch has these settings for both directions.
   - If the throughput stays flat at a round number and the uplinks have spare capacity, compare that number with the average bandwidth. If they are equal, traffic shaping is the probable cause. Advise the VMware admin to raise the value, or to remove the shaping.
   - If traffic shaping is off, it is not the cause.

4.2 Network I/O Control version 3 (VirtualMachine).
   - Read the Network Offloads compatibility setting first. If it is on, Network I/O Control is off. Its shares, reservations and limits are not the cause, and nothing protects the port group from its neighbours.
   - If the setting is on and an uplink is full (step 2.7), the setting is a possible cause. Advise the VMware admin to review the setting.
   - If the setting is off, read the shares, the reservation and the limit of each vNIC. Network I/O Control controls only transmit traffic. See [`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md).
   - Compare the limit of the vNIC with the average bandwidth of the traffic shaping. The lower one applies.
   - If the throughput stays flat at a round number, the uplinks are idle and the limit of the vNIC is that number, advise the VMware admin to raise the limit.

4.3 Teaming policy (DistributedVirtualPortgroup).
   - Read the teaming policy of the port group. Compare the throughput of the uplinks of each host. If one uplink is full and the others are idle, the teaming policy is a possible cause. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - For this case, advise the VMware admin to use Route based on physical NIC load, which moves a port when an uplink is busy. It does not give one vNIC more than one uplink.
   - If the policy is Route based on IP hash, or the port group uses a link aggregation group, do not advise a change of the policy alone. The ports of the physical switch form an EtherChannel, and a mix of the two disrupts the network. Advise the VMware admin and the network team to change both sides in the same planned window.

4.4 MTU (DistributedVirtualPortgroup, HostSystem).
   - Read the MTU and the jumbo frame settings from end to end. For the traffic of a VM, the path starts at the MTU inside the Guest OS: read that too. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If no hop has an MTU smaller than the MTU of the sender, the MTU is not the cause. The sender is the Guest OS or a VMkernel port.
   - If one hop has a smaller MTU than the sender, it is a possible cause: that hop drops the large packets. Advise the network team to raise the physical path first, and then the VMware admin to raise the virtual switch.
   - To prove the path of a VM, ask the admin of the Guest OS to send a full-size ping that must not be fragmented, from the VM to the server it talks to. The payload is the MTU of the Guest OS minus 28 bytes. If a small ping passes and the full-size ping fails, a hop on the path of the VM has a smaller MTU.
   - To prove the path of a VMkernel port, ask the VMware admin for the test in [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md), section MTU test with vmkping. It tests only the VMkernel port. It proves nothing about the traffic of a VM, which can use another VLAN and another uplink.

4.5 vmnic drivers and firmware (HostSystem).
   - Read the versions of the drivers and firmware of the vmnics on the hosts. Compare them with the compatibility guide.
   - If a version is not in the guide, report it as a gap to close, and advise the VMware admin to install the version that the guide lists. If the slow hosts have a version that the other hosts do not have, the version is a possible cause.
   - Ask the network team for the drop counters of the top-of-rack switch and the MTU of the path, also when no vSphere counter shows drops. If the switch shows drops, the physical network is a possible cause. If it shows none in the slow period, drops in that switch are not the cause.

### 5. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps.

5.1 Events and tasks of known impact (DistributedVirtualPortgroup).
   - Search the events and tasks for a link that went down, an uplink failover, and a change of the port group or its policies.
   - Compare the time of each event or task with the slow period. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If one is at the start of the slow period, it is a possible cause. Report it with its time and its documented remediation.

5.2 Catch-all events and tasks (DistributedVirtualPortgroup).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a switch upgrade, a reconfiguration of the port group.
   - If there is a change, report it and its time, for the VMware admin to interpret. Do not recommend a remediation for it.
   - If there is none, report that no change was found.

5.3 Log (DistributedVirtualPortgroup).
   - A port group has no log of its own. Search the vmkernel log of the hosts that run the VMs for link, driver and uplink lines in the slow period.
   - If there is an entry, report it and its time. If there is none, the log does not rule out a cause.

5.4 Known bug (DistributedVirtualPortgroup).
   - Search the Broadcom knowledge base for known bugs of the vmnic driver, the firmware and the ESXi build. Add the words of the complaint.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If no step found a cause, say that the cause is outside the port group: the physical network.

## Metadata
```yaml
id: vsphere/object-types/distributed-port-group/port-group-slow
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
- DistributedVirtualPortgroup
steps:
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the port group, its switch, its hosts and its VMs in the window
  object: DistributedVirtualPortgroup
- step: '2.1'
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
- step: '2.2'
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same port}
- step: '2.3'
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test: {compare: the packets of the same group}
- step: '2.4'
  phase: problem
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets (switch, port and LAG)
  test: {compare: the packet rate of this port group in the slow window against the same hours of the days before}
- step: '2.5'
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Network Throughput
  test: {compare: the other VMs on the port group}
- step: '2.6'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
- step: '2.7'
  phase: problem
  kind: metric
  object: HostSystem
  metric: ESXi Network Throughput and Packets
  test: {compare: the link speed of the vmnic}
- step: '2.8'
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/vm-network-slow
  relationship: pg-vm
  handoffs:
  - {flow: vsphere/object-types/esxi/esxi-slow, relationship: pg-esxi}
  - {flow: vsphere/object-types/vm/vm-slow, relationship: pg-vm}
- step: '3.1'
  phase: cause
  kind: siblings
  object: DistributedVirtualPortgroup
  counters: Distributed Switch Packets Dropped (switch, port and LAG)
  siblings: the other port groups of the same distributed switch
  handoffs:
  - {flow: vsphere/object-types/distributed-switch/distributed-switch-slow, relationship: pg-dvs}
- step: '4.1'
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping
  expected: Disabled
- step: '4.2'
  phase: cause
  kind: setting
  object: VirtualMachine
  path: vNIC Network I/O Control shares, reservation and limit
  expected: Unlimited
- step: '4.3'
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: Teaming and failover policy
  compare: the teaming policy of the switch and the load of the uplinks
- step: '4.4'
  phase: cause
  kind: setting
  object: DistributedVirtualPortgroup
  path: MTU of the Guest OS, the switch, the VMkernel adapters and the physical network
  compare: the MTU end to end
- step: '4.5'
  phase: cause
  kind: setting
  object: HostSystem
  path: vmnic driver and firmware versions of each host
  compare: the compatibility guide and the other hosts
- step: '5.1'
  phase: cause
  kind: event
  object: DistributedVirtualPortgroup
  window: the slow window
  search: link down, uplink failover, port group or policy change
- step: '5.2'
  phase: closing
  kind: event
  object: DistributedVirtualPortgroup
  window: the slow window
  search: a change after a vCenter or ESXi update, a switch upgrade, a port group reconfiguration
- step: '5.3'
  phase: closing
  kind: log
  file: the vmkernel log of the hosts that run the VMs
  object: DistributedVirtualPortgroup
  keywords: link, driver and uplink lines, in the window
  unlikely: true
- step: '5.4'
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
- vsphere/object-types/vm/vm-slow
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
- vsphere/object-types/distributed-port-group/port-group-performance-health-check
source:
  document: Knowledge base
corrections: []
review_notes:
- 'To check: steps 3.2 and 3.3 and the first misconception say that traffic shaping or a vNIC limit caps the bandwidth at any uplink load, and that throughput flat at a round number points to it. The cap and the lower value that wins are in resource-controls; the flat line is a reading with no vendor page. Traffic shaping (average, peak, burst, both directions, applied per port): vSphere 7.0 page https://docs.vmware.com/en/VMware-vSphere/7.0/com.vmware.vsphere.networking.doc/GUID-964F5A21-0B53-468A-8A05-B71AA91F8A31.html and the Broadcom API page https://developer.broadcom.com/xapis/vsan-management-api/latest/vim.dvs.DistributedVirtualPort.TrafficShapingPolicy.html. Internet only, to check against 9.1 (the shaping applies per port, not as a pool for the whole port group).'
- 'To check: the reading of drops with low load as a second victim has no vendor page. The hand-off to the distributed switch flow uses the arrow from the port group to the switch.'
- 'To check: the diagram of the author names Network I/O Control and ESXi Drivers and Firmware as loose boxes with no arrows. Steps 3.3 and 3.6 place them; no vendor page was used for where they sit in the order.'
status: draft
```

# Distributed switch: performance health check

## Purpose
- Prevents slowness of one distributed switch. No user complains and no problem is known. The check looks for what can make it slow later.
- It covers performance only. Agent E2 has no health check of the other pillars for this object yet, so say that they were not checked.
- If users report slowness, do not start here. Open [`vsphere/object-types/distributed-switch/distributed-switch-slow`](distributed-switch-slow.md), which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 Drops per port"]
    S13["1.3 Drops per link aggregation group"]
    S14["1.4 vmnic dropped packets"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of multicast and broadcast"]
    S22["2.2 Trend per port group"]
    S23["2.3 Trend of the uplink load"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 Network I/O Control"]
    S32["3.2 Traffic shaping"]
    S33["3.3 Version of the switch"]
    S34["3.4 MTU"]
    S35["3.5 Link aggregation groups"]
    S36["3.6 Security policy"]
    S37["3.7 Unused port groups"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S37 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T(["Details: Distributed switch is slow"])
  S12 -->|drops| T(["Details: Distributed switch is slow"])
  S13 -->|drops| T(["Details: Distributed switch is slow"])
  S14 -->|above its row| T(["Details: Distributed switch is slow"])
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  class T detail
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Report in this order: the problem and what the slow flow found, the early signs, the settings, then the tasks, events, logs and known bugs. Say that the object is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked. If the findings are all on one port group, do the performance health check of that port group. If they are all on one host, do the one of that host.

### 1. Rule out a problem
If a step finds a problem, open the distributed switch slow flow once. Then do phases 2 to 4 of this flow. This object has no performance score, so the readings below stand in its place.

1.1 Active alerts (VmwareDistributedVirtualSwitch).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the switch, its port groups and its hosts.
   - If an alert is about performance, open the flow → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](distributed-switch-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 Drops per port (VmwareDistributedVirtualSwitch).
   - Read the transmit drops and the receive drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same port. See [`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md).
   - These counters are at statistics level 3 and are read through the API. If they were not collected, say that the drops are not known, and do not report the object as free of drops.
   - If a port drops transmit packets, open the flow → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](distributed-switch-slow.md).
   - If a port has only receive drops, confirm them first. See [`vsphere/technology/network/concepts/packet-drop-accounting`](../../technology/network/concepts/packet-drop-accounting.md). If they are confirmed, open the same flow.

1.3 Drops per link aggregation group (VmwareDistributedVirtualSwitch).
   - Read the drops of each link aggregation group in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same group.
   - If a group drops packets, open the flow → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](distributed-switch-slow.md).

1.4 vmnic dropped packets (HostSystem).
   - Read ESXi Network Packets Dropped for each vmnic, on each host of the switch. The limit is the row `HostSystem/ESXi Bad Network Packets`. See [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md).
   - If it is above the first level of its row, open the flow → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](distributed-switch-slow.md).

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit. Read the signs before the settings.

2.1 Trend of multicast and broadcast (VmwareDistributedVirtualSwitch).
   - Read the packets in Distributed Switch Packets (switch, port and LAG). Calculate the share of the multicast and broadcast packets, now and over a longer period. See [`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md).
   - If the share keeps rising, it is an early sign.

2.2 Trend per port group (VmwareDistributedVirtualSwitch).
   - Read VM Network Throughput. Add the throughput of the VMs, for each port group, now and over a longer period.
   - If one port group takes a growing share of the load, it is an early sign. See [`sp5-framework/performance/noisy-neighbour`](../../../sp5-framework/performance/noisy-neighbour.md), section Network.

2.3 Trend of the uplink load (HostSystem).
   - Read ESXi Network Throughput and Packets for each vmnic, on each host of the switch, now and over a longer period. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md).
   - If the throughput keeps rising toward the link speed, it is an early sign.
   - Usage is receive plus transmit, so it can be above the link speed on a full duplex link. Compare each direction.

### 3. Settings
Do this phase in every case. Each step asks if the setting can cause slowness when the load grows. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded. If there is no problem now, give the advice as a normal planned change, and do not call the setting a cause.

3.1 Network I/O Control (VmwareDistributedVirtualSwitch).
   - Read the state and the version of Network I/O Control, and the shares, the reservation and the limit of each traffic type. See [`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md).
   - If it is off or below version 3, it is a finding. A switch that was upgraded from an older version can still be below version 3. Advise the VMware admin to turn on version 3, and to set shares for each traffic type.
   - If a traffic type has a limit with no recorded reason, it is a finding. Advise the VMware admin to remove it, and to use shares.

3.2 Traffic shaping (DistributedVirtualPortgroup).
   - Read the traffic shaping settings of the port groups. See [`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md).
   - If it is on with no recorded reason, it is a finding. Advise the VMware admin to remove the shaping, or to raise the values.

3.3 Version of the switch (VmwareDistributedVirtualSwitch).
   - Read the version of the switch. Compare it with the versions of the hosts and of the vCenter. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If it is behind, it is a finding. Advise the VMware admin to plan the upgrade. See [`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md).

3.4 MTU (VmwareDistributedVirtualSwitch).
   - Read the MTU and the jumbo frame settings on the switch and from end to end. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If one hop has a smaller MTU, it is a finding. Advise the network team to raise the physical path first, and then the VMware admin to raise the virtual switch.

3.5 Link aggregation groups (VmwareDistributedVirtualSwitch).
   - Read the link aggregation groups and the LACP timeout. See [`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md).
   - If a setting differs between the hosts of the switch, it is a finding. Advise the VMware admin and the network team to make the settings the same.

3.6 Security policy (DistributedVirtualPortgroup).
   - Read Forged Transmits, Promiscuous Mode and MAC Address Changes of each port group. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If one of them is not Reject and has no recorded reason, it is a finding. Advise the VMware admin to set it to Reject. No knowledge file names it as a cause of slowness, so the slow flow does not read it.

3.7 Unused port groups (DistributedVirtualPortgroup).
   - Read the number of VMs and adapters on each port group. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If a port group has none, it is a finding. It slows nothing today, so the switch slow flow does not read it. Advise the VMware admin to ask its owner, and then to remove it.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. A switch has no log of its own. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (VmwareDistributedVirtualSwitch).
   - Search the vCenter tasks of the switch for a change: a reconfiguration, an upgrade, a port group that was created or removed, a host that was added or removed.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (VmwareDistributedVirtualSwitch).
   - Search the vCenter events of the switch and its hosts for a LACP flap, the loss of an uplink, and a configuration push.
   - If there was a LACP flap or an uplink was lost, it is a finding, also when the switch recovered. If a configuration push failed, it is a finding. If it repeats, report how often.

4.3 Logs (VmwareDistributedVirtualSwitch).
   - Search the vCenter Server log for the configuration pushes of the switch. Search the vmkernel log of its hosts for link, LACP and driver lines. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, or no search result is given, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (VmwareDistributedVirtualSwitch).
   - Search the Broadcom knowledge base for performance bugs of the switch version, the vmnic driver, the firmware and the ESXi build.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Misconceptions
- "The switch total is clean, so every port is" → the total can hide one port that drops many packets.
- "Network I/O Control was turned on years ago" → a switch that was upgraded can still be below version 3.
- "An unused port group is harmless" → nobody watches it, and it is still a path into the network.

## Metadata
```yaml
id: vsphere/object-types/distributed-switch/distributed-switch-performance-health-check
retriever_guide: health-check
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
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the switch, its port groups and its hosts
  object: VmwareDistributedVirtualSwitch
  handoffs:
  - flow: vsphere/object-types/distributed-switch/distributed-switch-slow
- step: '1.2'
  phase: rule-out
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test:
    compare: the packets of the same port
  handoffs:
  - flow: vsphere/object-types/distributed-switch/distributed-switch-slow
- step: '1.3'
  phase: rule-out
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test:
    compare: the packets of the same group
  handoffs:
  - flow: vsphere/object-types/distributed-switch/distributed-switch-slow
- step: '1.4'
  phase: rule-out
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
  handoffs:
  - flow: vsphere/object-types/distributed-switch/distributed-switch-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: Distributed Switch Packets (switch, port and LAG)
  test:
    compare: the unicast packets of the switch, now and over a longer period
- step: '2.2'
  phase: early-sign
  kind: metric
  object: VmwareDistributedVirtualSwitch
  metric: VM Network Throughput
  test:
    compare: the other port groups of the switch, now and over a longer period
- step: '2.3'
  phase: early-sign
  kind: metric
  object: HostSystem
  metric: ESXi Network Throughput and Packets
  test:
    compare: the link speed of the vmnic, now and over a longer period
- step: '3.1'
  phase: setting
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Network I/O Control state, version, shares, reservations and limits
  expected: On, at version 3
- step: '3.2'
  phase: setting
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping
  expected: Disabled
- step: '3.3'
  phase: setting
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: Switch version
  compare: the version of the hosts and of the vCenter
- step: '3.4'
  phase: setting
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: MTU of the switch
  compare: the MTU end to end
- step: '3.5'
  phase: setting
  kind: setting
  object: VmwareDistributedVirtualSwitch
  path: LAG configuration and LACP timeout
  compare: the other hosts of the switch
- step: '3.6'
  phase: setting
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Security
  expected: Reject
- step: '3.7'
  phase: setting
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port groups with no connected port
  expected: None
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the switch - a reconfiguration, a switch upgrade, a port group created or removed, a host added or removed, and every task that ended in error
  object: VmwareDistributedVirtualSwitch
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the switch and its hosts - LACP flap, uplink loss, configuration push
  object: VmwareDistributedVirtualSwitch
- step: '4.3'
  phase: change
  kind: log
  file: the vCenter Server log (vpxd) for the switch and the vmkernel log of its hosts
  object: VmwareDistributedVirtualSwitch
  keywords: distributed switch name, link, LACP and driver lines that are new or more frequent since the last health check
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: switch version, vmnic driver, firmware, ESXi build, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/distributed-switch/distributed-switch-slow
- vsphere/technology/network/metrics/distributed-switch/packets-dropped
- vsphere/technology/network/concepts/packet-drop-accounting
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/distributed-switch/packets
- sp5-framework/performance/noisy-neighbour
- vsphere/technology/network/metrics/host/throughput
- vsphere/technology/network/concepts/netioc
- vsphere/architecture/resource-controls
- vsphere/technology/network/configuration/network-configuration-review
- vsphere/technology/network/concepts/nic-teaming
- vsphere/architecture/tasks-and-events
- vsphere/architecture/log-files
related:
- vsphere/object-types/distributed-switch/distributed-switch-slow
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```

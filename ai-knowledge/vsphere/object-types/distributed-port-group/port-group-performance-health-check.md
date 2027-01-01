# Port group: performance health check

## Purpose
- Prevents slowness of one distributed port group. No user complains and no problem is known. The check looks for what can make it slow later.
- It covers performance only. Agent E2 has no health check of the other pillars for this object yet, so say that they were not checked.
- If users report slowness, do not start here. Open [`vsphere/object-types/distributed-port-group/port-group-slow`](port-group-slow.md), which looks for the cause of a problem that exists.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Rule out a problem"]
    S11["1.1 Active alerts"]
    S12["1.2 Transmit drops per port"]
    S13["1.3 Drops per link aggregation group"]
    S14["1.4 vmnic dropped packets"]
    S15["1.5 Network problem of a VM"]
  end
  subgraph Signs["2. Early signs"]
    S21["2.1 Trend of the packet rate"]
    S22["2.2 Trend of the uplink load"]
  end
  subgraph Settings["3. Settings"]
    S31["3.1 Traffic shaping"]
    S32["3.2 Limits of Network I/O Control"]
    S33["3.3 Teaming policy"]
    S34["3.4 MTU"]
    S35["3.5 Security policy"]
    S36["3.6 vmnic drivers and firmware"]
  end
  subgraph Changes["4. Tasks, events, logs and known bugs"]
    S41["4.1 vCenter tasks"]
    S42["4.2 vCenter events"]
    S43["4.3 Logs"]
    S44["4.4 Known bugs"]
  end
  S11 ~~~ S12 ~~~ S13 ~~~ S14 ~~~ S15 ~~~ S21 ~~~ S22 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S41 ~~~ S42 ~~~ S43 ~~~ S44
  S11 -->|performance alert| T(["Details: Port group is slow"])
  S12 -->|drops| T(["Details: Port group is slow"])
  S13 -->|drops| T(["Details: Port group is slow"])
  S14 -->|above its row| T(["Details: Port group is slow"])
  S15 -->|problem| T(["Details: Port group is slow"])
  click T "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  class T detail
```

## Checks
Steps such as 1.1 and 1.2 are independent: do them together. Phase 1 asks if there is a problem now. The other phases ask what can become one, and they run whatever phase 1 finds. A reading that meets no condition of its step is no finding. A value that is not given is no finding either: name it and where a person reads it, and do not call the object healthy for it. Report in this order: the problem and what the slow flow found, the early signs, the settings, then the tasks, events, logs and known bugs. Say that the object is healthy for performance only when every value of phase 1 is given, and there is no problem and no finding. In every other case, do not write healthy: start with the problem or the finding, or with the values that are not known. Say also that the other pillars were not checked.

### 1. Rule out a problem
If a step finds a problem, open the port group slow flow once. Then do phases 2 to 4 of this flow. This object has no performance score, so the readings below stand in its place.

1.1 Active alerts (DistributedVirtualPortgroup).
   - Read the vCenter alarms and the VCF Operations alerts that are active on the port group, its switch, its hosts and its VMs.
   - If an alert is about performance, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](port-group-slow.md).
   - If an alert is about another pillar, report it. It does not belong to this flow.

1.2 Transmit drops per port (DistributedVirtualPortgroup).
   - Read the transmit drops of each distributed port in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same port. See [`vsphere/technology/network/metrics/distributed-switch/packets-dropped`](../../technology/network/metrics/distributed-switch/packets-dropped.md).
   - These counters are at statistics level 3 and are read through the API. If they were not collected, say that the drops are not known, and do not report the object as free of drops.
   - If a port drops transmit packets, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](port-group-slow.md).

1.3 Drops per link aggregation group (DistributedVirtualPortgroup).
   - Read the drops of each link aggregation group in Distributed Switch Packets Dropped (switch, port and LAG). Calculate them as a share of the packets of the same group.
   - If a group drops packets, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](port-group-slow.md).

1.4 vmnic dropped packets (HostSystem).
   - Read ESXi Network Packets Dropped for each vmnic, on each host that runs VMs of the port group. The limit is the row `HostSystem/ESXi Bad Network Packets`. See [`vsphere/technology/network/metrics/host/packets-dropped`](../../technology/network/metrics/host/packets-dropped.md).
   - If it is above the first level of its row, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](port-group-slow.md).

1.5 Network problem of a VM (VirtualMachine).
   - Read phase 1 of [`vsphere/technology/network/vm-network-slow`](../../technology/network/vm-network-slow.md), the phase Problem, for the VMs of the port group. It names the readings, and how to confirm a receive drop. Do not open the flows that it names.
   - If there are transmit drops or confirmed receive drops, there is a problem. Open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](port-group-slow.md).

### 2. Early signs
Do this phase in every case. A reading here is still good and moves the wrong way. Compare it with a longer period of the same object. Where no limit is named, report the trend and give no number as a limit. Read the signs before the settings.

2.1 Trend of the packet rate (DistributedVirtualPortgroup).
   - Read the packet rate of the port group in Distributed Switch Packets (switch, port and LAG), now and over a longer period. Compare the same hours. See [`vsphere/technology/network/metrics/distributed-switch/packets`](../../technology/network/metrics/distributed-switch/packets.md).
   - If it keeps rising, report the trend and the VMs that carry it.

2.2 Trend of the uplink load (HostSystem).
   - Read ESXi Network Throughput and Packets for each vmnic, on each host that runs VMs of the port group, now and over a longer period. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](../../technology/network/metrics/host/throughput.md).
   - If the throughput keeps rising toward the link speed, it is an early sign.
   - If the uplinks get busier and the port group does not, the load comes from another port group of the switch. Name the performance health check of the switch as the next check.
   - Usage is receive plus transmit, so it can be above the link speed on a full duplex link. Compare each direction.

### 3. Settings
Do this phase in every case. Each step asks if the setting can cause slowness when the load grows. A setting that somebody chose for a known reason is not a finding. Report the setting and ask for the reason when none is recorded. If there is no problem now, give the advice as a normal planned change, and do not call the setting a cause.

3.1 Traffic shaping (DistributedVirtualPortgroup).
   - Read the average bandwidth, the peak bandwidth and the burst size of the port group, for both directions.
   - If traffic shaping is on with no recorded reason, it is a finding, also when the traffic is below the average bandwidth today. Advise the VMware admin to remove the shaping, or to raise the values.

3.2 Limits of Network I/O Control (VirtualMachine).
   - Read the limit, the shares and the reservation of each network adapter on the port group. See [`vsphere/technology/network/concepts/netioc`](../../technology/network/concepts/netioc.md).
   - If an adapter has a limit with no recorded reason, it is a finding. Advise the VMware admin to remove it, and to use shares.
   - If the Network Offloads compatibility setting is on, it is a finding. It turns Network I/O Control off, so nothing protects the port group from its neighbours. Advise the VMware admin to keep it only where the offload is needed.

3.3 Teaming policy (DistributedVirtualPortgroup).
   - Read the teaming policy of the port group. Compare it with the policy of the switch. See [`vsphere/technology/network/concepts/nic-teaming`](../../technology/network/concepts/nic-teaming.md).
   - If it differs with no recorded reason, it is a finding. Advise the VMware admin to use the policy of the switch.
   - If one uplink carries most of the traffic, it is a finding. Advise the VMware admin to use Route based on physical NIC load. It does not help when one large flow fills the uplink, because one adapter never gets more than one uplink.
   - If the policy is Route based on IP hash, or the port group uses a link aggregation group, do not advise a change of the policy alone. The ports of the physical switch form an EtherChannel, and a mix of the two disrupts the network. Advise the VMware admin and the network team to change both sides in the same planned window.

3.4 MTU (DistributedVirtualPortgroup).
   - Read the MTU of the switch, the VMkernel adapters and the physical network, from end to end. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If one hop has a smaller MTU, it is a finding. Advise the network team to raise the physical path first, and then the VMware admin to raise the virtual switch.

3.5 Security policy (DistributedVirtualPortgroup).
   - Read Promiscuous Mode, MAC Address Changes and Forged Transmits. See [`vsphere/technology/network/configuration/network-configuration-review`](../../technology/network/configuration/network-configuration-review.md).
   - If one of them is not Reject and has no recorded reason, it is a finding. Advise the VMware admin to set it to Reject. No knowledge file names it as a cause of slowness, so the slow flow does not read it.

3.6 vmnic drivers and firmware (HostSystem).
   - Read the versions of the drivers and the firmware of the vmnics on the hosts.
   - If a version is not in the compatibility guide, or differs between the hosts, it is a finding. Advise the VMware admin to install the version that the guide lists, the same on every host.

### 4. Tasks, events, logs and known bugs
Do this phase in every case. Steps 4.1 to 4.3 read the time since the last check. On the first check, or when the date of the last check is not known, read the last month. If vCenter or the log no longer holds the whole time, say which part was read. The tasks, events and log lines named below are not a complete list. Report another one that failed or repeats, and do not guess its effect on performance. A port group has no log of its own. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md).

4.1 vCenter tasks (DistributedVirtualPortgroup).
   - Search the vCenter tasks of the port group and its switch for a change: the port group, one of its policies, an upgrade of the switch.
   - If a change was not planned, it is a finding. If a reading of phase 1 or 2 started to move after a change, report the two together. The same time is a hint, and no proof.
   - If a task ended in error, it is a finding, also when a later try succeeded. Report the task, its time and its error.

4.2 vCenter events (DistributedVirtualPortgroup).
   - Search the vCenter events of the switch and of the hosts that run VMs of the port group for a link that went down and an uplink failover.
   - If one of them happened, it is a finding, also when the link came back. If it repeats, report how often.

4.3 Logs (HostSystem).
   - Search the vmkernel log of the hosts that run VMs of the port group for link, driver and uplink lines. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - Compare with the time before. A line that is new, or that comes more often than before, is worth a report.
   - Search the Broadcom knowledge base for the text of each such line. If an article names it, report the line with the documented remediation. If none does, or no search result is given, give the line to the VMware admin, who interprets it, and do not guess a meaning.
   - A hit is unlikely, because slowness rarely leaves a log line. An empty search is no proof of health.

4.4 Known bugs (DistributedVirtualPortgroup).
   - Search the Broadcom knowledge base for performance bugs of the vmnic driver, the firmware and the ESXi build of the hosts.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If a known bug fits the versions and the settings, it is a finding, also when there is no sign of it. Give the documented remediation.

## Misconceptions
- "The switch total shows few drops, so the ports are fine" → the total hides one port. Read each port.
- "No drops are shown, so there are none" → at the default statistics level, the port counters are not collected.
- "Traffic shaping is far above the present traffic, so it is safe" → the load grows and the cap does not.

## Metadata
```yaml
id: vsphere/object-types/distributed-port-group/port-group-performance-health-check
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
- DistributedVirtualPortgroup
steps:
- step: '1.1'
  phase: rule-out
  kind: alarm
  alarm: Active alerts and alarms of the port group, its switch, its hosts and its VMs
  object: DistributedVirtualPortgroup
  handoffs:
  - flow: vsphere/object-types/distributed-port-group/port-group-slow
- step: '1.2'
  phase: rule-out
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test:
    compare: the packets of the same port
  handoffs:
  - flow: vsphere/object-types/distributed-port-group/port-group-slow
- step: '1.3'
  phase: rule-out
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets Dropped (switch, port and LAG)
  test:
    compare: the packets of the same group
  handoffs:
  - flow: vsphere/object-types/distributed-port-group/port-group-slow
- step: '1.4'
  phase: rule-out
  kind: metric
  object: HostSystem
  metric: ESXi Network Packets Dropped
  test: HostSystem/ESXi Bad Network Packets
  handoffs:
  - flow: vsphere/object-types/distributed-port-group/port-group-slow
- step: '1.5'
  phase: rule-out
  kind: flow-phase
  flow: vsphere/technology/network/vm-network-slow
  flow_phase: 1. Problem
  handoffs:
  - flow: vsphere/object-types/distributed-port-group/port-group-slow
- step: '2.1'
  phase: early-sign
  kind: metric
  object: DistributedVirtualPortgroup
  metric: Distributed Switch Packets (switch, port and LAG)
  test:
    compare: the same reading over a longer period
- step: '2.2'
  phase: early-sign
  kind: metric
  object: HostSystem
  metric: ESXi Network Throughput and Packets
  test:
    compare: the link speed of the vmnic, now and over a longer period
- step: '3.1'
  phase: setting
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Traffic shaping
  expected: Disabled
- step: '3.2'
  phase: setting
  kind: setting
  object: VirtualMachine
  path: vNIC Network I/O Control shares, reservation and limit
  expected: Unlimited
- step: '3.3'
  phase: setting
  kind: setting
  object: DistributedVirtualPortgroup
  path: Teaming and failover policy
  compare: the teaming policy of the switch and the load of the uplinks
- step: '3.4'
  phase: setting
  kind: setting
  object: DistributedVirtualPortgroup
  path: MTU of the switch, the VMkernel adapters and the physical network
  compare: the MTU end to end
- step: '3.5'
  phase: setting
  kind: setting
  object: DistributedVirtualPortgroup
  path: Port group policies, Security
  expected: Reject
- step: '3.6'
  phase: setting
  kind: setting
  object: HostSystem
  path: vmnic driver and firmware versions of each host
  compare: the compatibility guide and the other hosts
- step: '4.1'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter tasks of the port group and its switch - a change of the port group or its policies, a switch upgrade, and every task that ended in error
  object: DistributedVirtualPortgroup
- step: '4.2'
  phase: change
  kind: event
  window: since the last health check
  search: vCenter events of the hosts and the switch - link down, uplink failover
  object: DistributedVirtualPortgroup
- step: '4.3'
  phase: change
  kind: log
  file: the vmkernel log of the hosts that run the VMs
  object: DistributedVirtualPortgroup
  keywords: link, driver and uplink lines that are new or more frequent since the last health check
  unlikely: true
- step: '4.4'
  phase: change
  kind: known-bug
  terms: vmnic driver, firmware, ESXi build, performance
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
internal_derive:
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/technology/network/metrics/distributed-switch/packets-dropped
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/vm-network-slow
- vsphere/technology/network/metrics/distributed-switch/packets
- vsphere/technology/network/metrics/host/throughput
- vsphere/technology/network/concepts/netioc
- vsphere/technology/network/concepts/nic-teaming
- vsphere/technology/network/configuration/network-configuration-review
- vsphere/architecture/tasks-and-events
- vsphere/architecture/log-files
related:
- vsphere/object-types/distributed-port-group/port-group-slow
- sp5-framework/concepts/health-check
source:
  document: Knowledge base
  path: Linked files in each step
corrections: []
review_notes: []
status: draft
```

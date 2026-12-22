# Cluster Network slow

## Symptom
- VMs on several hosts of one cluster lose packets or get low throughput, traffic between hosts is slow, or the network row of Cluster Performance (%) is yellow or worse.
- Started from the Network slow step of [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), from step 6 of [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md), or from step 8 of [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../storage/troubleshooting/cluster-storage-slow.md).
- The flow looks for what the hosts share: the way traffic is spread over them, the settings end to end, and the physical switches.

## Flow
```mermaid
flowchart TD
  S1[1. Highest bad network packets among the hosts, and throughput per host] --> S2[2. What the affected hosts share]
  S2 -.->|one host| TE[ESXi Network slow]
  S2 -.->|one port group| TP[Port group is slow]
  S2 -.->|whole switch| TS[Distributed switch is slow]
  S2 -.->|one VM| TV[VM Network slow]
  S2 -->|hosts of one rack| S8
  S2 --> S3[3. Traffic piled on few hosts]
  S3 --> S4[4. vMotion, vSAN and backup bursts]
  S4 --> S5[5. MTU end to end]
  S5 --> S6[6. VLAN on every trunk port]
  S6 --> S7[7. Teaming against the physical switch]
  S7 --> S8[8. Physical switches]
  S8 --> S9[9. vCenter events]
  S9 --> S10[10. Logs of the hosts side by side]
  S10 --> S11[11. Broadcom KB articles]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click TP "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-port-group/port-group-slow.md" "Port group is slow" _blank
  click TS "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/distributed-switch/distributed-switch-slow.md" "Distributed switch is slow" _blank
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vm-network-slow.md" "VM Network slow" _blank
```

## Checks, in order
1. Bad network packets and throughput per host (ClusterComputeResource, HostSystem). Row `ClusterComputeResource/Highest ESXi Bad Network Packets`: the error and dropped packets of the worst host ([`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md), [`vsphere/technology/network/metrics/host/packets-dropped`](metrics/host/packets-dropped.md)). Read ESXi Network Throughput and Packets of each host against its link speed ([`vsphere/technology/network/metrics/host/throughput`](metrics/host/throughput.md)), and VM Network Packets Dropped for the transmit drops of the VMs (row `VirtualMachine/Network Dropped Tx`). A cluster can be clean in all of them and still lose packets in a physical switch, so a clean result does not end the flow. → step 2.
2. What the affected hosts share (ClusterComputeResource). One VM only → [`vsphere/technology/network/vm-network-slow`](vm-network-slow.md). One host only → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md). One port group on several hosts → [`vsphere/object-types/distributed-port-group/port-group-slow`](../../object-types/distributed-port-group/port-group-slow.md). All port groups of one switch → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../../object-types/distributed-switch/distributed-switch-slow.md). Several hosts of one rack: the physical switch → step 8. No pattern → step 3.
3. Traffic piled on few hosts (ClusterComputeResource). The VMs with the most traffic sit on one or two hosts, whose adapters fill while others idle. DRS counts network bandwidth since vSphere 7.0, and the option Network Congestion sets how hard it balances it ([`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../object-types/cluster/configuration/drs-migration-levels.md)). It weighs CPU and memory too, so a pile-up can remain. A rule that keeps the heavy VMs apart removes it. → step 4.
4. vMotion, vSAN and backup bursts (ClusterComputeResource). vMotion tries to use all the bandwidth it finds. A host that enters maintenance mode starts many at once. Compare the start of the slowness with the migrations, the vSAN resync and the backup window. On shared adapters, Network I/O Control shares keep one traffic type from starving the rest ([`vsphere/technology/network/concepts/netioc`](concepts/netioc.md)). → step 5.
5. MTU end to end (HostSystem). The MTU of the VMkernel port, the virtual switch and every physical switch port on the path must match. With a mismatch, small packets pass and large ones are lost: a ping works, and vMotion, vSAN or NFS stalls. Test each pair of hosts with a full-size ping that must not be fragmented ([`vsphere/technology/network/configuration/network-configuration-review`](configuration/network-configuration-review.md), section MTU test with vmkping). → step 6.
6. VLAN on every trunk port (VmwareDistributedVirtualSwitch). A VLAN missing on one trunk port breaks only the traffic that lands on that uplink, so the loss looks random. The health check of the distributed switch finds VLAN, MTU and teaming mismatches on the access switch port. Turn it off after use. → step 7.
7. Teaming against the physical switch (VmwareDistributedVirtualSwitch). IP hash without a matching EtherChannel on the physical switch loses packets and overloads one port ([`vsphere/technology/network/concepts/nic-teaming`](concepts/nic-teaming.md)). Compare the teaming policy of the port groups with the port configuration of the switch, host by host. → step 8.
8. Physical switches (ClusterComputeResource). More traffic from the hosts than the uplinks of the top-of-rack switch carry: delay first, then drops, then slow recovery by the sender. No vSphere counter shows it ([`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Transmit drop: congested top-of-rack switch). Evidence: TCP retransmits of the hosts and of the Guest OS, and the discard counters of the switch, from the network team. Hosts of one cluster in different racks send their traffic through more switches. → step 9.
9. vCenter events (ClusterComputeResource). Search the events of the cluster in the window for link and uplink redundancy events on several hosts, a change of a distributed switch or a port group, a burst of migrations, and hosts that enter maintenance mode. The chance of a hit is low, because slowness does not typically cause an event. → step 10.
10. Logs of the hosts side by side (HostSystem). A cluster writes no log of its own. Search vobd.log and vmkernel.log of several hosts for link lines in the same minute ([`vsphere/architecture/log-files`](../../architecture/log-files.md)). The same minute on many hosts points to the physical switch; one host points to its cable or adapter. The chance of a hit is low, because slowness rarely leaves a log line. → step 11.
11. Broadcom KB articles (ClusterComputeResource). Search for "network packet loss DRS workload concentration", "MTU mismatch vMotion network" and "packet loss top-of-rack switch", with the switch version and the ESXi build. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

## Order rationale
- The hosts' counters first, though a clean result does not end the flow: a physical switch hides its drops from vSphere.
- What the affected hosts share next: one host, one port group or one switch has a flow of its own.
- Spread and bursts of traffic before settings: both can be read from the metrics already open.
- MTU, then VLAN, then teaming: settings that must match end to end.
- The physical switches last among the causes, because another team holds the evidence.
- Events, logs and KB last. The logs are read side by side, because agreement between hosts is the finding.

## Interpretation
- Drops on one host: that host. Drops on the hosts of one rack: the switch of that rack.
- Clean counters everywhere and TCP retransmits: a physical switch.
- Small pings pass and large transfers stall: MTU.
- Random loss for some VMs only: VLAN or teaming on one uplink.
- Slow for minutes, then well: a burst of vMotion, resync or backup.

## Misconceptions
- "No host drops packets, so the network is clean" → a physical switch counts its own drops, and vSphere does not see them.
- "Ping works, so the path is fine" → a ping is small. Test with a full-size packet that must not be fragmented.
- "DRS looks at CPU and memory only" → it counts network bandwidth since vSphere 7.0.

## Metadata
```yaml
id: vsphere/technology/network/cluster-network-slow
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
- ClusterComputeResource
internal_derive:
- vsphere/object-types/cluster/cluster-slow
- vsphere/technology/network/esxi-network-slow
- vsphere/technology/storage/troubleshooting/cluster-storage-slow
- vsphere/technology/network/metrics/host/errors
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/technology/network/metrics/host/throughput
- vsphere/technology/network/vm-network-slow
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/object-types/distributed-switch/distributed-switch-slow
- vsphere/object-types/cluster/configuration/drs-migration-levels
- vsphere/technology/network/concepts/netioc
- vsphere/technology/network/configuration/network-configuration-review
- vsphere/technology/network/concepts/nic-teaming
- vsphere/technology/network/concepts/packet-drop-accounting
- vsphere/architecture/log-files
related:
- vsphere/object-types/cluster/cluster-performance
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB articles listed in the source note
  path: 'project/sources/technology-slow-flows.md > Network: causes at the cluster; project/sources/technology-slow-flows.md > Events; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 3 to 8 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 3: a search summary of Broadcom KB 453380, not read in full, says DRS counts CPU and memory only (https://knowledge.broadcom.com/external/article/453380). Performance Best Practices for vSphere 9.1, p. 78, and the vSphere 9.1 documentation, p. 1894, say it counts network bandwidth; the flow follows them.'
status: draft
```

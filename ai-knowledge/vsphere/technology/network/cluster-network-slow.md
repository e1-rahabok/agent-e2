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
When a step opens another flow and also gives a next step here, do the other flow first. Then continue with the next step here.

1. Bad network packets and throughput per host (ClusterComputeResource, HostSystem).
   - Read the row `ClusterComputeResource/Highest ESXi Bad Network Packets`: the error packets and the dropped packets of the worst host. See [`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md) and [`vsphere/technology/network/metrics/host/packets-dropped`](metrics/host/packets-dropped.md).
   - Read ESXi Network Throughput and Packets of each host. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](metrics/host/throughput.md).
   - Read VM Network Packets Dropped for the transmit drops of the VMs (row `VirtualMachine/Network Dropped Tx`).
   - Continue with step 2 even when all these metrics are clean. Reason: a physical switch can lose packets, and these metrics do not show it.
   - Go to → step 2.
2. What the affected hosts share (ClusterComputeResource).
   - If only one VM is affected, open the flow → [`vsphere/technology/network/vm-network-slow`](vm-network-slow.md).
   - If only one host is affected, open the flow → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md).
   - If one port group is affected on several hosts, open the flow → [`vsphere/object-types/distributed-port-group/port-group-slow`](../../object-types/distributed-port-group/port-group-slow.md).
   - If all the port groups of one switch are affected, open the flow → [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../../object-types/distributed-switch/distributed-switch-slow.md).
   - If several hosts of one rack are affected, suspect the physical switch. → step 8.
   - If there is no pattern, → step 3.
3. Traffic piled on few hosts (ClusterComputeResource).
   - Find the hosts that run the VMs with the most traffic.
   - If these VMs are on one or two hosts, the adapters of those hosts fill while the adapters of the other hosts are idle. Make a rule that keeps these VMs apart.
   - Read the DRS option Network Congestion. It sets how strongly DRS balances the network. DRS counts the network bandwidth since vSphere 7.0. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../object-types/cluster/configuration/drs-migration-levels.md).
   - DRS also balances CPU and memory, so the traffic can stay on few hosts.
   - Go to → step 4.
4. vMotion, vSAN and backup bursts (ClusterComputeResource).
   - Compare the start of the slow period with the migrations, the vSAN resync and the backup schedule.
   - Reason: vMotion tries to use all the bandwidth that it finds. A host that enters maintenance mode starts many vMotions at the same time.
   - If the traffic types share adapters, read the Network I/O Control shares. The shares prevent one traffic type from starving the others. See [`vsphere/technology/network/concepts/netioc`](concepts/netioc.md).
   - Go to → step 5.
5. MTU end to end (HostSystem).
   - Compare the MTU of the VMkernel port, the virtual switch and every physical switch port on the path. They must be the same.
   - Test each pair of hosts with a full-size ping that must not be fragmented. See [`vsphere/technology/network/configuration/network-configuration-review`](configuration/network-configuration-review.md), section MTU test with vmkping.
   - Reason: with an MTU mismatch, small packets pass and large packets are lost. A ping works, and vMotion, vSAN or NFS stalls.
   - Go to → step 6.
6. VLAN on every trunk port (VmwareDistributedVirtualSwitch).
   - Run the health check of the distributed switch. It finds VLAN, MTU and teaming mismatches on the access switch port. Turn the health check off after use.
   - Reason: a VLAN that is missing on one trunk port stops only the traffic that uses that uplink, so the loss looks random.
   - Go to → step 7.
7. Teaming against the physical switch (VmwareDistributedVirtualSwitch).
   - Compare the teaming policy of the port groups with the port configuration of the physical switch, host by host. See [`vsphere/technology/network/concepts/nic-teaming`](concepts/nic-teaming.md).
   - If the policy is IP hash and the physical switch has no matching EtherChannel, this is a cause. The team loses packets and one port is overloaded.
   - Go to → step 8.
8. Physical switches (ClusterComputeResource).
   - Read the TCP retransmits of the hosts and of the Guest OS. Ask the network team for the discard counters of the switch.
   - Reason: no vSphere counter shows a congested top-of-rack switch. See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Transmit drop: congested top-of-rack switch.
   - When the hosts send more traffic than the uplinks of the switch carry, packets are first delayed and then dropped. The sender then recovers slowly.
   - If the hosts of the cluster are in different racks, their traffic goes through more switches.
   - Go to → step 9.
9. vCenter events (ClusterComputeResource).
   - Search the events of the cluster in the slow period for link and uplink redundancy events on several hosts.
   - Search for a change of a distributed switch or a port group, a burst of migrations, and hosts that enter maintenance mode.
   - The chance of a hit is low, because slowness does not usually cause an event.
   - Go to → step 10.
10. Logs of the hosts side by side (HostSystem).
   - A cluster has no log of its own. Search vobd.log and vmkernel.log of several hosts for link lines of the same minute. See [`vsphere/architecture/log-files`](../../architecture/log-files.md).
   - If many hosts have link lines in the same minute, suspect the physical switch.
   - If only one host has link lines, suspect its cable or adapter.
   - The chance of a hit is low, because slowness rarely leaves a log line.
   - Go to → step 11.
11. Broadcom KB articles (ClusterComputeResource).
   - Search for "network packet loss DRS workload concentration", "MTU mismatch vMotion network" and "packet loss top-of-rack switch". Add the switch version and the ESXi build.
   - The list of articles changes, so it is not in the knowledge base.
   - Broadcom's site has more content about performance than events and logs have. A search can still give no result.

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

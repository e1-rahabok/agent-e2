# Cluster Network slow

## Symptom
- VMs on several hosts of one cluster lose packets or get low throughput, traffic between hosts is slow, or the network row of Cluster Performance (%) is yellow or worse.
- Small pings pass, and vMotion, vSAN or NFS stalls between the hosts.
- Started from the Network slow step of [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), from step 2.1 of [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md), or from step 2.6 of [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../storage/troubleshooting/cluster-storage-slow.md).
- A cluster is a set of ESXi hosts and takes the host with the most bad packets as its network reading ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). The flow looks for what the hosts share: the way traffic is spread over them, the settings end to end, and the physical switches.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Bad network packets and throughput per host"]
    S12["1.2 What the affected hosts share"]
  end
  subgraph Cause["2. Traffic and settings"]
    S21["2.1 Traffic piled on few hosts"]
    S22["2.2 vMotion, vSAN and backup bursts"]
    S23["2.3 MTU end to end"]
    S24["2.4 VLAN on every trunk port"]
    S25["2.5 Teaming against the physical switch"]
  end
  subgraph Physical["3. Physical network"]
    S31["3.1 Physical switches"]
  end
  S11 ~~~ S12 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S31
  S12 -->|one host| TE(["Next object: ESXi Network slow"])
  S12 -->|no pattern| Cause
  S12 -->|hosts of one rack, or no pattern| Physical
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  class TE detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Problem

1.1 Bad network packets and throughput per host (ClusterComputeResource, HostSystem).
   - Read the row `ClusterComputeResource/Highest ESXi Bad Network Packets`: the error packets and the dropped packets of the worst host. See [`vsphere/technology/network/metrics/host/errors`](metrics/host/errors.md) and [`vsphere/technology/network/metrics/host/packets-dropped`](metrics/host/packets-dropped.md).
   - Read ESXi Network Throughput and Packets of each host. Compare the throughput with the link speed. See [`vsphere/technology/network/metrics/host/throughput`](metrics/host/throughput.md).
   - Read VM Network Packets Dropped for the transmit drops of the VMs (row `VirtualMachine/Network Dropped Tx`) and for their receive drops (droppedRx above 0, the test of [`vsphere/technology/network/vm-network-slow`](vm-network-slow.md)).
   - Do step 1.2 also when all these metrics are clean: a physical switch counts its own drops, and no vSphere counter shows them.

1.2 What the affected hosts share (ClusterComputeResource).
   - If only one VM is affected, open the flow [`vsphere/technology/network/vm-network-slow`](vm-network-slow.md).
   - If only one host is affected, open the flow → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md).
   - If one port group is affected on several hosts, open the flow [`vsphere/object-types/distributed-port-group/port-group-slow`](../../object-types/distributed-port-group/port-group-slow.md).
   - If all the port groups of one switch are affected, open the flow [`vsphere/object-types/distributed-switch/distributed-switch-slow`](../../object-types/distributed-switch/distributed-switch-slow.md).
   - If several hosts of one rack are affected, the physical switch of that rack is a possible cause. → phase 3.
   - If there is no pattern, → phase 2 and → phase 3.

### 2. Traffic and settings
Do this phase only when What the affected hosts share shows no pattern. Do all the steps, also when one of them finds a cause.

2.1 Traffic piled on few hosts (ClusterComputeResource).
   - Read which hosts run the VMs with the most traffic.
   - If these VMs are on one or two hosts, the adapters of those hosts fill while the adapters of the other hosts are idle. This is a possible cause. If the traffic is spread, it is not.
   - Read the DRS option Network Congestion. It sets how strongly DRS balances the network. DRS counts the network bandwidth since vSphere 7.0. See [`vsphere/object-types/cluster/configuration/drs-migration-levels`](../../object-types/cluster/configuration/drs-migration-levels.md).
   - Do not clear this step because DRS is on: it also balances CPU and memory, so the traffic can stay on few hosts. Advise the VMware admin to add a rule that keeps the VMs with the most traffic apart.

2.2 vMotion, vSAN and backup bursts (ClusterComputeResource).
   - Compare the start of the slow period with the migrations, the vSAN resync and the backup schedule.
   - If the network is slow for minutes and then well again, such a burst is a possible cause.
   - If no burst falls in the slow period, this step is not the cause.
   - If the traffic types share adapters, read the Network I/O Control shares. If Network I/O Control is off, or an important traffic type has few shares, one type can starve the others. Advise the VMware admin to correct the shares. See [`vsphere/technology/network/concepts/netioc`](concepts/netioc.md).

2.3 MTU end to end (HostSystem).
   - Compare the MTU of the VMkernel port, the virtual switch and every physical switch port on the path. They must be the same. For the traffic of a VM, read the MTU inside the Guest OS too.
   - If one hop has a smaller MTU than the sender, it drops the large packets and is a possible cause. Advise the network team to raise the physical path first, and then the VMware admin to raise the virtual switch.
   - Ask the VMware admin to test each pair of hosts with a full-size ping that must not be fragmented. See [`vsphere/technology/network/configuration/network-configuration-review`](configuration/network-configuration-review.md), section MTU test with vmkping. It tests only the VMkernel ports. For a VM, ask the admin of the Guest OS to send such a ping from the VM. If no hop has a smaller MTU and the ping of the slow traffic passes, the MTU is not the cause.

2.4 VLAN on every trunk port (VmwareDistributedVirtualSwitch).
   - Ask for the result of the health check of the distributed switch. It finds VLAN, MTU and teaming mismatches on the access switch port. Advise the VMware admin to run it, and to turn it off after use.
   - If the check finds a VLAN that is missing on one trunk port, only the traffic on that uplink is lost, so the loss looks random. This is a possible cause. Ask the network team to add the VLAN to the port. If the check finds no mismatch, this step is not the cause.
   - See [`vsphere/technology/network/configuration/network-configuration-review`](configuration/network-configuration-review.md), section Distributed switch and port groups.

2.5 Teaming against the physical switch (VmwareDistributedVirtualSwitch).
   - Compare the teaming policy of the port groups with the port configuration of the physical switch, host by host. See [`vsphere/technology/network/concepts/nic-teaming`](concepts/nic-teaming.md).
   - If the policy is IP hash and the physical switch has no matching EtherChannel, this is a cause. The team loses packets and one port is overloaded. Advise the network team to add the EtherChannel, or the VMware admin to change the policy.
   - If the policy and the physical switch match on every host, this step is not the cause.

### 3. Physical network
Do this phase only when What the affected hosts share shows the hosts of one rack, or no pattern.

3.1 Physical switches (ClusterComputeResource).
   - Read the TCP retransmits of the hosts and of the Guest OS. Ask the network team for the discard counters of the switch.
   - If the counters of the hosts are clean, the VMs have no transmit drops and no receive drops, and there are TCP retransmits, a physical switch loses the packets.
   - See [`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Transmit drop: congested top-of-rack switch.
   - If the hosts send more traffic than the uplinks of the switch carry, the switch first delays and then drops packets, and the sender recovers slowly. Advise the network team to add uplink bandwidth.
   - If the hosts of the cluster are in different racks, ask for the counters of every switch on the path: their traffic goes through more switches.
   - If the switches show no discards in the slow period, they did not drop the packets. This does not clear a delay: uplinks that are nearly full delay packets before they drop them.

Return to the parent flow: [`vsphere/object-types/cluster/cluster-slow`](../../object-types/cluster/cluster-slow.md), the Cluster slow flow. Continue there at What the affected VMs share, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.5 and 3.1 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks'', step 2.1: a search summary of Broadcom KB 453380, not read in full, says DRS counts CPU and memory only (https://knowledge.broadcom.com/external/article/453380). Performance Best Practices for vSphere 9.1, p. 78, and the vSphere 9.1 documentation, p. 1894, say it counts network bandwidth; the flow follows them.'
status: draft
```

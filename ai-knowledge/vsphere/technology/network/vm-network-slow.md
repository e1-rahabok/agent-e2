# VM Network slow

## Symptom
- A VM loses packets, gets less bandwidth than it needs, or its network answers slowly; or the network row of VM Performance (%) is yellow or worse.
- Started from the network step of [`vsphere/object-types/vm/troubleshooting/vm-slow`](../../object-types/vm/troubleshooting/vm-slow.md).
- The VM KPI scores transmit drops; receive drops on a VMXNET3 ring are caused and fixed in the Guest OS driver, so they are the Guest OS owner's to fix ([`sp5-framework/concepts/realms-and-layers`](../../../sp5-framework/concepts/realms-and-layers.md), section Consumer and provider metric types).

## Flow
```mermaid
flowchart TD
  S1[1. Transmit drops, receive drops and throughput] -->|receive drops| S2[2. Reason from rxSummary]
  S1 -->|transmit drops| S6[6. Reason of the transmit drop]
  S1 -->|no drops| S7[7. Bandwidth limit: shaping and NetIOC]
  S2 --> S3[3. High packet rate VM?]
  S3 --> S4[4. vCPU that drains the ring]
  S4 --> S5[5. Ring size and RSS]
  S5 --> S10[10. vCenter events]
  S6 --> S7
  S7 --> S8[8. Physical adapter of the host]
  S8 --> S9[9. Latency without drops]
  S9 --> S10
  S10 --> S11[11. VM log and ESXi log]
  S11 --> S12[12. Broadcom KB articles]
  S8 -.->|errors, drops or a full vmnic| TE[ESXi Network slow]
  S9 -.->|TCP retransmits, clean counters| TC[Cluster Network slow]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
```

## Checks, in order
1. Transmit drops, receive drops and throughput of each vNIC (VirtualMachine). Read VM Network Packets Dropped for the transmit drops (the KPI reads them: row `VirtualMachine/Network Dropped Tx`) and the receive drops (the KPI leaves them out, too many false positives, so they have no row), and VM Network Throughput for the data rate ([`vsphere/technology/network/metrics/virtual-motherboard/throughput`](metrics/virtual-motherboard/throughput.md)). Transmit drops → step 6. Receive drops: port statistics for the vNIC port ([`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](metrics/virtual-motherboard/packets-dropped.md)):
```text
vsish -e get /net/portsets/DvsPortset-0/ports/<port>/clientStats
```
   - droppedRx above 0 confirms receive drops (example: 2,620) → step 2.
   - No drops in either direction, and the VM is still slow → step 7.
2. Reason, from the vmxnet3 receive queue summary (VirtualMachine):
```text
vsish -e get /net/portsets/DvsPortset-0/ports/<port>/vmxnet3/rxSummary
```
   - running out of buffers: matches the drop count (example: 2,620).
   - # of times the 1st ring is full: example 354.
   - 1st ring size and 2nd ring size: example 512 each.
   - Other reasons (fail to map, rx queue stopped, copy failures, large headers, MTU exceeded) at 0 rule them out. → step 3.
3. Consumption (VirtualMachine). Network VMs (firewalls, routers) or VMs expecting high packet rates ([`vsphere/technology/network/metrics/virtual-motherboard/packets`](metrics/virtual-motherboard/packets.md)). → step 4.
4. CPU (VirtualMachine). The vCPU that drains the receive ring: Guest OS CPU busy on that vCPU, or VM CPU Ready and Co-stop holding it back, leave the ring full ([`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Receive drop; [`vsphere/technology/cpu/metrics/virtual-motherboard/ready`](../cpu/metrics/virtual-motherboard/ready.md); [`vsphere/technology/cpu/metrics/virtual-motherboard/co-stop`](../cpu/metrics/virtual-motherboard/co-stop.md); Broadcom KB 312565). One vCPU busy while the others idle: one receive queue (section Single receive queue). → step 5.
5. Configuration (VirtualMachine). Receive ring size in the Guest OS driver; whether the VM requests NetQ RSS ([`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md)). → step 10.
6. Reason of the transmit drop (HostSystem). vCenter counts the drop and does not say why. On the host, `pktcap-uw --capture Drop` prints where the packet was dropped and the reason: a firewall rule, a VLAN mismatch, a checksum fault or the physical adapter. A Distributed Firewall rule that rejects traffic adds to the VM's dropped packets with no fault in the network ([`vsphere/technology/network/concepts/packet-drop-accounting`](concepts/packet-drop-accounting.md), section Drop by an NSX Distributed Firewall rule). A rule that works as intended → no action. Too little CPU in the VM or the host also drops packets on the way out. → step 7.
7. Bandwidth limit (VirtualMachine, DistributedVirtualPortgroup). Throughput flat at a round number while the physical adapter has room. Traffic shaping caps the port group at its average and peak bandwidth: both directions on a distributed switch, outbound only on a standard switch. A Network I/O Control limit on the vNIC holds even when the adapter has spare capacity, for transmit only ([`vsphere/technology/network/concepts/netioc`](concepts/netioc.md)). The lower of the two wins ([`vsphere/architecture/resource-controls`](../../architecture/resource-controls.md)). → step 8.
8. Physical adapter of the host (HostSystem). The vmnic that carries the VM, found in esxtop ([`vsphere/tools/esxtop/network`](../../tools/esxtop/network.md)). A vmnic near its link speed, or one that drops packets or counts errors → [`vsphere/technology/network/esxi-network-slow`](esxi-network-slow.md). Clean and with room → step 9.
9. Latency without drops (VirtualMachine). Read the adapter type: VMXNET3 is the advised one. Interrupt coalescing saves CPU and adds latency, from hundreds of microseconds to a few milliseconds; only a latency-sensitive workload notices it ([`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md)). VM CPU Ready or Co-stop delays each packet too. Two VMs with one MAC address on one network lose packets at random. TCP retransmits in the Guest OS while every vSphere counter is clean: the loss is in a physical switch → [`vsphere/technology/network/cluster-network-slow`](cluster-network-slow.md). → step 10.
10. vCenter events (VirtualMachine). Search the events of the VM in the window for a move to another host, a change of its port group or adapter, a duplicate MAC address, and a change of a firewall rule. The chance of a hit is low, because slowness does not typically cause an event. → step 11.
11. VM log and ESXi log (VirtualMachine, HostSystem). Search the vmkernel.log of the host for the port or the name of the VM: a packet longer than the MTU of the virtual adapter is dropped, and a line says so. Search the vmware.log of the VM for changes of its network adapter ([`vsphere/architecture/log-files`](../../architecture/log-files.md)). The chance of a hit is low, because slowness rarely leaves a log line. → step 12.
12. Broadcom KB articles (VirtualMachine). Search for "vmxnet3 out of buffers", with the ESXi build and the VMware Tools version. VMXNET3 can lose packets in very high bursts when buffers run out (Broadcom KB 324556, legacy 2039495). A counter fault reports small drops on distributed switch ports that did not happen (Broadcom KB 414976), so check the build before a hunt for a few drops. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

## Order rationale
- The three metrics together first: the direction of the drop picks the branch, because receive and transmit drops have different causes and owners.
- Receive drops: the reason before any change, because only rxSummary tells a full ring from the other causes. Packet rate and CPU before ring size: a larger ring absorbs a burst; when the vCPU that drains it is starved, a larger ring only delays the drops (Broadcom KB 312565).
- Transmit drops: the reason, then the limits, then the physical adapter, in the order the packet meets them.
- Latency without drops last among the causes, because it is what is left when no counter moves.
- Events, log and KB last: they add what the counters do not show.

## Interpretation
- Drops = running out of buffers and ring full, while the vCPU that drains the ring is not starved: the receive ring is too small for the bursts. A ring of 2K instead of 512 is a field suggestion.
- Network VMs (firewalls, routers) or VMs expecting high packet rates: check whether the VM requests NetQ RSS.
- Drops while the vCPU that drains the ring is busy in the guest, or in Ready or Co-stop: a CPU problem, not a ring size problem (Broadcom KB 312565).
- VMXNET3 can lose packets in very high bursts when buffers run out (Broadcom KB 324556, legacy 2039495).
- Transmit drops with a firewall rule as the reason: the policy works. No network fault.
- Throughput flat at a round number and an idle vmnic: shaping or a Network I/O Control limit.
- No drops, retransmits in the guest: a physical switch.

## Single receive queue
- A VMXNET3 adapter with one receive queue has all its receive interrupts processed by one vCPU. That vCPU can saturate while the VM's other vCPUs idle, and the ring fills because it is not drained (Broadcom KB 440347).
- Symptoms of a single receive queue: running out of buffers and # of times the 1st ring is full rise in rxSummary; moving the VM to another host does not help (Broadcom KB 440347).
- Raising the VMXNET3 receive rings to their maximum does not stop drops caused by a single receive queue: a larger ring absorbs a burst, it does not drain faster (Broadcom KB 440347).
- The fix is Receive Side Scaling (RSS) in the Guest OS, with several receive queues spread over the vCPUs. Windows: VMXNET3 adapter Properties, Advanced tab, Maximum Number of RSS queues. Linux: the vmxnet3 driver parameter `num_rqs` (Broadcom KB 440347).
- The number of receive queues a VM can use is capped by its vCPU count: a 4-vCPU VM uses at most 4 (Broadcom KB 440347).
- Check the active queues on the host: `vsish -e ls /net/portsets/<switch>/ports/<port>/vmxnet3/rxqueues/` lists one directory per queue (Broadcom KB 440347).
- Guest RSS spreads receive work over vCPUs inside the VM. Host-side RSS on the physical NIC is a separate setting ([`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](configuration/rss-and-interrupt-coalescing.md)).

## Misconceptions
- "vSphere shows the drop reason" → only vsish shows it.
- "The largest receive ring fixes every receive drop" → with one receive queue, one vCPU drains the ring; turn on RSS in the guest instead.
- "Configure more receive queues than vCPUs for headroom" → the queues a VM can use are capped by its vCPU count.
- "Receive drops on the vNIC are the network team's problem" → a full VMXNET3 ring is caused and fixed in the Guest OS driver.
- "A larger receive ring stops the drops of a VM with high CPU Ready" → the ring fills because the vCPU does not drain it; a larger ring only delays the drops. Check VM CPU Ready and Co-stop and the Guest OS CPU of the vCPU that handles receive.
- "The VM drops packets, so the network is broken" → a firewall rule that rejects traffic counts as a drop.
- "No drops, so the network is not the cause" → a bandwidth limit, or a loss inside a physical switch, leaves the drop counters at 0.

## Metadata
```yaml
id: vsphere/technology/network/vm-network-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- network
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
- HostSystem
internal_derive:
- vsphere/technology/network/metrics/virtual-motherboard/packets-dropped
- vsphere/technology/network/concepts/packet-drop-accounting
- vsphere/technology/network/metrics/virtual-motherboard/packets
- vsphere/technology/cpu/metrics/virtual-motherboard/ready
- vsphere/technology/cpu/metrics/virtual-motherboard/co-stop
- vsphere/technology/network/configuration/rss-and-interrupt-coalescing
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/network/metrics/virtual-motherboard/throughput
- vsphere/technology/network/concepts/netioc
- vsphere/architecture/resource-controls
- vsphere/tools/esxtop/network
- vsphere/technology/network/esxi-network-slow
- vsphere/technology/network/cluster-network-slow
- vsphere/architecture/log-files
related:
- vsphere/technology/network/metrics/host/packets-dropped
- sp5-framework/performance/performance-management
source:
  document: Knowledge base; Broadcom KB 440347 (Mitigating VMXNET3 adapter packet drops due to single receive queue, all ESXi versions); Broadcom KB 312565 (dropped receive packets at the virtual switch port, all ESXi versions); Broadcom KB 324556 (legacy 2039495); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB 414976 (small packet drops reported incorrectly for a distributed switch port)
  path: 'Network > ESXi > Contention Metrics > Dropped Packet > vsish; section Single receive queue from Broadcom KB 440347; vSphere 9.1 documentation, Network Adapter Basics, VMXNET 3 multiqueue (RSS in Windows) (p. 981); project/sources/technology-slow-flows.md > Network: causes at the VM; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 6 to 9 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 11 (the MTU line) and step 12 (the counter fault) come from search summaries of Broadcom KB 317479 and KB 414976, not read in full (https://knowledge.broadcom.com/external/article/317479, https://knowledge.broadcom.com/external/article/414976).'
status: draft
```

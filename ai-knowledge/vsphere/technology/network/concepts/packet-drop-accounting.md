# Packet drop accounting

## Receive drop: full guest receive ring
- Causes:
  - a microburst larger than the guest's receive ring buffer;
  - the guest does not empty the ring in time: CPU busy inside the guest, or the vCPU waiting on the hypervisor (Ready, Co-stop) (Broadcom KB 312565).
- When the ring has no free descriptor, the hypervisor cannot copy the frame into guest memory. The new frame is discarded: tail drop, not first in first out.
- The hypervisor-to-vNIC path is Layer 2, memory-mapped rings. It knows nothing of TCP state.

### VMXNET3 on ESXi
| Layer | Counts the drop? | Where |
|---|---|---|
| Distributed switch port | Yes | Dropped packets of the dvPort |
| VM (vNIC) | Yes | esxtop %DRPRX; vCenter `net.droppedRx.summation` |
| Guest OS | Yes | VMXNET3 shares the drop with the guest through shared memory |

- Linux: `ethtool -S <interface>` shows the ring-full count per receive queue as `pkts rx OOB` (device counter `pktsRxOutOfBuf`). `rx_dropped` (`ip -s link`) leaves it out: it counts only frames the driver itself dropped (receive errors, failed buffer allocation).
- Windows: confirm the drop at the host (vsish `rxSummary`, running out of buffers). No Windows counter is confirmed to carry the ring-full count.
- So the drop is visible to the hypervisor and to the guest. It is caused and fixed in the guest (larger ring, CPU), which is why the Guest OS owner fixes it.
- The rxSummary of the VM (vsish) is the only reading that tells a full receive ring from the other reasons of a drop (fail to map, rx queue stopped, copy failures, large headers, MTU exceeded). Read it before any change, because a fix changes the counters.

## Single receive queue
- A VMXNET3 adapter with one receive queue has all its receive interrupts processed by one vCPU. That vCPU can saturate while the VM's other vCPUs idle, and the ring fills because it is not drained (Broadcom KB 440347).
- Symptoms of a single receive queue: running out of buffers and # of times the 1st ring is full rise in rxSummary; moving the VM to another host does not help (Broadcom KB 440347).
- Raising the VMXNET3 receive rings to their maximum does not stop drops caused by a single receive queue: a larger ring absorbs a burst, it does not drain faster (Broadcom KB 440347).
- The fix is Receive Side Scaling (RSS) in the Guest OS, with several receive queues spread over the vCPUs. Windows: VMXNET3 adapter Properties, Advanced tab, Maximum Number of RSS queues. Linux: the vmxnet3 driver parameter `num_rqs` (Broadcom KB 440347).
- The number of receive queues a VM can use is capped by its vCPU count: a 4-vCPU VM uses at most 4 (Broadcom KB 440347).
- Check the active queues on the host: `vsish -e ls /net/portsets/<switch>/ports/<port>/vmxnet3/rxqueues/` lists one directory per queue (Broadcom KB 440347).
- Guest RSS spreads receive work over vCPUs inside the VM. Host-side RSS on the physical NIC is a separate setting ([`vsphere/technology/network/configuration/rss-and-interrupt-coalescing`](../configuration/rss-and-interrupt-coalescing.md)).

## Drop by an NSX Distributed Firewall rule
- An NSX Distributed Firewall rule that drops or rejects a VM's traffic discards the frames in the filter on the VM's port (vmware-sfw), at the boundary of the port's I/O chain, before the guest receives them or after the guest sent them.
- The hypervisor counts these drops on the VM: esxtop %DRPRX or %DRPTX of the VM's port, and the vCenter real-time network charts of the VM.
- The guest does not see them: no ring-full or out-of-buffer errors in the VM. The vmnics show no drops either.
- To confirm: the filter statistics (`summarize-dvfilter`, `vsipioctl`), v4 drop and v4 reject rows. Counts close to the vNIC drops place the drop in the firewall.
- A drop the policy intends needs no action. Distributed Firewall drop counts move with the VM in a vMotion, so the drops may have happened on an earlier host.

## Transmit drop: congested top-of-rack switch
- Ethernet does not acknowledge frames. Unless 802.3x PAUSE flow control holds it back, ESXi counts a frame as sent once the physical NIC has put it on the wire.
- A frame dropped by a congested top-of-rack switch is counted only in that switch.

```mermaid
sequenceDiagram
    participant GOS as 1. Guest OS (TX)
    participant vNIC as 2. VM vNIC (TX)
    participant vPG as 3. Port group (RX)
    participant vSW as 4. ESXi virtual network (TX)
    participant pNIC as 5. ESXi physical NIC (TX)
    participant TOR as 6. Top-of-rack switch (RX)
    GOS->>vNIC: 1. TX descriptor on the shared ring. Drop count 0
    vNIC->>vPG: 2. VMkernel reads the packet. Drop count 0
    vPG->>vSW: 3. Port group receives it. Drop count 0
    vSW->>pNIC: 4. Forwarded to the uplink. Drop count 0
    pNIC->>TOR: 5. Serialized onto the cable. Drop count 0
    TOR--xTOR: 6. Buffers full: tail drop or WRED. InDiscards +1
```

- The path of one transmitted frame, and what each hop counts:
  1. Guest OS: puts a TX descriptor on the ring it shares with the vNIC. Drop count 0.
  2. VM vNIC: the VMkernel reads the frame from the ring. Drop count 0.
  3. Port group: receives the frame. Drop count 0.
  4. ESXi virtual network: forwards it to the uplink. Drop count 0.
  5. ESXi physical NIC: serializes it onto the cable. Drop count 0.
  6. Top-of-rack switch: its buffers are full, so the switch ASIC drops the frame (tail drop, or WRED) and counts it as an input discard (InDiscards) or input queue drop.
- Hops 1-5 all completed their part, so every vSphere and guest counter stays at 0.
- Recovery is TCP in the guest: no acknowledgement returns, the retransmission timer expires (or duplicate acknowledgements arrive), and the guest sends the payload again in a new frame.
- vSphere metrics cannot show this drop. Evidence: TCP retransmissions in the Guest OS, and the switch's discard counters (network team).

## Misconceptions
- "The Guest OS shows no dropped packets, so the network is clean" → on transmit, a drop at the top-of-rack switch is invisible to ESXi and to the guest; look at TCP retransmissions and the switch counters.
- "A receive drop on the VM means the physical network dropped it" → a full guest receive ring drops it inside the host; check the guest's CPU, the vCPU's Ready and the ring size.
- "The hypervisor cannot see a VMXNET3 ring drop" → it counts it at the port and the VM (%DRPRX, droppedRx); the guest sees it too.
- "vCenter shows receive drops on the VM, so the guest's ring must be full" → a Distributed Firewall rule drops frames before the guest; check the guest's out-of-buffer count and the filter statistics.
- "The largest receive ring fixes every receive drop" → with one receive queue, one vCPU drains the ring; turn on RSS in the guest instead.
- "Configure more receive queues than vCPUs for headroom" → the queues a VM can use are capped by its vCPU count.
- "Every received drop on a port group is a network fault" → a full receive ring in the VM is a Guest OS problem.
- "No host drops packets, so the network is clean" → a physical switch counts its own drops, and vSphere does not see them.
- "No drops on the host, so the network is clean" → a drop inside the physical switch is counted only there.
- "A larger ring fixes every receive drop" → it absorbs a burst. It does not repair a cable or add CPU.
- "A larger receive ring stops the drops of a VM with high CPU Ready" → the ring fills because the vCPU does not drain it; a larger ring only delays the drops. Check VM CPU Ready and Co-stop and the Guest OS CPU of the vCPU that handles receive.
- "The VM drops packets, so the network is broken" → a firewall rule that rejects traffic counts as a drop.
- "No drops, so the network is not the cause" → a bandwidth limit, or a loss inside a physical switch, leaves the drop counters at 0.

## Metadata
```yaml
id: vsphere/technology/network/concepts/packet-drop-accounting
retriever_guide: how-it-works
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
- DistributedVirtualPortgroup
internal_derive:
- vsphere/technology/network/metrics/virtual-motherboard/packets-dropped
- vsphere/technology/network/configuration/rss-and-interrupt-coalescing
related:
- vsphere/technology/network/metrics/host/packets-dropped
- vsphere/tools/esxtop/network
- sp5-framework/concepts/realms-and-layers
source:
  document: Knowledge base; Broadcom KB 449113 (ESXi 8.x, NSX 4.x); Broadcom KB 312565 (dropped receive packets at the virtual switch port, all ESXi versions); Broadcom KB 440347 (Mitigating VMXNET3 adapter packet drops due to single receive queue, all ESXi versions); VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number)
  path: Scenario 1 (RX, guest buffer exhaustion); Scenario 2 (TX, top-of-rack congestion); KB 449113, Packet drops observed on VMXNET3 vNIC due to Distributed Firewall policy; section Single receive queue from KB 440347; vSphere 9.1 documentation, Network Adapter Basics, VMXNET 3 multiqueue (RSS in Windows) (p. 981)
corrections: []
review_notes:
- 'To check: Section ''Drop by an NSX Distributed Firewall rule'': Broadcom KB 449113 lists ESXi 8.x and NSX 4.x only (read 2026-11-15); check on vSphere 9.1 with NSX in VCF 9.1, https://knowledge.broadcom.com/external/article/449113.'
- 'To check: Section ''VMXNET3 on ESXi'': which Windows VMXNET3 counter carries the ring-full count (Packets Received Discarded, ifHCInDiscards, or none); Broadcom KB 324556 and KB 437897 name only the host view (vsish rxSummary, running out of buffers); a lab VM with a forced ring-full drop.'
status: draft
```

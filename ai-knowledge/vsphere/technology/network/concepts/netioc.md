# Network I/O Control (NetIOC)

## Purpose
- NetIOC allocates network bandwidth to network resource pools.
- Predefined resource pools (nine):
  - management traffic,
  - Fault Tolerance traffic,
  - iSCSI traffic,
  - NFS traffic,
  - vSAN traffic,
  - vMotion traffic,
  - vSphere Replication (VR) traffic,
  - vSphere Data Protection backup traffic,
  - virtual machine traffic.
- User-defined resource pools are also possible.
- Each resource pool is associated with a portgroup.
- Effect: guarantees bandwidth for specific needs, and stops one resource pool from affecting the others.
- vMotion tries to use all the bandwidth that it finds. A host that enters maintenance mode starts many vMotions at the same time, so such a burst can starve other traffic types that share the adapters.

## Version
- NetIOC version 3 (NetIOCv3), introduced in vSphere 6.0, allocates bandwidth at the level of the whole distributed switch. NetIOCv2 allocated at the physical adapter level.
- Performance Best Practices for vSphere 9.1 describes NetIOCv3 only.
- A new vDS in vSphere 9.1 uses NetIOCv3 by default.
- vDS switches upgraded from earlier versions may not be upgraded to NetIOCv3 automatically.

## Scope
- NetIOC controls transmit traffic only. It does not limit receive traffic.
- Traffic shaping sets average bandwidth, peak bandwidth and burst size on switches and port groups. It shapes outbound traffic only on a standard switch and its port groups, and both directions on a distributed switch and its port groups (Performance Best Practices for vSphere 9.1, p. 46). Where traffic shaping and a Network I/O Control limit meet: [`vsphere/architecture/resource-controls`](../../../architecture/resource-controls.md), section Controls per resource.
- DRS includes NetIOC bandwidth reservations in its load-balancing calculations. See [`vsphere/object-types/cluster/concepts/drs-overview`](../../../object-types/cluster/concepts/drs-overview.md).

## Shares
- A share gives a proportion of the physical link bandwidth: the pool's shares divided by the total shares.
- Unused bandwidth from a pool or vNIC is available to other consumers on the same physical NIC.

## Reservations
- A reservation guarantees a minimum bandwidth, in Mb/s, for a resource pool or a vNIC.
- Total reservations are limited to 75% of the capacity of the underlying physical adapter.
- Unused reservation is available to other consumers on the same physical NIC.

## Limits
- A limit sets a maximum bandwidth, in Mb/s or Gb/s, per physical NIC through a vDS.
- Limits are enforced even if the vDS is not saturated.
- If usage is below the limit, the unused bandwidth is available to other consumers on the same physical NIC.

## Advanced performance options
- By default, NetIOC scales the number of hardware transmit queues with link speed: one hardware queue on the NIC for each 12.5 Gb/s of link speed.
- Multiple vNICs or vmknics can spread traffic across multiple hardware transmit queues on one physical NIC.
- Benefit: can improve performance, especially for small packets and high packet rates.

## HClock Multiqueue (p. 48)
- Activation: `esxcli system settings advanced set -i <0|1|2> -o /Net/NetSchedHClkMQ` (Performance Best Practices for vSphere 9.1, p. 48).
  - 0: deactivated,
  - 1: activated without automatic scaling,
  - 2: activated with automatic scaling (default).
- With value 1, the maximum number of hardware transmit queues is set by `/Net/NetSchedHClkMaxHwQueue` (default 2).
- After a change, take each physical NIC down and up again: `esxcli network nic down -n vmnicX`, then `esxcli network nic up -n vmnicX`.
- Once activated, `NetSchedHClkMaxHwQueue` determines how many hardware transmit queues can be used.
- A switch that was upgraded from an older version can still be below NetIOC version 3.
- A limit applies even when the switch is not saturated.
- Without Network I/O Control, or below version 3, nothing divides a full uplink between the traffic types.
- A limit on a traffic type applies also when the uplinks are not busy.
- The Network Offloads compatibility setting turns Network I/O Control off, so nothing protects a port group from its neighbours.

## Misconceptions
- "NetIOC limits receive traffic" → NetIOC controls transmit only.
- "A reservation can be set to the full adapter capacity" → total reservations are limited to 75% of the adapter capacity.
- "A share guarantees bandwidth" → shares divide the link only among consumers that want bandwidth. Reservations are the guarantee.
- "An upgraded vDS uses NetIOCv3" → a switch upgraded from an earlier version is in some cases not upgraded to NetIOCv3 automatically.
- "Traffic shaping on a standard switch limits what a VM receives" → a standard switch shapes outbound traffic only; a distributed switch shapes both directions.

## Metadata
```yaml
id: vsphere/technology/network/concepts/netioc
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
- ClusterComputeResource
internal_derive: []
related:
- vsphere/technology/network/concepts/passthrough-and-offload
- vsphere/technology/network/configuration/rss-and-interrupt-coalescing
- vsphere/object-types/cluster/concepts/drs-overview
- vsphere/technology/network/concepts/nic-teaming
source:
  document: Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: ESX Networking Considerations > Network Traffic Shaping (p. 46); Network I/O Control (NetIOC) (pp. 47-48)
corrections: []
review_notes: []
status: draft
```

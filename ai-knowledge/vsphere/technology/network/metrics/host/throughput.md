# ESXi Network Throughput and Packets

## Scope
- vSphere Client shows physical NICs only, not virtual network traffic.
- Metrics exist per vmnic and per host. Host ≈ sum of vmnics; small variance.
- vCenter and VCF Operations have no metrics for standard switches and their port groups. Look at each parent host; a dashboard can cycle through hosts.
- Relevance for operations: capacity (vmnic throughput per direction against the link speed) and performance troubleshooting (packet rate and packet size). Not alerted: a network has no clear 100% ([`vsphere/object-types/esxi/esxi-alerts`](../../../../object-types/esxi/esxi-alerts.md), section Not alerted).

## Counters
- Kilobytes per second (KBps, 1 KB = 1,024 bytes): Data receive rate, Data transmit rate, Usage. The chart title can say Mbps; the counters are KBps ([`vsphere/tools/vsphere-client/vcenter-statistics`](../../../../tools/vsphere-client/vcenter-statistics.md), section Units). Duplicate metrics exist; the reason is unclear.
- Usage rate = receive + transmit. With full duplex it can exceed the physical link speed.
- Packets per second: receive, transmit.
- List all vmnics in a table to find which one to plot.
![Usage rate is the sum of receive and transmit](../../images/esxi-network-usage-rate-equals-receive-plus-transmit.png)

## Packet size
```text
Average packet size (bytes) = rate (KBps) × 1,024 / packets per second
```
- A large change across the environment is worth investigating.

## Unusual packets
- Broadcast and multicast counters exist. Hosts and VMs should have minimal broadcast and multicast.

## Misconceptions
- "Usage rate above link speed is impossible" → it adds both directions.
- "The team has room, so no uplink is full" → the average hides one full uplink. Read each vmnic.

## Metadata
```yaml
id: vsphere/technology/network/metrics/host/throughput
retriever_guide: metric-meaning
scope: vsphere
technology:
- network
pillar:
- performance
- capacity
product:
- vsphere
object:
- HostSystem
metric_class: consumption
internal_derive:
- vsphere/technology/network/concepts/network-characteristics
- sp5-framework/observability/units
- vsphere/architecture/provider-consumer
same_name:
- vsphere/technology/network/metrics/virtual-motherboard/throughput
same_meaning: []
related:
- vsphere/technology/storage/concepts/ip-storage-network-accounting
- vsphere/technology/network/metrics/virtual-motherboard/throughput
- vsphere/technology/network/metrics/host/packets-dropped
images:
  - path: ../../images/esxi-network-usage-rate-equals-receive-plus-transmit.png
    product: [vsphere]
    object: [HostSystem]
    metric: ['ESXi Network Usage Rate', 'ESXi Network Data Receive Rate', 'ESXi Network Data Transmit Rate']
    image_type: timeline
source:
  document: Knowledge base; vSphere 9.1 documentation, Hosts > Network Rate (Mbps) (pp. 2078-2079)
  path: Network > ESXi > ESXi intro; Consumption Metrics; Unusual Packets
corrections: []
review_notes: []
status: draft
```

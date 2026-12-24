# VM Network Packets (transmitted and received)

## Meaning
- Count of packets in the sampling window, per direction.
- Packets transmitted counts only packets sent successfully. Dropped packets are excluded.
- Includes broadcast and multicast.
- Per vNIC and per VM; with one vNIC the two values are equal ([`vsphere/technology/network/metrics/vm-network-metrics`](../vm-network-metrics.md), section Instances).
- Relevance for operations: performance troubleshooting: the packet rate, not the bandwidth, sets the CPU cost of network work, as in network VMs (firewalls, routers) and broadcast storms ([`vsphere/technology/network/vm-network-slow`](../../vm-network-slow.md), step 2.2). Not alerted: a packet rate has no clear 100%.

## Formula
```text
Packets transmitted per second = Total Packets Transmitted / 300   (VCF Operations 5-minute interval)
```

## Impact
- Each packet costs CPU. Bandwidth can remain while packets per second saturate.
- Example outage: 700,000 packets per second used only 800 Mbps. The broadcast packets were 60 bytes, not 1,500.
![Packets transmitted excludes dropped packets](../../images/network-packets-transmitted-excludes-dropped.png)

## Misconceptions
- "Low Mbps means low network load" → check packets per second.
- "Packets Transmitted counts every packet the Guest OS sent" → it counts only the packets sent successfully; the dropped ones are in VM Network Packets Dropped ([`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](packets-dropped.md)).

## Metadata
```yaml
id: vsphere/technology/network/metrics/virtual-motherboard/packets
retriever_guide: metric-meaning
scope: vsphere
technology:
- network
pillar:
- performance
product:
- vsphere
object:
- VirtualMachine
layer:
- virtual-motherboard
metric_class: consumption
internal_derive:
- vsphere/technology/network/metrics/vm-network-metrics
- vsphere/technology/network/concepts/network-characteristics
- sp5-framework/observability/units
same_name:
- vsphere/technology/network/metrics/distributed-switch/packets
same_meaning: []
related:
- vsphere/technology/network/metrics/virtual-motherboard/throughput
- vsphere/technology/network/metrics/virtual-motherboard/packets-dropped
images:
  - path: ../../images/network-packets-transmitted-excludes-dropped.png
    product: [vsphere]
    object: [VirtualMachine]
    metric: ['VM Network Packets Transmitted', 'VM Network Transmit Packets Dropped']
    image_type: timeline
source:
  document: Knowledge base
  path: Network > VM > Overview; Consumption Metrics
corrections: []
review_notes: []
status: draft
```

# Datastore Storage I/O Control metrics

## Meaning
- Datastore-wide counters computed by Storage I/O Control (SIOC). They span all hosts and VMs on the datastore, unlike the host datastore counters.
- All show 0 when SIOC is deactivated on the datastore.
- Statistics level 3. Not stored at the default level 1.
- Storage I/O Control components are deprecated as of VCF 9.0. The counters still appear in the vSphere 9.1 charts. From VCF 9.0 SIOC honours only IOPS limits; it ignores shares and reservations (Broadcom KB 385396).
- Relevance for operations: performance troubleshooting of a shared datastore, only when SIOC is enabled and statistics level 3 is collected: Normalized Latency and VM observed latency compare the device with what the VMs see, across all hosts. Not for capacity or alerting: the components are deprecated from VCF 9.0 and read 0 when SIOC is off.

| Counter | Chart label | Unit, rollup | Meaning |
|---|---|---|---|
| sizeNormalizedDatastoreLatency | Storage I/O Control Normalized Latency | µs, Average | Weighted device response time across all hosts and VMs. |
| datastoreIops | Storage I/O Control Aggregate IOPs | Number, Average | IOPS on the datastore, summed over all hosts and VMs. |
| siocActiveTimePercentage | Storage I/O Control Activity | %, Average | Share of time SIOC actively throttled to control latency. |
| datastoreVMObservedLatency | VM observed latency per Datastore | µs, Latest | Average datastore latency as the VMs see it. |

## Formula
```text
Normalized Latency = sum(device latency x IO count) / sum(IO count), adjusted for IO size, over all hosts and VMs
```

## Includes / excludes
- Normalized Latency includes: device-level latency only.
- Normalized Latency excludes: queuing in the hypervisor storage stack (kernel) and inside the VM.
- Normalized Latency discounts high latency caused by large IOs, so large-block workloads do not make the datastore look slower than it is.
- VM observed latency includes what sits between the VM and the device, so it is higher than Normalized Latency on a congested host.

## Reason
- SIOC detects congestion from the device latency of the whole datastore, not of one host. One host cannot see the IO of the others.
- Weighting by IO count stops an idle host with a few slow IOs from dominating the value.
- With SIOC enabled, Host Maximum Queue Depth per datastore can change over time when congestion is detected at the array. See [`vsphere/technology/storage/metrics/host/datastore`](../host/datastore.md).
- Activity above 0 means SIOC was throttling. From VCF 9.0 shares no longer decide which VM gets the IO: High disk shares do not protect a VM from a VM on another host; an IOPS limit on the noisy VM's disks does.
- The normalized latency holds only the device latency over all hosts, so comparing it with the latency that the VMs observe separates the device from the layers above it.

## Misconceptions
- "Normalized Latency is low, so VMs see low latency" → it excludes kernel queuing. Compare with VM observed latency.
- "Normalized Latency equals the host DAVG" → it is size-adjusted and weighted over all hosts.
- "All SIOC charts at 0, so no congestion" → check whether SIOC is enabled and the statistics level is 3 or higher.
- "Aggregate IOPs from one host's chart" → one host shows only its own share; this counter covers all hosts.
- "Give the critical VM High disk shares and SIOC protects it" → from VCF 9.0 SIOC ignores shares; limit the noisy VM.

## Metadata
```yaml
id: vsphere/technology/storage/metrics/datastore/storage-io-control
retriever_guide: metric-meaning
scope: vsphere
technology:
- storage
pillar:
- performance
product:
- vsphere
object:
- Datastore
instance:
- aggregate
metric_class: contention
internal_derive:
- vsphere/technology/storage/concepts/esxi-storage-latency-stack
same_name: []
same_meaning: []
related:
- vsphere/technology/storage/metrics/host/datastore
- vsphere/technology/storage/metrics/virtual-motherboard/datastore
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/tools/vsphere-client/vcenter-statistics
source:
  document: VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number); Broadcom KB 385396
  path: vSphere Monitoring and Performance > Overview Performance Charts > Datastores and Datastore Clusters > Storage I/O Control Normalized Latency, Aggregate IOPs, Activity, Maximum Queue Depth per Host, Virtual Machine Observed Latency per Datastore (pp. 2048-2053); vSphere Resource Management > Manage Storage I/O Resources with vSphere (p. 1886)
corrections: []
review_notes:
- 'To check: Section ''Includes / excludes'': VM observed latency is higher than Normalized Latency on a congested host, inferred from the two definitions (vSphere 9.1 documentation, pp. 2049, 2053: Normalized Latency leaves out the hypervisor queues; VM observed latency is the datastore latency the VMs observe). It may explain the gap in vsphere/technology/storage/metrics/host/datastore, section Counters.'
status: draft
```

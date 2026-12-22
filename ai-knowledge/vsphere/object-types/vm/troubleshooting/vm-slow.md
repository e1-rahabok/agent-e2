# Users say the VM is slow

## Symptom
- Users or the application owner report that a VM (and its application) is slow. A complaint starts the reactive process: no health check first.
- No metric has been named yet, and users rarely tell the Guest OS from the VM. Establish the facts first, then explain them; do not jump to a cause.
- Unreachable or failing is down: the availability process, not this flow.

## Flow
```mermaid
flowchart TD
  subgraph Problem
    S1[1. VM Performance (%)]
    S2[2. CPU Ready]
    S3[3. CPU Co-stop]
    S4[4. Memory latency]
    S5[5. Disk read latency]
    S6[6. Disk write latency]
    S7[7. Outstanding IO]
    S8[8. Network transmit drops]
    S9[9. Network receive drops]
    S10[10. CPU Run]
    S11[11. CPU Usage]
    S12[12. Memory Consumed]
    S13[13. Disk IOPS]
    S14[14. Disk throughput]
    S15[15. Network throughput]
  end
  S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 & S9 & S10 & S11 & S12 & S13 & S14 & S15 --> S16[16. Active alerts]
  S16 --> S17[17. Technology flows for the metrics that are not green]
  S17 -.-> H1[CPU flow]
  S17 -.-> H2[Memory flow]
  S17 -.-> H3[Storage flow]
  S17 -.-> H4[Network flow]
  S17 -.-> H5[Windows flow]
  S17 -.-> H6[Linux flow]
  S17 --> S18[18. VMware Tools]
  S18 --> S19[19. Virtual hardware version]
  S19 --> S20[20. Guest OS version]
  S20 --> S21[21. Events and tasks of known impact]
  S21 --> S22[22. Catch-all events and tasks]
  S22 --> S23[23. Log]
  S23 --> S24[24. Known bug]
  S24 --> END[Stop: the cause is outside the VM, say so]
  click H1 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high.md" "VM CPU Contention or Latency is high" _blank
  click H2 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/vm-memory-latency-high.md" "VM memory latency (contention) is high" _blank
  click H3 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-performance-checks.md" "VM disk latency is high" _blank
  click H4 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/vnic-rx-drops.md" "vNIC receive drops" _blank
  click H5 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank
  click H6 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/guest-os/system/troubleshooting/linux-os-slow.md" "Linux is slow" _blank
```

## Checks, in order
Steps 1 to 15 are independent: read them in any order, then read every result before step 16. Each metric step names the `kpi` row of `catalog/thresholds-performance` it is read against.

1. VM Performance (%) (VirtualMachine). Read VM Performance (%). Start from the KPI and its colour bands ([`vsphere/object-types/vm/vm-performance`](../vm-performance.md)): it shows how bad the VM is, and which counter pulls it down. → step 16.
2. CPU Ready (VirtualMachine). Read VM CPU Ready. Peak of the window, at the 20-second peak, not the 5-minute or daily average ([`vcf-operations/features/peak-20-second-metrics`](../../../../vcf-operations/features/peak-20-second-metrics.md)). Row `VirtualMachine/CPU Ready`. → step 16.
3. CPU Co-stop (VirtualMachine). Read VM CPU Co-stop. Peak of the window, read against VM CPU Run. Row `VirtualMachine/CPU Co-Stop`. → step 16.
4. Memory latency (VirtualMachine). Read VM Memory Latency. VCF Operations calls it Memory Contention. Row `VirtualMachine/Memory Wait`. → step 16.
5. Disk read latency (VirtualMachine). Read VM Disk Latency. The read latency of each virtual disk, at the peak ([`vsphere/technology/storage/metrics/virtual-motherboard/disk-latency`](../../../technology/storage/metrics/virtual-motherboard/disk-latency.md)). Row `VirtualMachine/Disk Latency`. → step 16.
6. Disk write latency (VirtualMachine). Read VM Disk Latency. The write latency of each virtual disk, at the peak. Row `VirtualMachine/Disk Latency`. → step 16.
7. Outstanding IO (VirtualMachine). Read VM Virtual Disk Outstanding IO. Outstanding IO of each virtual disk ([`vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io`](../../../technology/storage/metrics/virtual-motherboard/outstanding-io.md)). Read it with the latency of steps 5 and 6: a long queue with high latency means the disk cannot keep up. → step 16.
8. Network transmit drops (VirtualMachine). Read VM Network Packets Dropped. The transmit drops. The KPI reads transmit drops ([`vsphere/technology/network/metrics/virtual-motherboard/packets-dropped`](../../../technology/network/metrics/virtual-motherboard/packets-dropped.md)). Row `VirtualMachine/Network Dropped Tx`. → step 16.
9. Network receive drops (VirtualMachine). Read VM Network Packets Dropped. The receive drops. The KPI leaves them out (too many false positives), so they have no row. → step 16.
10. CPU Run (VirtualMachine). Read VM CPU Run. The time the VM ran on a CPU, the work done. Row `VirtualMachine/CPU Run`. → step 16.
11. CPU Usage (VirtualMachine). Read VM CPU Usage. Consumption, which includes Turbo ([`vsphere/technology/cpu/metrics/comparisons/consumption-metrics`](../../../technology/cpu/metrics/comparisons/consumption-metrics.md)). Very high consumption can cause the contention of steps 2 and 3. → step 16.
12. Memory Consumed (VirtualMachine). Read VM Memory Consumed. Memory the VM holds on the host. Very high consumption can cause the memory latency of step 4. → step 16.
13. Disk IOPS (VirtualMachine). Read VM Disk IOPS. The IO rate of each virtual disk. A rate flat at a round number points to an IOPS limit. → step 16.
14. Disk throughput (VirtualMachine). Read VM Disk (device level). The data rate of the VM at the device. → step 16.
15. Network throughput (VirtualMachine). Read VM Network Throughput. The data rate of each vNIC. → step 16.
16. Active alerts (VirtualMachine). The vCenter alarms and the VCF Operations alerts on the VM, its host and its datastores in the window. The platform has already drawn a conclusion; read it before the settings. An alert on the VM is a symptom, and its text may name the cause. → step 17.
17. Technology flows (VirtualMachine). Open the flow of each metric that is not green. CPU Ready, Co-stop, Run or Usage → [`vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high`](../../../technology/cpu/troubleshooting/vm-cpu-contention-high.md). Memory latency or Memory Consumed → [`vsphere/technology/memory/vm-memory-latency-high`](../../../technology/memory/vm-memory-latency-high.md). Disk latency, outstanding IO, IOPS or throughput → [`vsphere/technology/storage/troubleshooting/vm-storage-performance-checks`](../../../technology/storage/troubleshooting/vm-storage-performance-checks.md). Network receive drops → [`vsphere/technology/network/vnic-rx-drops`](../../../technology/network/vnic-rx-drops.md). A wait inside the Guest OS, with the VM counters green on Windows → [`guest-os/system/troubleshooting/ms-windows-slow`](../../../../guest-os/system/troubleshooting/ms-windows-slow.md); on Linux → [`guest-os/system/troubleshooting/linux-os-slow`](../../../../guest-os/system/troubleshooting/linux-os-slow.md). Those flows hold the limits, shares, reservations and the other causes of their technology. → step 18.
18. VMware Tools (VirtualMachine). Version and running status against the version the ESXi build supports ([`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md)). An old or stopped Tools slows the virtual devices and the memory reclaim. → step 19.
19. Virtual hardware version (VirtualMachine). The version of the VM against the ESXi version and the other VMs of the cluster ([`vsphere/object-types/vm/configuration/vm-configuration-review`](../configuration/vm-configuration-review.md)). A VM on an old version misses the newer virtual devices; a version above the host's stops the VM from moving. → step 20.
20. Guest OS version (VirtualMachine). The guest OS type and its version against the VMware compatibility guide ([`vsphere/architecture/vm-vs-guest-os`](../../../architecture/vm-vs-guest-os.md)). An unsupported Guest OS can run without the drivers the virtual hardware needs. → step 21.
21. Events and tasks of known impact (VirtualMachine). A snapshot taken or consolidated ([`vsphere/technology/storage/concepts/snapshot-impact`](../../../technology/storage/concepts/snapshot-impact.md)), a vMotion and its stun ([`vsphere/object-types/vm/vmotion`](../vmotion.md)), an HA restart, a VMware Tools or hardware upgrade. Each has a documented impact; read it against the time of the slowness. → step 22.
22. Catch-all events and tasks (VirtualMachine). Search the vCenter events and tasks of the window for changes no step above covers: a change after a vCenter or ESXi update, a reconfiguration, a power operation. An expert reads the impact. The chance of a hit is low because slowness rarely leaves an event. → step 23.
23. Log (VirtualMachine). Search the log of the VM (vmware.log, in the VM folder on its datastore) and the vmkernel log of its host for errors and warnings with the name of the VM, in the window. The log of the Guest OS is another realm, read in its own flow, and the vCenter Server log is not read: vCenter runs no VM. The chance of a hit is low because slowness rarely leaves a log line. → step 24.
24. Known bug (VirtualMachine). Search Broadcom knowledge base articles for known bugs of the VMware Tools, virtual hardware and ESXi build versions, with the symptom words of the complaint. Known bugs are mostly configuration, an older version or an incompatible setting. Nothing found in any step → the cause is outside the VM and its host: the application, a dependency or the network beyond the host. Say so; vSphere has no counter for it.

## Order rationale
- The window and the Guest OS quantification are the symptom's input, not steps: no vSphere counter is read before the application team has named the window.
- The problem steps are metrics only, one for each, and independent. Contention (steps 1 to 9) says how bad and where; consumption (steps 10 to 15) says whether the VM's own demand explains it.
- Alerts come first among the causes: the platform has already reached a conclusion, which is cheaper to read than to rebuild.
- The technology flows come next, for the metrics that are not green. They hold the limits, shares, reservations and the other causes of one technology.
- The VM settings that cut across technologies follow, one for each: Tools, hardware version, Guest OS version. Events and tasks of known impact come after the settings, because the settings are cheaper to read.
- Catch-all events, the log and the knowledge base come last, the same for every object. Their chance of a hit is low, and an expert reads them.
- Many VMs slow at once is a question of the parent flow (host, cluster, pool, datastore, port group), not of this flow: a Level 2 flow is for one instance.

## Interpretation
- Contention on one resource → that resource's flow, then configuration, known bug and log for the cause.
- No VM contention, and the Guest OS flow found a wait inside the Guest OS → the Guest OS is short of vCPU or memory, or the application is the bottleneck.
- Contention and a configuration finding (a limit, an old version) → fix the configuration first.
- No contention, queues normal, configuration clean, no known bug, nothing in the logs → not a vSphere cause.

## Misconceptions
- "The VM's CPU Usage is 95%, so it is short of CPU" → Usage is consumption and includes Turbo; check Ready, Co-stop and Run first.
- "The daily chart is flat, so nothing happened" → read the 20-second peak in the complaint window.
- "The Guest OS run queue is high, so the host is overloaded" → the run queue is inside the Guest OS; check VM contention first.
- "Our SLA is met, so the VM is not slow" → an SLA is a monthly contract number, often on the wrong object (the cluster, not the VM); troubleshoot with the KPI.
- "Contention found, so the cause is the host" → a limit or an old version on the VM can cause it; check configuration and known bugs.
- "No vSphere counter is high, so the users are wrong" → the cause can be outside the VM; say what was checked and what is not visible.

## Metadata
```yaml
id: vsphere/object-types/vm/troubleshooting/vm-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- vsphere
- vcf-operations
- windows
- linux
object:
- VirtualMachine
steps:
- step: 1
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Performance (%)
  test: {compare: the colour bands of VM Performance (%)}
  then: {done: 16}
- step: 2
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM CPU Ready
  test: VirtualMachine/CPU Ready
  then: {done: 16}
- step: 3
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM CPU Co-stop
  test: VirtualMachine/CPU Co-Stop
  then: {done: 16}
- step: 4
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Memory Latency
  test: VirtualMachine/Memory Wait
  then: {done: 16}
- step: 5
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk Latency
  test: VirtualMachine/Disk Latency
  then: {done: 16}
- step: 6
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk Latency
  test: VirtualMachine/Disk Latency
  then: {done: 16}
- step: 7
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Virtual Disk Outstanding IO
  test: {compare: the other virtual disks of the VM and the latency of steps 5 and 6}
  then: {done: 16}
- step: 8
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Network Packets Dropped
  test: VirtualMachine/Network Dropped Tx
  then: {done: 16}
- step: 9
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Network Packets Dropped
  test: {compare: the packets received on the same vNIC}
  then: {done: 16}
- step: 10
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM CPU Run
  test: VirtualMachine/CPU Run
  then: {done: 16}
- step: 11
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM CPU Usage
  test: {compare: VM CPU Run and the CPU limit of the VM}
  then: {done: 16}
- step: 12
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Memory Consumed
  test: {compare: the configured memory of the VM}
  then: {done: 16}
- step: 13
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk IOPS
  test: {compare: the IOPS limit of the virtual disk and the other VMs on the datastore}
  then: {done: 16}
- step: 14
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Disk (device level)
  test: {compare: the other VMs on the datastore}
  then: {done: 16}
- step: 15
  phase: problem
  kind: metric
  object: VirtualMachine
  metric: VM Network Throughput
  test: {compare: the link speed of the vNIC and of the uplinks}
  then: {done: 16}
- step: 16
  phase: cause
  kind: alarm
  alarm: Alerts and alarms of the VM, its host and its datastores in the window
  object: VirtualMachine
  then: {otherwise: 17}
- step: 17
  phase: cause
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high
  handoffs:
  - {flow: vsphere/technology/memory/vm-memory-latency-high}
  - {flow: vsphere/technology/storage/troubleshooting/vm-storage-performance-checks, relationship: vm-ds}
  - {flow: vsphere/technology/network/vnic-rx-drops, relationship: vm-esxi}
  - {flow: guest-os/system/troubleshooting/ms-windows-slow, relationship: vm-gos}
  - {flow: guest-os/system/troubleshooting/linux-os-slow, relationship: vm-gos}
  then: {otherwise: 18}
- step: 18
  phase: cause
  kind: setting
  object: VirtualMachine
  path: guest.toolsVersionStatus2 and guest.toolsRunningStatus
  compare: the version supported by the ESXi build
  then: {otherwise: 19}
- step: 19
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.version
  compare: the ESXi version and the other VMs of the cluster
  then: {otherwise: 20}
- step: 20
  phase: cause
  kind: setting
  object: VirtualMachine
  path: config.guestId and guest.guestFullName
  compare: the VMware compatibility guide
  then: {otherwise: 21}
- step: 21
  phase: cause
  kind: event
  object: VirtualMachine
  window: the slow window
  search: snapshot created or consolidated, vMotion, HA restart, VMware Tools or virtual hardware upgrade
  then: {otherwise: 22}
- step: 22
  phase: closing
  kind: event
  object: VirtualMachine
  window: the slow window
  search: a change after a vCenter or ESXi update, a reconfiguration, a power operation
  then: {otherwise: 23}
- step: 23
  phase: closing
  kind: log
  file: vmware.log of the VM and the vmkernel log of its host
  object: VirtualMachine
  keywords: errors and warnings with the VM name, in the window
  unlikely: true
  then: {otherwise: 24}
- step: 24
  phase: closing
  kind: known-bug
  terms: VMware Tools, virtual hardware, ESXi build, symptom words
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/object-types/vm/configuration/vm-configuration-review
- vcf-operations/features/peak-20-second-metrics
- vsphere/object-types/cluster/cluster-slow
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/object-types/datastore/datastore-slow
- vsphere/object-types/distributed-port-group/port-group-slow
- vsphere/object-types/vm/vm-performance
- vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high
- vsphere/technology/memory/vm-memory-latency-high
- vsphere/technology/storage/troubleshooting/vm-storage-performance-checks
- vsphere/technology/network/vnic-rx-drops
- vsphere/technology/cpu/metrics/comparisons/consumption-metrics
- guest-os/system/troubleshooting/ms-windows-slow
- guest-os/system/troubleshooting/linux-os-slow
- vsphere/architecture/resource-controls
- vsphere/technology/storage/concepts/snapshot-impact
- vsphere/object-types/vm/vmotion
- vsphere/architecture/vm-vs-guest-os
- vsphere/technology/network/metrics/virtual-motherboard/packets-dropped
- vsphere/technology/storage/metrics/virtual-motherboard/disk-latency
- vsphere/technology/storage/metrics/virtual-motherboard/outstanding-io
related:
- vsphere/object-types/vm/vm-health-check
- vsphere/architecture/vm-vs-guest-os
source:
  document: Knowledge base
  path: n/a
corrections: []
review_notes:
- 'To check: the log file names of the closing log step (vmware.log, vmkernel, hostd, vobd, vpxd and the HA agent log) and the log sources of each object, against Broadcom TechDocs, section vSphere log files. No Agent E2 file names them yet; they are the usual files and have not been verified from a vendor page.'
status: draft
```

# Cluster is slow

## Symptom
- Cluster Performance (%) is yellow or worse, or several VMs of one cluster are slow in the same window, with or without contention ([`vsphere/object-types/vm/vm-slow`](../vm/vm-slow.md)).
- A cluster is a set of ESXi hosts and is not performing when one of its VMs faces contention, the same definition as a host ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). The score says what, and the steps below look for why.
- The cluster KPI quantifies contention, the work that waits. It does not measure speed, the work that runs slower. A cluster can be slow with the KPI green: the VMs run with no Ready or Co-stop, at a lower CPU frequency.
- This flow finds which VMs and which shared cause, of contention or of speed.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Alerts["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Score["2. Performance (%)"]
    S21["2.1 Cluster Performance (%)"]
  end
  subgraph Metrics["3. Metrics"]
    S31["3.1 Check CPU of the cluster"]
    S32["3.2 Check memory of the cluster"]
    S33["3.3 Check storage of the cluster"]
    S34["3.4 Check network of the cluster"]
  end
  subgraph Scope["4. Scope"]
    S41["4.1 What the affected VMs share, then the child flow"]
  end
  subgraph Config["5. Configuration"]
    S51["5.1 ESXi power policy of the hosts"]
    S52["5.2 BIOS power profile and C-states"]
    S53["5.3 DRS settings and rules"]
    S54["5.4 EVC mode"]
    S55["5.5 Host differences"]
  end
  subgraph Events["6. Events, logs and known bugs"]
    S61["6.1 Events and tasks of known impact"]
    S62["6.2 Catch-all events and tasks"]
    S63["6.3 Log"]
    S64["6.4 Known bug"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S41 ~~~ S51 ~~~ S52 ~~~ S53 ~~~ S54 ~~~ S55 ~~~ S61 ~~~ S62 ~~~ S63 ~~~ S64
  S41 -->|the slow VMs share a host| TA(["Next object: ESXi host is slow"])
  S41 -->|the slow VMs share a resource pool| TB(["Next object: Resource pool is slow"])
  click LS31 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
  click LS32 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
  click LS33 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md" "Cluster Storage slow" _blank
  click LS34 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
  S31 -->|always| LS31(["Details: Cluster CPU slow"])
  S32 -->|always| LS32(["Details: Cluster Memory slow"])
  S33 -->|always| LS33(["Details: Cluster Storage slow"])
  S34 -->|always| LS34(["Details: Cluster Network slow"])
  class LS31,LS32,LS33,LS34,TA,TB detail
```

## Checks
Steps of one section, such as 3.1 and 3.2, are independent: do them together. Step 2.1 reads a metric. Steps 3.1 to 3.4 each open the flow of one technology. That flow compares the metrics of the technology with the `kpi` rows of `catalog/thresholds-performance`. The depth row is the worst VM. The breadth row is the 90th percentile of the VMs. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Alerts

1.1 Active alerts (ClusterComputeResource).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the cluster, its hosts and its datastores.
   - See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If there is an alert, report its text and its time as a symptom. Its text can name the cause.
   - If there is no alert, continue. No alert does not clear the cluster.

### 2. Performance (%)
Do this phase in every case.

2.1 Cluster Performance (%) (ClusterComputeResource).
   - Read Cluster Performance (%), the score of the cluster, and its colour band. See [`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md).
   - Read the band of each of its counters, and note each counter that is not green. Report the result of that technology first. Do steps 3.1 to 3.4 in every case, also when all the bands are green.

### 3. Metrics
Do this phase in every case.

3.1 CPU slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](../../technology/cpu/troubleshooting/cluster-cpu-slow.md). It reads the worst and the 90th percentile VM CPU Ready and VM CPU Co-stop, the host speed, the inter-host imbalance and the vSAN CPU Ready. It also checks the other CPU causes.
   - If the vSAN CPU Ready is high in that flow, it is a possible cause of high storage latency. Advise the VMware admin to reduce the load of the busy host.

3.2 Memory slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/memory/cluster-memory-slow`](../../technology/memory/cluster-memory-slow.md). It reads the worst and the 90th percentile memory wait of the VMs, NVMe wait included, the guests that page under a balloon, and the memory that the hosts reclaimed. It also checks the memory causes.

3.3 Storage slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../../technology/storage/troubleshooting/cluster-storage-slow.md). It reads the worst and the 90th percentile VM Disk Latency, and finds what the slow VMs share. It also checks the storage causes.

3.4 Network slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/network/cluster-network-slow`](../../technology/network/cluster-network-slow.md). It reads the error packets, the dropped packets and the throughput of the hosts. It also checks the network causes.
   - If the hosts have error packets, advise the VMware admin to compare the driver and the firmware of the vmnic with the compatibility guide.

### 4. Scope
Do this phase in every case. Read the results of sections 2 and 3 first.

4.1 What the affected VMs share (ClusterComputeResource).
   - Read the depth rows and the breadth rows of Cluster Performance (%). Depth means that a few VMs are slow. Breadth means that many VMs are slow. Depth and breadth are the two ends of one scale, so a case can be between them.
   - If the depth rows are not green and the breadth rows are green, less than 10% of the VMs are slow, and these worst VMs are the cause. Open the flow of their host → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), or of their resource pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - If the breadth rows are not green, read the host, the datastore, the resource pool, the port group and the settings of each slow VM before you open another flow. What most of the slow VMs have in common is what they share.
   - If the slow VMs share a host, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - If the slow VMs share a resource pool, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - If the slow VMs share a datastore, use the result of step 3.3. If they share a port group, use the result of step 3.4.
   - If the slow VMs share a setting, the setting is a possible cause. Name it and the VMs that have it.
   - If all the rows are green and the VMs are still slow, contention is not the reason. Read the host speed in the CPU flow of step 3.1.

### 5. Configuration
Do this phase in every case.

5.1 ESXi power policy (HostSystem).
   - Read the power policy of each host. See [`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md).
   - If the policy is Low Power, or a Custom policy that lowers the frequency, read the host speed in the Cluster CPU slow flow. A host speed below the base frequency shows that the policy held the host back.
   - If the policy is Balanced, it is a cause only for a latency-sensitive workload that needs High Performance.
   - Compare the policies of the hosts in the cluster. If they are different, this is a possible cause of one host that is slower than its peers. Advise the VMware admin to set the same policy on all the hosts.
   - If the VMs are slow with no Ready or Co-stop and the host frequency is far below the base, advise the VMware admin to set the policy back to Balanced, the default, and the BIOS to OS controlled, and then to read %A/MPERF again. Recommend High Performance only for a workload that needs it.

5.2 BIOS power profile and C-state settings (HostSystem).
   - Read the power profile and the C-state settings in the BIOS. See [`vsphere/object-types/esxi/configuration/bios-settings`](../esxi/configuration/bios-settings.md) and [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md).
   - If the power profile is not OS controlled, ESXi cannot manage the power. If the host speed is also below the base frequency, the profile is a possible cause. Advise the VMware admin to set the BIOS to OS controlled.
   - If deep C-states are active, they are a possible cause only for a latency-sensitive workload. Do not recommend to deactivate them for other workloads.
   - Read the power cap and the event log of the management controller. No setting in ESXi shows a power cap.
   - If a power cap is active, it is a possible cause: it can force the lowest clock, for example after a lost power supply (Broadcom KB 434870, 431738). Advise the VMware admin to correct the reason for the cap.

5.3 DRS settings and rules (ClusterComputeResource).
   - Read the automation level and the migration threshold of DRS. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md).
   - If DRS is off, in manual mode or partially automated, no running VM moves without a person. Partially automated DRS only places a VM at power-on. If one host is busy while the cluster has room, this is a possible cause. Advise the VMware admin to review the automation level.
   - If the migration threshold is conservative, only mandatory moves happen. If one host is busy while the cluster has room, this is a possible cause. Advise the VMware admin to move the threshold toward Aggressive.
   - Read the VM-host and VM-VM affinity rules. If a rule ties many VMs to few hosts and these VMs are the slow VMs, the rule is a possible cause. Advise the VMware admin to review the rule.
   - If one host is oversubscribed while the cluster has room, something keeps the VMs there. Read each blocker in [`vsphere/object-types/cluster/concepts/drs-overview`](concepts/drs-overview.md), section DRS blockers, for the VMs of that host. Each one that applies is a possible cause.
   - Read the shares of the VMs that are siblings of a resource pool. Compare the shares per vCPU of each of these VMs with the shares per vCPU of the running VMs in the pool.
   - If the VMs of the pool are slow and have fewer shares per vCPU than the sibling VMs, the hierarchy is a possible cause. Advise the VMware admin to place these VMs in a pool, so that each level holds only pools or only VMs.
   - If a few VMs have much larger shares per vCPU than the slow VMs, and the hosts are busy, the shares are a possible cause. Advise the VMware admin to review the shares.
   - If the busy hosts have a datastore or a network that other hosts do not have, read step 5.5.

5.4 EVC mode (ClusterComputeResource).
   - Read the EVC mode of the cluster (Enhanced vMotion Compatibility): Configure, VMware EVC. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md), section EVC mode.
   - Read the newest EVC mode that the CPU of each host supports: the property `vCommunity|Configuration|Max EVC` of the host, which the VCF vCommunity Adapter publishes, or `summary.maxEVCModeKey` of the host in the vSphere API. The oldest of these modes is the newest mode that the cluster can have.
   - Compare the EVC mode of the cluster with that mode.
   - If the EVC mode of the cluster is behind that mode, advise the VMware admin to raise it, and then to power each VM off and on.
   - If the EVC mode of the cluster equals that mode and some hosts have a newer CPU, the oldest hosts hold the mode down. The VMs on the newer hosts do not see the newer features until the oldest hosts leave the cluster.
   - In the VMs tab of the cluster, read the column EVC CPU Mode for each slow VM. Compare it with the EVC mode of the cluster.
   - If the column is empty, the VM is powered off and has no EVC mode of its own. It takes the mode of the cluster at power-on.
   - If a powered-on VM is behind, it has an EVC mode of its own, or it keeps the mode that it had at power-on. The column does not tell the two apart while the VM runs.
   - One power-off corrects both. Advise the VMware admin to agree the time with the owner of the VM, to power the VM off, and to read the VM, Configure, VMware EVC. A restart of the Guest OS is not enough. For a powered-off VM, this pane shows only the EVC mode that is set on the VM itself.
   - If the pane shows an EVC mode, the VM has a mode of its own. Advise the VMware admin to raise it, but not above the mode of the cluster, because the VM then fails to power on. The admin then powers the VM on.
   - If the pane shows that EVC is deactivated, the VM has no mode of its own. Advise the VMware admin to power the VM on. It takes the mode of the cluster.
   - If EVC is off, or the mode equals the CPU of all the hosts, the EVC mode of the cluster is not the cause. A VM that is behind can still be slow.
   - An old EVC mode slows only software that uses a CPU feature that the mode hides, such as encryption that needs AES-NI. If the slow VMs do not run such software, the EVC mode is not the cause.

5.5 Host configuration differences (HostSystem).
   - Compare the datastores and the networks of the hosts. If one is missing on a host, DRS cannot move a VM that uses it to that host. If another host is busy, this is a possible cause. Advise the VMware admin to connect every host to the same datastores and networks. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../esxi/configuration/esxi-configuration-review.md).
   - Compare the BIOS, the power policy, the drivers and the firmware of the hosts.
   - If one host is slower than its peers and its power policy, BIOS profile, drivers or firmware are different, advise the VMware admin to make the host identical to its peers.
   - If the hosts are the same in all of these, a difference between the hosts is not the cause.

### 6. Events, logs and known bugs
Do this phase in every case. The known come first, then the closing steps.

6.1 Events and tasks of known impact (ClusterComputeResource).
   - Search the events and tasks of the cluster for an HA failover or restart, and for a burst of DRS migrations.
   - Search for a host that is in maintenance mode or disconnected, and for a host that lost a path.
   - If a host left the cluster, the other hosts carried its VMs. If these hosts are busy in the slow period, the lost capacity is a possible cause.
   - Compare the time of each event or task with the slow period. See [`vsphere/architecture/tasks-and-events`](../../architecture/tasks-and-events.md), section Reading them in a troubleshooting flow.
   - If one is at the start of the slow period, it is a possible cause. Report it with its time and its documented remediation.

6.2 Catch-all events and tasks (ClusterComputeResource).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers, such as a change after a vCenter or ESXi update, a cluster reconfiguration, a host that was added or removed.
   - If there is a change, report it and its time, for the VMware admin to interpret. Do not recommend a remediation for it.
   - If there is none, report that no change was found.

6.3 Log (ClusterComputeResource).
   - A cluster has no log of its own. Search the vCenter Server log for the DRS and HA entries of the cluster in the slow period.
   - Search the HA agent log of the hosts in the slow period.
   - If there is an entry, report it and its time. If there is none, the log does not rule out a cause.

6.4 Known bug (ClusterComputeResource).
   - Search the Broadcom knowledge base for known bugs of the vCenter and ESXi builds, DRS and HA, and of the driver and firmware versions of the hosts. Add the words of the complaint.
   - If no search result is given, name the search terms, so that the VMware admin can search. Do not name a bug from memory.
   - If no step found a cause, say that the cause is outside the cluster.
## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-slow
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
object:
- ClusterComputeResource
steps:
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the cluster, its hosts and its datastores in the window
  object: ClusterComputeResource
- step: '2.1'
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: Cluster Performance (%)
  test: {compare: the colour bands of Cluster Performance (%)}
- step: '3.1'
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
- step: '3.2'
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/cluster-memory-slow
- step: '3.3'
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/cluster-storage-slow
- step: '3.4'
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/cluster-network-slow
- step: '4.1'
  phase: cause
  kind: handoff
  flow: vsphere/object-types/esxi/esxi-slow
  relationship: cluster-esxi
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: cluster-rp}
- step: '5.1'
  phase: cause
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  compare: the other hosts of the cluster
- step: '5.2'
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  compare: the other hosts of the cluster
- step: '5.3'
  phase: cause
  kind: setting
  object: ClusterComputeResource
  path: DRS configuration and rules
  compare: the cluster configuration review
- step: '5.4'
  phase: cause
  kind: setting
  object: ClusterComputeResource
  path: summary.currentEVCModeKey, and EVC CPU Mode (column of the VMs tab; runtime.minRequiredEVCModeKey is the nearest property of the vSphere API) for its VMs
  compare: the newest EVC mode that all the hosts support (the oldest summary.maxEVCModeKey of the hosts)
- step: '5.5'
  phase: cause
  kind: setting
  object: HostSystem
  path: Storage and network connectivity, BIOS, drivers and firmware
  compare: the other hosts of the cluster
- step: '6.1'
  phase: cause
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: HA failover or restart, DRS migrations, host maintenance mode or disconnect, lost path
- step: '6.2'
  phase: closing
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: a change after a vCenter or ESXi update, a cluster reconfiguration, a host added or removed
- step: '6.3'
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the cluster and the HA agent log of its hosts
  object: ClusterComputeResource
  keywords: DRS and HA entries with the cluster name, in the window
  unlikely: true
- step: '6.4'
  phase: closing
  kind: known-bug
  terms: vCenter and ESXi build, DRS, HA, driver, firmware
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/technology/cpu/concepts/power-states
- vsphere/tools/esxtop/cpu
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/vm/vm-slow
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- sp5-framework/observability/aggregation
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/technology/memory/cluster-memory-slow
- vsphere/technology/storage/troubleshooting/cluster-storage-slow
- vsphere/technology/network/cluster-network-slow
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
- vsphere/object-types/cluster/cluster-performance-health-check
source:
  document: Knowledge base; VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), pp. 649-657; VMware EVC performance white paper (ESXi 5.1)
  path: Provider Objects > Performance > Cluster Performance (%) > Troubleshooting; project/sources/evc-fault-tolerance-disk-extension.md
corrections: []
review_notes:
- "Step 5.4: the vSphere API reference calls runtime.minRequiredEVCModeKey a general indicator of the CPU features that the VM uses: the EVC mode with the fewest features that could admit the VM. Compare it with the column EVC CPU Mode in the lab, for a VM with an EVC mode of its own and for a VM that kept an old mode"
- 'To check: Broadcom KB 434870 (https://knowledge.broadcom.com/external/article/434870), read only as a search summary.'
- 'To check: step 5.2, a power cap in the host''s management controller. Source to read in full and cite: Broadcom KB article "All hosts are running at a reduced CPU clock speed" (https://knowledge.broadcom.com/external/article/431738, found by search on 2026-12-21; the page did not load for the fetch, so it is not read). Then add the cause to vsphere/technology/cpu/configuration/host-power-management with its version and date.'
status: draft
```
